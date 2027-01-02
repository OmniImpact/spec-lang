#! Package base:compiler:opt
#! Structural Spec IR small-function inliner pass over IrModule.
##
## Inlines small, acyclic, non-recursive, pool-free defined functions (no
## AllocObj, no spec_pool_frame/release) one level into callers, plus a bounded
## second-level pass for tiny leaf callees (`<= 25` insts, `<= 2` blocks), at
## the Spec IR level before downstream ARC borrow and pool-elision passes. Call
## sites are prioritized by loop nesting depth (innermost loops first) with a
## caller-proportional instruction-growth budget and free size-neutral
## single-block leaf callees. All inlined Alloca slots are hoisted to the
## caller's entry block so loops never grow the stack.

Class of SpecOptimizer is IrInlinePass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', Map],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'ir-inline';
	}

	local Int is maxCalleeInsts: 110;
	local Int is maxTinyLeafInsts: 25;

	replace Function of Int is order(){
		return 22;
	}

	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	local Function is collectPreOptSnapshots(IrModule is mod, [IrFunction] is out){
		times mod:detachedPreOptFns:length() { (Int is fi)
			local IrFunction is fn: mod:detachedPreOptFns:get(index: fi);
			if { !fn:isExternal && !(mod:splitOsShards && fn:sysAbiOs != '') && isEligibleCallee(fn: fn) } then {
				out:push(item: snapshotFunction(fn: fn));
			}
		}
	}

	replace Function is runOnModule(IrModule is mod){
		local Int is nFn: mod:functions:length();
		local [IrFunction] is snaps: collectSnapshotsRange(mod: mod, sIdx: 0, eIdx: nFn);
		collectPreOptSnapshots(mod: mod, out: snaps);
		if { snaps:length() == 0 } then { return; }
		local Map of IrFunction is calleeSnaps: Map();
		local Map of Int is calleeSizes: Map();
		local Map of Boolean is tinyLeaves: Map();
		each snaps { (IrFunction is sf)
			local Int is sz: countInsts(fn: sf);
			calleeSnaps:set(key: sf:name, value: sf);
			calleeSizes:set(key: sf:name, value: sz);
			if { isTinyLeafCallee(fn: sf, instCount: sz) } then {
				tinyLeaves:set(key: sf:name, value: true);
			}
		}
		inlineRange(mod: mod, calleeSnaps: calleeSnaps, calleeSizes: calleeSizes, tinyLeaves: tinyLeaves, sIdx: 0, eIdx: nFn);
	}

	## Parallelizes eligibility snapshotting and call-site inlining across [threads] workers.
	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			runOnModule(mod: mod);
			return;
		}
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of [IrFunction]] is snapTasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			snapTasks:push(item: spawnSnapshotWorker(scope: scope, mod: mod, sIdx: sIdx, eIdx: eIdx));
		}
		local Map of IrFunction is calleeSnaps: Map();
		local Map of Int is calleeSizes: Map();
		local Map of Boolean is tinyLeaves: Map();
		times snapTasks:length() { (Int is wi)
			local [IrFunction] is part: snapTasks:get(index: wi):await();
			each part { (IrFunction is sf)
				local Int is sz: countInsts(fn: sf);
				calleeSnaps:set(key: sf:name, value: sf);
				calleeSizes:set(key: sf:name, value: sz);
				if { isTinyLeafCallee(fn: sf, instCount: sz) } then {
					tinyLeaves:set(key: sf:name, value: true);
				}
			}
		}
		local [IrFunction] is preOptSnaps: [];
		collectPreOptSnapshots(mod: mod, out: preOptSnaps);
		each preOptSnaps { (IrFunction is sf)
			local Int is sz: countInsts(fn: sf);
			calleeSnaps:set(key: sf:name, value: sf);
			calleeSizes:set(key: sf:name, value: sz);
			if { isTinyLeafCallee(fn: sf, instCount: sz) } then {
				tinyLeaves:set(key: sf:name, value: true);
			}
		}
		if { calleeSnaps:length() == 0 } then { return; }
		Process:mapFreeze(m: calleeSnaps);
		Process:mapFreeze(m: calleeSizes);
		Process:mapFreeze(m: tinyLeaves);

		local [Task of Int] is inlTasks: [];
		curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			inlTasks:push(item: spawnInlineWorker(
				scope: scope, mod: mod, calleeSnaps: calleeSnaps, calleeSizes: calleeSizes,
				tinyLeaves: tinyLeaves, sIdx: sIdx, eIdx: eIdx
			));
		}
		times inlTasks:length() { (Int is wi)
			inlTasks:get(index: wi):await();
		}
	}

	local Function of IrFunction is snapshotFunction(IrFunction is fn){
		local IrFunction is snap: (name: fn:name, retType: fn:retType);
		snap:params: fn:params;
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			local IrBlock is nb: (label: blk:label);
			times blk:insts:length() { (Int is ii)
				nb:appendAt(
					inst: blk:insts:get(index: ii),
					line: blk:instLines:get(index: ii),
					col: blk:instCols:get(index: ii)
				);
			}
			snap:blocks:push(item: nb);
		}
		return snap;
	}

	local Function of [IrFunction] is collectSnapshotsRange(IrModule is mod, Int is sIdx, Int is eIdx){
		local [IrFunction] is out: [];
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && !(mod:splitOsShards && fn:sysAbiOs != '') && isEligibleCallee(fn: fn) } then {
				out:push(item: snapshotFunction(fn: fn));
			}
		}
		return out;
	}

	local Function is inlineRange(
		IrModule is mod,
		Map of IrFunction is calleeSnaps,
		Map of Int is calleeSizes,
		Map of Boolean is tinyLeaves,
		Int is sIdx,
		Int is eIdx
	){
		range sIdx eIdx { (Int is fi)
			local IrFunction is caller: mod:functions:get(index: fi);
			if { !caller:isExternal && caller:blocks:length() > 0 } then {
				inlineCallsIn(caller: caller, calleeSnaps: calleeSnaps, calleeSizes: calleeSizes, tinyLeaves: tinyLeaves);
			}
		}
	}

	local Function of Task of [IrFunction] is spawnSnapshotWorker(
		ThreadScope is scope, IrModule is mod, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>IrInlinePass<< is passQ: ();
		modQ:push(item: mod);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of [IrFunction](){
			local IrInlinePass is p: passQ:pop(default: IrInlinePass());
			return p:collectSnapshotsRange(mod: modQ:pop(default: IrModule()), sIdx: sIdx, eIdx: eIdx);
		});
	}

	local Function of Task of Int is spawnInlineWorker(
		ThreadScope is scope, IrModule is mod, Map of IrFunction is calleeSnaps, Map of Int is calleeSizes,
		Map of Boolean is tinyLeaves, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of IrFunction<< is snapQ: ();
		local >>Map of Int<< is sizeQ: ();
		local >>Map of Boolean<< is leafQ: ();
		local >>IrInlinePass<< is passQ: ();
		modQ:push(item: mod);
		snapQ:push(item: calleeSnaps);
		sizeQ:push(item: calleeSizes);
		leafQ:push(item: tinyLeaves);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Int(){
			local IrInlinePass is p: passQ:pop(default: IrInlinePass());
			p:inlineRange(
				mod: modQ:pop(default: IrModule()),
				calleeSnaps: snapQ:pop(default: Map()),
				calleeSizes: sizeQ:pop(default: Map()),
				tinyLeaves: leafQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
			return 0;
		});
	}

	local Function of Int is countInsts(IrFunction is fn){
		local Int is total: 0;
		times fn:blocks:length() { (Int is bi)
			total: total + fn:blocks:get(index: bi):insts:length();
		}
		return total;
	}

	Function of Boolean is isEligibleCallee(IrFunction is fn){
		if { fn:blocks:length() == 0 } then { return false; }
		if { fn:name == 'Pool_recordPendingFrame' } then { return false; }
		local Int is total: countInsts(fn: fn);
		if { total == 0 || total > maxCalleeInsts } then { return false; }

		local Map of Int is blkIdx: Map();
		times fn:blocks:length() { (Int is bi)
			blkIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
		}

		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is n: blk:insts:length();
			local Int is ii: 0;
			while { ii < n } {
				local Boolean is bad: match(on: blk:insts:get(index: ii), when: [
					IrInst:AllocObj: { return true; },
					IrInst:IrCall: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
					){
						if { callee == fn:name } then { return true; }
						if { RuntimeSymbols:isPoolFrameOrRelease(callee: callee) } then { return true; }
						if { RuntimeSymbols:isPanic(callee: callee) && total > 48 } then { return true; }
						return false;
					},
					IrInst:Br: local Function of Boolean(String is target){
						return blkIdx:get(key: target, default: 0) <= bi;
					},
					IrInst:CondBr: local Function of Boolean(String is _c, String is thenLabel, String is elseLabel){
						return blkIdx:get(key: thenLabel, default: 0) <= bi || blkIdx:get(key: elseLabel, default: 0) <= bi;
					},
					else: { return false; }
				]);
				if { bad } then { return false; }
				ii++;
			}
			bi++;
		}
		return true;
	}

	local Function of [Int] is computeLoopDepths(IrFunction is fn){
		local Int is nBlks: fn:blocks:length();
		local [Int] is depths: [];
		local [Int] is maxBack: [];
		local Map of Int is blkIdx: Map();
		times nBlks { (Int is bi)
			depths:push(item: 0);
			maxBack:push(item: -1);
			blkIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
		}
		times nBlks { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Br: local Function(String is target){
						local Int is ti: blkIdx:get(key: target, default: -1);
						if { ti >= 0 && ti <= bi && bi > maxBack:get(index: ti) } then {
							maxBack:set(index: ti, item: bi);
						}
					},
					IrInst:CondBr: local Function(String is _c, String is thenLabel, String is elseLabel){
						local Int is ti: blkIdx:get(key: thenLabel, default: -1);
						if { ti >= 0 && ti <= bi && bi > maxBack:get(index: ti) } then {
							maxBack:set(index: ti, item: bi);
						}
						local Int is ei: blkIdx:get(key: elseLabel, default: -1);
						if { ei >= 0 && ei <= bi && bi > maxBack:get(index: ei) } then {
							maxBack:set(index: ei, item: bi);
						}
					},
					else: { }
				]
			}
		}
		times nBlks { (Int is hdr)
			local Int is tail: maxBack:get(index: hdr);
			if { tail >= hdr } then {
				range hdr (tail + 1) { (Int is k)
					depths:set(index: k, item: depths:get(index: k) + 1);
				}
			}
		}
		return depths;
	}

	local Function of Boolean is isTinyLeafCallee(IrFunction is fn, Int is instCount){
		if { instCount == 0 || instCount > maxTinyLeafInsts || fn:blocks:length() > 2 } then {
			return false;
		}
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				local Boolean is hasCall: match(on: blk:insts:get(index: ii), when: [
					IrInst:IrCall: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
					){
						return !callee:startsWith(prefix: '__spec_mem_') && !RuntimeSymbols:isPanic(callee: callee);
					},
					IrInst:IrCallVariadic: { return true; },
					IrInst:IndirectCall: { return true; },
					IrInst:IndirectCallVariadic: { return true; },
					IrInst:IndirectCallAbi: { return true; },
					else: { return false; }
				]);
				if { hasCall } then { return false; }
			}
		}
		return true;
	}

	local Function of Boolean is isTrivialCallee(IrFunction is calleeFn, Int is calleeInsts){
		return calleeFn:blocks:length() == 1 && calleeInsts <= calleeFn:params:length() + 8;
	}

	local Function of [Int] is spliceBlockDepths([Int] is depths, Int is blkIdx, Int is splicedCount, Int is splicedDepth, Int is contDepth){
		local [Int] is out: [];
		local Int is bi2: 0;
		while { bi2 <= blkIdx } {
			out:push(item: depths:get(index: bi2));
			bi2++;
		}
		times splicedCount { (Int is _i)
			out:push(item: splicedDepth);
		}
		out:push(item: contDepth);
		while { bi2 < depths:length() } {
			out:push(item: depths:get(index: bi2));
			bi2++;
		}
		return out;
	}

	local Function of Int is findInlinableCall(
		IrBlock is blk,
		String is callerName,
		Map of IrFunction is calleeSnaps,
		Map of Int is calleeSizes,
		Map of Boolean is tinyLeaves,
		Boolean is tinyOnly,
		Int is addedInsts,
		Int is budget
	){
		local Int is ii: 0;
		while { ii < blk:insts:length() } {
			local Boolean is ok: match(on: blk:insts:get(index: ii), when: [
				IrInst:IrCall: local Function of Boolean(
					String is _d, Boolean is _hd, IrType is retType, String is callee, [IrType] is _at, [String] is args
				){
					if { callee == callerName || !calleeSnaps:has(key: callee) } then { return false; }
					if { tinyOnly && !tinyLeaves:has(key: callee) } then { return false; }
					local IrFunction is calleeFn: calleeSnaps:get(key: callee, default: IrFunction());
					if { calleeFn:params:length() != args:length() || calleeFn:retType != retType } then { return false; }
					local Int is calleeInsts: calleeSizes:get(key: callee, default: 0);
					return isTrivialCallee(calleeFn: calleeFn, calleeInsts: calleeInsts) || addedInsts + calleeInsts <= budget;
				},
				else: { return false; }
			]);
			if { ok } then { return ii; }
			ii++;
		}
		return -1;
	}

	local Function of [Int] is inlineDepthPass(
		IrFunction is caller,
		Map of IrFunction is calleeSnaps,
		Map of Int is calleeSizes,
		Map of Boolean is tinyLeaves,
		[Int] is blockDepths,
		Int is targetDepth,
		Boolean is tinyOnly,
		Int is budget,
		[Int] is counters
	){
		local Int is splicedDepth: if({ tinyOnly }, { -2 }, { -1 });
		local Int is bi: 0;
		while { bi < caller:blocks:length() } {
			if { blockDepths:get(index: bi) == targetDepth } then {
				local IrBlock is blk: caller:blocks:get(index: bi);
				local Int is callIdx: findInlinableCall(
					blk: blk, callerName: caller:name, calleeSnaps: calleeSnaps,
					calleeSizes: calleeSizes, tinyLeaves: tinyLeaves, tinyOnly: tinyOnly,
					addedInsts: counters:get(index: 1), budget: budget
				);
				if { callIdx >= 0 } then {
					local String is calleeName: '';
					local String is callDst: '';
					local Boolean is callHasDst: false;
					local IrType is callRetTy: IrType:Void;
					local [String] is callArgs: [];
					match blk:insts:get(index: callIdx) when [
						IrInst:IrCall: local Function(
							String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is _at, [String] is args
						){
							calleeName: callee;
							callDst: dst;
							callHasDst: hasDst;
							callRetTy: retType;
							callArgs: args;
						},
						else: { }
					]
					local IrFunction is calleeFn: calleeSnaps:get(key: calleeName, default: caller);
					local Int is calleeInsts: calleeSizes:get(key: calleeName, default: 0);
					local Int is splicedCount: calleeFn:blocks:length();
					inlineSite(
						caller: caller,
						blkIdx: bi,
						instIdx: callIdx,
						callDst: callDst,
						callHasDst: callHasDst,
						callRetTy: callRetTy,
						callArgs: callArgs,
						calleeFn: calleeFn,
						seq: counters:get(index: 0)
					);
					blockDepths: spliceBlockDepths(
						depths: blockDepths, blkIdx: bi, splicedCount: splicedCount,
						splicedDepth: splicedDepth, contDepth: targetDepth
					);
					if { !isTrivialCallee(calleeFn: calleeFn, calleeInsts: calleeInsts) } then {
						counters:set(index: 1, item: counters:get(index: 1) + calleeInsts);
					}
					counters:set(index: 0, item: counters:get(index: 0) + 1);
					bi: bi + splicedCount;
				}
			}
			bi++;
		}
		return blockDepths;
	}

	local Function is inlineCallsIn(
		IrFunction is caller,
		Map of IrFunction is calleeSnaps,
		Map of Int is calleeSizes,
		Map of Boolean is tinyLeaves
	){
		local Int is origInsts: countInsts(fn: caller);
		local Int is loopBudget: origInsts * 2 + maxCalleeInsts;
		local Int is coldBudget: origInsts;
		local [Int] is blockDepths: computeLoopDepths(fn: caller);
		local Int is maxDepth: 0;
		times blockDepths:length() { (Int is di)
			local Int is dv: blockDepths:get(index: di);
			if { dv > maxDepth } then { maxDepth: dv; }
		}

		local [Int] is counters: [0, 0];
		local Int is d: maxDepth;
		while { d >= -1 } {
			local Boolean is tinyOnly: d == -1;
			if { !tinyOnly || (counters:get(index: 0) > 0 && tinyLeaves:length() > 0) } then {
				local Int is budget: if({ d > 0 || tinyOnly }, { loopBudget }, { coldBudget });
				blockDepths: inlineDepthPass(
					caller: caller, calleeSnaps: calleeSnaps, calleeSizes: calleeSizes, tinyLeaves: tinyLeaves,
					blockDepths: blockDepths, targetDepth: d, tinyOnly: tinyOnly, budget: budget, counters: counters
				);
			}
			d--;
		}
	}

	local Function of String is renameReg(String is reg, String is pfx, Map of String is paramMap){
		if { reg == '' || reg == 'null' } then { return reg; }
		if { paramMap:has(key: reg) } then {
			return paramMap:get(key: reg, default: reg);
		}
		if { reg:startsWith(prefix: '%') } then {
			return '%' . pfx . reg:substring(start: 1, end: reg:length());
		}
		return reg;
	}

	local Function of [String] is renameArgs([String] is args, String is pfx, Map of String is paramMap){
		local [String] is out: [];
		times args:length() { (Int is i)
			out:push(item: renameReg(reg: args:get(index: i), pfx: pfx, paramMap: paramMap));
		}
		return out;
	}

	local Function of IrInst is rewriteInst(
		IrInst is inst,
		String is pfx,
		Map of String is paramMap,
		String is contLbl
	){
		return match(on: inst, when: [
			IrInst:ConstInt: local Function of IrInst(String is dst, Int is value){
				return IrInst:ConstInt(dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap), value: value);
			},
			IrInst:ConstIntTy: local Function of IrInst(String is dst, Int is value, IrType is ty){
				return IrInst:ConstIntTy(dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap), value: value, ty: ty);
			},
			IrInst:ConstFloat: local Function of IrInst(String is dst, String is text){
				return IrInst:ConstFloat(dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap), text: text);
			},
			IrInst:ConstFloat32: local Function of IrInst(String is dst, String is text){
				return IrInst:ConstFloat32(dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap), text: text);
			},
			IrInst:ConstBool: local Function of IrInst(String is dst, Boolean is value){
				return IrInst:ConstBool(dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap), value: value);
			},
			IrInst:ConstString: local Function of IrInst(String is dst, Int is strId){
				return IrInst:ConstString(dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap), strId: strId);
			},
			IrInst:Alloca: local Function of IrInst(String is slot, IrType is ty){
				return IrInst:Alloca(slot: renameReg(reg: slot, pfx: pfx, paramMap: paramMap), ty: ty);
			},
			IrInst:Load: local Function of IrInst(String is dst, String is slot, IrType is ty){
				return IrInst:Load(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					slot: renameReg(reg: slot, pfx: pfx, paramMap: paramMap),
					ty: ty
				);
			},
			IrInst:Store: local Function of IrInst(String is slot, String is val, IrType is ty){
				return IrInst:Store(
					slot: renameReg(reg: slot, pfx: pfx, paramMap: paramMap),
					val: renameReg(reg: val, pfx: pfx, paramMap: paramMap),
					ty: ty
				);
			},
			IrInst:BinOp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return IrInst:BinOp(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					op: op,
					lhs: renameReg(reg: lhs, pfx: pfx, paramMap: paramMap),
					rhs: renameReg(reg: rhs, pfx: pfx, paramMap: paramMap),
					ty: ty
				);
			},
			IrInst:UnaryOp: local Function of IrInst(String is dst, String is op, String is operand, IrType is ty){
				return IrInst:UnaryOp(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					op: op,
					operand: renameReg(reg: operand, pfx: pfx, paramMap: paramMap),
					ty: ty
				);
			},
			IrInst:Cmp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return IrInst:Cmp(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					op: op,
					lhs: renameReg(reg: lhs, pfx: pfx, paramMap: paramMap),
					rhs: renameReg(reg: rhs, pfx: pfx, paramMap: paramMap),
					ty: ty
				);
			},
			IrInst:IrCall: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args
			){
				return IrInst:IrCall(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					hasDst: hasDst,
					retType: retType,
					callee: callee,
					argTypes: argTypes,
					args: renameArgs(args: args, pfx: pfx, paramMap: paramMap)
				);
			},
			IrInst:IrCallVariadic: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				return IrInst:IrCallVariadic(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					hasDst: hasDst,
					retType: retType,
					callee: callee,
					fixedTypes: fixedTypes,
					argTypes: argTypes,
					args: renameArgs(args: args, pfx: pfx, paramMap: paramMap)
				);
			},
			IrInst:IndirectCall: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args
			){
				return IrInst:IndirectCall(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					hasDst: hasDst,
					retType: retType,
					fnPtr: renameReg(reg: fnPtr, pfx: pfx, paramMap: paramMap),
					argTypes: argTypes,
					args: renameArgs(args: args, pfx: pfx, paramMap: paramMap)
				);
			},
			IrInst:IndirectCallVariadic: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				return IrInst:IndirectCallVariadic(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					hasDst: hasDst,
					retType: retType,
					fnPtr: renameReg(reg: fnPtr, pfx: pfx, paramMap: paramMap),
					fixedTypes: fixedTypes,
					argTypes: argTypes,
					args: renameArgs(args: args, pfx: pfx, paramMap: paramMap)
				);
			},
			IrInst:IndirectCallAbi: local Function of IrInst(
				String is dst, Boolean is hasDst, String is retAbi, String is retOutPtr,
				String is fnPtr, [String] is argAbis, [String] is args
			){
				return IrInst:IndirectCallAbi(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					hasDst: hasDst,
					retAbi: retAbi,
					retOutPtr: if({ retOutPtr != '' }, { renameReg(reg: retOutPtr, pfx: pfx, paramMap: paramMap) }, { '' }),
					fnPtr: renameReg(reg: fnPtr, pfx: pfx, paramMap: paramMap),
					argAbis: argAbis,
					args: renameArgs(args: args, pfx: pfx, paramMap: paramMap)
				);
			},
			IrInst:GlobalAddr: local Function of IrInst(String is dst, String is globalName){
				return IrInst:GlobalAddr(dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap), globalName: globalName);
			},
			IrInst:AllocObj: local Function of IrInst(String is dst, String is structName, String is destroyFn){
				return IrInst:AllocObj(dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap), structName: structName, destroyFn: destroyFn);
			},
			IrInst:FieldPtr: local Function of IrInst(String is dst, String is objPtr, String is structName, Int is fieldIndex){
				return IrInst:FieldPtr(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					objPtr: renameReg(reg: objPtr, pfx: pfx, paramMap: paramMap),
					structName: structName,
					fieldIndex: fieldIndex
				);
			},
			IrInst:PtrElem: local Function of IrInst(String is dst, String is basePtr, Int is index){
				return IrInst:PtrElem(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					basePtr: renameReg(reg: basePtr, pfx: pfx, paramMap: paramMap),
					index: index
				);
			},
			IrInst:IrCast: local Function of IrInst(String is dst, String is val, IrType is fromType, IrType is toType){
				return IrInst:IrCast(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					val: renameReg(reg: val, pfx: pfx, paramMap: paramMap),
					fromType: fromType,
					toType: toType
				);
			},
			IrInst:IrCastU: local Function of IrInst(String is dst, String is val, IrType is fromType, IrType is toType){
				return IrInst:IrCastU(
					dst: renameReg(reg: dst, pfx: pfx, paramMap: paramMap),
					val: renameReg(reg: val, pfx: pfx, paramMap: paramMap),
					fromType: fromType,
					toType: toType
				);
			},
			IrInst:Retain: local Function of IrInst(String is val){
				return IrInst:Retain(val: renameReg(reg: val, pfx: pfx, paramMap: paramMap));
			},
			IrInst:Release: local Function of IrInst(String is val){
				return IrInst:Release(val: renameReg(reg: val, pfx: pfx, paramMap: paramMap));
			},
			IrInst:Br: local Function of IrInst(String is target){
				return IrInst:Br(target: pfx . target);
			},
			IrInst:CondBr: local Function of IrInst(String is cond, String is thenLabel, String is elseLabel){
				return IrInst:CondBr(
					cond: renameReg(reg: cond, pfx: pfx, paramMap: paramMap),
					thenLabel: pfx . thenLabel,
					elseLabel: pfx . elseLabel
				);
			},
			else: { return inst; }
		]);
	}

	local Function is inlineSite(
		IrFunction is caller,
		Int is blkIdx,
		Int is instIdx,
		String is callDst,
		Boolean is callHasDst,
		IrType is callRetTy,
		[String] is callArgs,
		IrFunction is calleeFn,
		Int is seq
	){
		local String is pfx: "__inl_{{seq}}_";
		local String is contLbl: pfx . "cont";
		local String is entryTarget: pfx . calleeFn:blocks:get(index: 0):label;

		local Map of String is paramMap: Map();
		times calleeFn:params:length() { (Int is pi)
			paramMap:set(key: calleeFn:params:get(index: pi):name, value: callArgs:get(index: pi));
		}

		local IrBlock is entryBlk: caller:blocks:get(index: 0);
		local String is resSlot: '';
		if { callHasDst && callRetTy != IrType:Void } then {
			resSlot: "%{{pfx}}res";
		}

		local IrBlock is blk: caller:blocks:get(index: blkIdx);
		local Int is callLine: blk:instLines:get(index: instIdx);
		local Int is callCol: blk:instCols:get(index: instIdx);

		# Build continuation block from instructions after instIdx.
		local IrBlock is contBlk: (label: contLbl);
		if { resSlot != '' } then {
			contBlk:appendAt(inst: IrInst:Load(dst: callDst, slot: resSlot, ty: callRetTy), line: callLine, col: callCol);
		}
		local Int is ci: instIdx + 1;
		while { ci < blk:insts:length() } {
			contBlk:appendAt(
				inst: blk:insts:get(index: ci),
				line: blk:instLines:get(index: ci),
				col: blk:instCols:get(index: ci)
			);
			ci++;
		}

		# Truncate blk at instIdx and branch to inlined callee entry.
		local [IrInst] is headInsts: [];
		local [Int] is headLines: [];
		local [Int] is headCols: [];
		local Int is hi: 0;
		while { hi < instIdx } {
			headInsts:push(item: blk:insts:get(index: hi));
			headLines:push(item: blk:instLines:get(index: hi));
			headCols:push(item: blk:instCols:get(index: hi));
			hi++;
		}
		headInsts:push(item: IrInst:Br(target: entryTarget));
		headLines:push(item: callLine);
		headCols:push(item: callCol);
		blk:insts: headInsts;
		blk:instLines: headLines;
		blk:instCols: headCols;

		# Hoist result Alloca to entryBlk AFTER splitting blk so instIdx is unaffected.
		if { resSlot != '' } then {
			entryBlk:prependAt(inst: IrInst:Alloca(slot: resSlot, ty: callRetTy), line: 0, col: 1);
		}

		local [IrBlock] is inlinedBlks: cloneCalleeBlocks(
			calleeFn: calleeFn,
			entryBlk: entryBlk,
			pfx: pfx,
			paramMap: paramMap,
			resSlot: resSlot,
			callRetTy: callRetTy,
			contLbl: contLbl,
			callLine: callLine,
			callCol: callCol
		);

		# Splice inlinedBlks + contBlk right after blkIdx.
		local [IrBlock] is newBlks: [];
		local Int is bi2: 0;
		while { bi2 <= blkIdx } {
			newBlks:push(item: caller:blocks:get(index: bi2));
			bi2++;
		}
		times inlinedBlks:length() { (Int is ibi)
			newBlks:push(item: inlinedBlks:get(index: ibi));
		}
		newBlks:push(item: contBlk);
		while { bi2 < caller:blocks:length() } {
			newBlks:push(item: caller:blocks:get(index: bi2));
			bi2++;
		}
		caller:blocks: newBlks;
	}

	local Function of [IrBlock] is cloneCalleeBlocks(
		IrFunction is calleeFn,
		IrBlock is entryBlk,
		String is pfx,
		Map of String is paramMap,
		String is resSlot,
		IrType is callRetTy,
		String is contLbl,
		Int is callLine,
		Int is callCol
	){
		local [IrBlock] is inlinedBlks: [];
		times calleeFn:blocks:length() { (Int is cbi)
			local IrBlock is cb: calleeFn:blocks:get(index: cbi);
			local IrBlock is nb: (label: pfx . cb:label);
			times cb:insts:length() { (Int is cii)
				local IrInst is cinst: cb:insts:get(index: cii);
				local Boolean is handled: false;
				match cinst when [
					IrInst:Alloca: local Function(String is slot, IrType is ty){
						entryBlk:prependAt(
							inst: IrInst:Alloca(slot: renameReg(reg: slot, pfx: pfx, paramMap: paramMap), ty: ty),
							line: callLine,
							col: callCol
						);
						handled: true;
					},
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
						if { resSlot != '' && hasVal && ty != IrType:Void } then {
							nb:appendAt(
								inst: IrInst:Store(slot: resSlot, val: renameReg(reg: val, pfx: pfx, paramMap: paramMap), ty: callRetTy),
								line: callLine,
								col: callCol
							);
						}
						nb:appendAt(inst: IrInst:Br(target: contLbl), line: callLine, col: callCol);
						handled: true;
					},
					else: { }
				]
				if { !handled } then {
					nb:appendAt(
						inst: rewriteInst(inst: cinst, pfx: pfx, paramMap: paramMap, contLbl: contLbl),
						line: callLine,
						col: callCol
					);
				}
			}
			inlinedBlks:push(item: nb);
		}
		return inlinedBlks;
	}
}
