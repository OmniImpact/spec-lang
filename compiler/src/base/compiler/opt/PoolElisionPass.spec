#! Package base:compiler:opt
#! Structural claim-pool elision pass over IrModule.
##
## Removes (spec_pool_frame, spec_pool_release_to) pairs whose reachable
## dynamic region cannot push onto the caller's or current claim pool.

Class of SpecOptimizer is PoolElisionPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [SpecOptimizer, VtableFamily]],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	Int is passOrder: 20;
	String is passName: 'pool-elision';

	replace Function is init(Int is passOrder: 20, String is passName: 'pool-elision'){
		:passOrder: passOrder;
		:passName: passName;
	}

	replace Function of String is name(){
		return passName;
	}

	replace Function of Int is order(){
		return passOrder;
	}

	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	local Function is elideRange(
		IrModule is mod,
		VtableFamily is vtFam,
		Map of IrFunction is fnMap,
		Map of Boolean is mayClaimToCaller,
		Map of Boolean is alwaysPanic,
		Int is sIdx,
		Int is eIdx
	){
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				elideInFunction(fn: fn, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller, alwaysPanic: alwaysPanic);
			}
		}
	}

	local Function of Task of Int is spawnElideWorker(
		ThreadScope is scope,
		IrModule is mod,
		VtableFamily is vtFam,
		Map of IrFunction is fnMap,
		Map of Boolean is mayClaimToCaller,
		Map of Boolean is alwaysPanic,
		Int is sIdx,
		Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>VtableFamily<< is vtQ: ();
		local >>Map of IrFunction<< is fnMapQ: ();
		local >>Map of Boolean<< is claimQ: ();
		local >>Map of Boolean<< is panicQ: ();
		local >>PoolElisionPass<< is passQ: ();
		modQ:push(item: mod);
		vtQ:push(item: vtFam);
		fnMapQ:push(item: fnMap);
		claimQ:push(item: mayClaimToCaller);
		panicQ:push(item: alwaysPanic);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Int(){
			local PoolElisionPass is p: passQ:pop(default: PoolElisionPass());
			p:elideRange(
				mod: modQ:pop(default: IrModule()),
				vtFam: vtQ:pop(default: VtableFamily(mod: IrModule())),
				fnMap: fnMapQ:pop(default: Map()),
				mayClaimToCaller: claimQ:pop(default: Map()),
				alwaysPanic: panicQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
			return 0;
		});
	}

	local Function of Boolean is isPanicInst(IrInst is inst, Map of Boolean is alwaysPanic){
		return match(on: inst, when: [
			IrInst:IrCall: local Function of Boolean(
				String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
			){
				return RuntimeSymbols:isPanic(callee: callee) || alwaysPanic:has(key: callee);
			},
			else: { return false; }
		]);
	}

	local Function of Boolean is fnAlwaysPanics(IrFunction is fn, Map of Boolean is alwaysPanic){
		if { fn:blocks:length() == 0 } then { return false; }
		local Map of Int is lblIdx: Map();
		times fn:blocks:length() { (Int is bi)
			lblIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
		}
		local [Int] is work: [0];
		local Map of Boolean is vis: Map();
		vis:set(key: fn:blocks:get(index: 0):label, value: true);
		local Int is wi: 0;
		local Boolean is sawPanic: false;
		while { wi < work:length() } {
			local IrBlock is blk: fn:blocks:get(index: work:get(index: wi));
			wi++;
			local Boolean is blkPanicked: false;
			local Int is ii: 0;
			while { ii < blk:insts:length() && !blkPanicked } {
				local IrInst is inst: blk:insts:get(index: ii);
				if { isPanicInst(inst: inst, alwaysPanic: alwaysPanic) } then {
					blkPanicked: true;
					sawPanic: true;
				} else {
					local Int is st: match(on: inst, when: [
						IrInst:Ret: { return 1; },
						IrInst:Br: local Function of Int(String is target){
							if { lblIdx:has(key: target) && !vis:has(key: target) } then {
								vis:set(key: target, value: true);
								work:push(item: lblIdx:get(key: target, default: 0));
							}
							return 0;
						},
						IrInst:CondBr: local Function of Int(String is _c, String is tLbl, String is eLbl){
							if { lblIdx:has(key: tLbl) && !vis:has(key: tLbl) } then {
								vis:set(key: tLbl, value: true);
								work:push(item: lblIdx:get(key: tLbl, default: 0));
							}
							if { lblIdx:has(key: eLbl) && !vis:has(key: eLbl) } then {
								vis:set(key: eLbl, value: true);
								work:push(item: lblIdx:get(key: eLbl, default: 0));
							}
							return 0;
						},
						else: { return 0; }
					]);
					if { st == 1 } then { return false; }
				}
				ii++;
			}
		}
		return sawPanic;
	}

	local Function is analyzeModule(
		IrModule is mod, VtableFamily is vtFam, Map of IrFunction is fnMap,
		Map of Boolean is mayClaimToCaller, Map of Boolean is alwaysPanic
	){
		vtFam:precomputeFnCalls(mod: mod);
		local Map of Boolean is balancedFrame: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				fnMap:set(key: fn:name, value: fn);
				balancedFrame:set(key: fn:name, value: hasBalancedEntryFrame(fn: fn));
				mayClaimToCaller:set(key: fn:name, value: false);
			}
		}

		local Boolean is pChanged: true;
		while { pChanged } {
			pChanged: false;
			times mod:functions:length() { (Int is fi)
				local IrFunction is fn: mod:functions:get(index: fi);
				if { !fn:isExternal && !alwaysPanic:has(key: fn:name) } then {
					if { fnAlwaysPanics(fn: fn, alwaysPanic: alwaysPanic) } then {
						alwaysPanic:set(key: fn:name, value: true);
						pChanged: true;
					}
				}
			}
		}

		# Fixed-point: a defined function may leave items on the caller's pool if
		# it lacks a balanced entry/exit pool frame AND can execute a claim/alloc.
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			times mod:functions:length() { (Int is fi)
				local IrFunction is fn: mod:functions:get(index: fi);
				if { !fn:isExternal && !mayClaimToCaller:get(key: fn:name, default: false) } then {
					if { !balancedFrame:get(key: fn:name, default: false) } then {
						if { fnBodyMayClaim(fn: fn, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller, alwaysPanic: alwaysPanic) } then {
							mayClaimToCaller:set(key: fn:name, value: true);
							changed: true;
						}
					}
				}
			}
		}
	}

	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local VtableFamily is vtFam: (mod: mod);
		local Map of IrFunction is fnMap: Map();
		local Map of Boolean is mayClaimToCaller: Map();
		local Map of Boolean is alwaysPanic: Map();
		analyzeModule(mod: mod, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller, alwaysPanic: alwaysPanic);

		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			elideRange(
				mod: mod, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller,
				alwaysPanic: alwaysPanic, sIdx: 0, eIdx: nFn
			);
			return;
		}
		Process:mapFreeze(m: fnMap);
		Process:mapFreeze(m: mayClaimToCaller);
		Process:mapFreeze(m: alwaysPanic);
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of Int] is workerTasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			workerTasks:push(item: spawnElideWorker(
				scope: scope, mod: mod, vtFam: vtFam, fnMap: fnMap,
				mayClaimToCaller: mayClaimToCaller, alwaysPanic: alwaysPanic,
				sIdx: sIdx, eIdx: eIdx
			));
		}
		times workerTasks:length() { (Int is wi)
			workerTasks:get(index: wi):await();
		}
	}

	replace Function is runOnModule(IrModule is mod){
		local VtableFamily is vtFam: (mod: mod);
		local Map of IrFunction is fnMap: Map();
		local Map of Boolean is mayClaimToCaller: Map();
		local Map of Boolean is alwaysPanic: Map();
		analyzeModule(mod: mod, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller, alwaysPanic: alwaysPanic);
		elideRange(
			mod: mod, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller,
			alwaysPanic: alwaysPanic, sIdx: 0, eIdx: mod:functions:length()
		);
	}

	local Function of Boolean is hasBalancedEntryFrame(IrFunction is fn){
		if { fn:blocks:length() == 0 } then { return false; }
		local IrBlock is entry: fn:blocks:get(index: 0);
		local String is entryMark: '';
		local Int is ii: 0;
		while { ii < entry:insts:length() && entryMark == '' } {
			local IrInst is inst: entry:insts:get(index: ii);
			local String is found: match(on: inst, when: [
				IrInst:IrCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
					if { hasDst && callee == RuntimeSymbols:POOL_FRAME } then { return dst; }
					return '';
				},
				else: { return ''; }
			]);
			if { found != '' } then { entryMark: found; }
			ii++;
		}
		if { entryMark == '' } then { return false; }

		# Every Ret in fn must be preceded by spec_pool_release_to(entryMark).
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is n: blk:insts:length();
			if { n > 0 } then {
				local Boolean is isRet: match(on: blk:insts:get(index: n - 1), when: [
					IrInst:Ret: { return true; },
					else: { return false; }
				]);
				if { isRet } then {
					if { n < 2 } then { return false; }
					local Boolean is hasRel: match(on: blk:insts:get(index: n - 2), when: [
						IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
							local Boolean is isRel: callee == RuntimeSymbols:POOL_RELEASE && args:length() == 1;
							local Boolean is isRelTransfer: callee == RuntimeSymbols:POOL_RELEASE_TRANSFER && args:length() == 2;
							return (isRel || isRelTransfer) && args:get(index: 0, default: '') == entryMark;
						},
						else: { return false; }
					]);
					if { !hasRel } then { return false; }
				}
			}
			bi++;
		}
		return true;
	}

	local Function of Boolean is vtableCallMayClaim(
		String is fnPtr, Map of String is vtableCalls, VtableFamily is vtFam,
		Map of IrFunction is fnMap, Map of Boolean is mayClaimToCaller
	){
		if { !vtableCalls:has(key: fnPtr) } then { return true; }
		local Array of String is targets: vtFam:targetsFor(slotKey: vtableCalls:get(key: fnPtr, default: ''));
		if { targets:length() == 0 } then { return true; }
		local Int is ti: 0;
		while { ti < targets:length() } {
			local String is t: targets:get(index: ti, default: '');
			if { !fnMap:has(key: t) || mayClaimToCaller:get(key: t, default: true) } then {
				return true;
			}
			ti++;
		}
		return false;
	}

	local Function of Boolean is fnBodyMayClaim(
		IrFunction is fn, VtableFamily is vtFam, Map of IrFunction is fnMap,
		Map of Boolean is mayClaimToCaller, Map of Boolean is alwaysPanic
	){
		local Map of String is vtableCalls: vtFam:resolveVtableCalls(fn: fn);
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			local Boolean is panicked: false;
			while { ii < blk:insts:length() && !panicked } {
				local IrInst is inst: blk:insts:get(index: ii);
				if { isPanicInst(inst: inst, alwaysPanic: alwaysPanic) } then {
					panicked: true;
				} else {
					if { instMayClaim(inst: inst, vtableCalls: vtableCalls, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller) } then {
						return true;
					}
				}
				ii++;
			}
			bi++;
		}
		return false;
	}

	local Function of Boolean is instMayClaim(
		IrInst is inst, Map of String is vtableCalls, VtableFamily is vtFam,
		Map of IrFunction is fnMap, Map of Boolean is mayClaimToCaller
	){
		return match(on: inst, when: [
			IrInst:AllocObj: { return true; },
			IrInst:IndirectCall: local Function of Boolean(
				String is _dst, Boolean is _hd, IrType is _rt, String is fnPtr, [IrType] is _at, [String] is _args
			){
				return vtableCallMayClaim(fnPtr: fnPtr, vtableCalls: vtableCalls, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller);
			},
			IrInst:IndirectCallVariadic: local Function of Boolean(
				String is _dst, Boolean is _hd, IrType is _rt, String is _fnPtr,
				[IrType] is _ft, [IrType] is _at, [String] is _args
			){
				return true;
			},
			IrInst:IndirectCallAbi: local Function of Boolean(
				String is _dst, Boolean is _hd, String is _ra, String is _ro,
				String is _fnPtr, [String] is _aa, [String] is _args
			){
				return true;
			},
			IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				if { RuntimeSymbols:isPoolClaim(callee: callee) } then { return true; }
				if { RuntimeSymbols:isPoolFrameOrRelease(callee: callee) } then { return false; }
				if { fnMap:has(key: callee) } then {
					return mayClaimToCaller:get(key: callee, default: true);
				}
				return false;
			},
			else: { return false; }
		]);
	}

	local Function of Boolean is instUsesReg(IrInst is inst, String is reg){
		return match(on: inst, when: [
			IrInst:Load: local Function of Boolean(String is dst, String is slot, IrType is ty){ return slot == reg; },
			IrInst:Store: local Function of Boolean(String is slot, String is val, IrType is ty){ return slot == reg || val == reg; },
			IrInst:BinOp: local Function of Boolean(String is dst, String is op, String is lhs, String is rhs, IrType is ty){ return lhs == reg || rhs == reg; },
			IrInst:UnaryOp: local Function of Boolean(String is dst, String is op, String is operand, IrType is ty){ return operand == reg; },
			IrInst:Cmp: local Function of Boolean(String is dst, String is op, String is lhs, String is rhs, IrType is ty){ return lhs == reg || rhs == reg; },
			IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				local Int is i: 0;
				while { i < args:length() } {
					if { args:get(index: i, default: '') == reg } then { return true; }
					i++;
				}
				return false;
			},
			IrInst:IndirectCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				if { fnPtr == reg } then { return true; }
				local Int is i: 0;
				while { i < args:length() } {
					if { args:get(index: i, default: '') == reg } then { return true; }
					i++;
				}
				return false;
			},
			IrInst:IndirectCallVariadic: local Function of Boolean(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				if { fnPtr == reg } then { return true; }
				local Int is i: 0;
				while { i < args:length() } {
					if { args:get(index: i, default: '') == reg } then { return true; }
					i++;
				}
				return false;
			},
			IrInst:IndirectCallAbi: local Function of Boolean(
				String is _d, Boolean is _hd, String is _ra, String is retOutPtr,
				String is fnPtr, [String] is _aa, [String] is args
			){
				if { fnPtr == reg || retOutPtr == reg } then { return true; }
				local Int is i: 0;
				while { i < args:length() } {
					if { args:get(index: i, default: '') == reg } then { return true; }
					i++;
				}
				return false;
			},
			IrInst:FieldPtr: local Function of Boolean(String is dst, String is objPtr, String is structName, Int is fieldIndex){ return objPtr == reg; },
			IrInst:PtrElem: local Function of Boolean(String is dst, String is basePtr, Int is index){ return basePtr == reg; },
			IrInst:IrCast: local Function of Boolean(String is dst, String is val, IrType is fromType, IrType is toType){ return val == reg; },
			IrInst:IrCastU: local Function of Boolean(String is dst, String is val, IrType is fromType, IrType is toType){ return val == reg; },
			IrInst:Retain: local Function of Boolean(String is val){ return val == reg; },
			IrInst:Release: local Function of Boolean(String is val){ return val == reg; },
			IrInst:Ret: local Function of Boolean(Boolean is hasVal, String is val, IrType is ty){ return hasVal && val == reg; },
			IrInst:CondBr: local Function of Boolean(String is cond, String is thenLabel, String is elseLabel){ return cond == reg; },
			else: { return false; }
		]);
	}

	local Function of Boolean is markOnlyUsedInRelease(IrFunction is fn, String is mark){
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				if { instUsesReg(inst: inst, reg: mark) } then {
					local Boolean is isRel: match(on: inst, when: [
						IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
							return callee == RuntimeSymbols:POOL_RELEASE && args:length() == 1 && args:get(index: 0, default: '') == mark;
						},
						else: { return false; }
					]);
					if { !isRel } then { return false; }
				}
				ii++;
			}
			bi++;
		}
		return true;
	}

	local Function is elideInFunction(
		IrFunction is fn, VtableFamily is vtFam, Map of IrFunction is fnMap,
		Map of Boolean is mayClaimToCaller, Map of Boolean is alwaysPanic
	){
		local Map of String is vtableCalls: vtFam:resolveVtableCalls(fn: fn);
		local Map of Int is labelToIdx: Map();
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			labelToIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
			bi++;
		}

		local Map of Boolean is elideMarks: Map();
		bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				local String is mark: match(on: inst, when: [
					IrInst:IrCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						if { hasDst && callee == RuntimeSymbols:POOL_FRAME } then { return dst; }
						return '';
					},
					else: { return ''; }
				]);
				if { mark != '' } then {
					if { markOnlyUsedInRelease(fn: fn, mark: mark) } then {
						if {
							regionIsPoolFree(
								fn: fn, startBlk: bi, startInst: ii + 1, mark: mark,
								labelToIdx: labelToIdx, vtableCalls: vtableCalls, vtFam: vtFam,
								fnMap: fnMap, mayClaimToCaller: mayClaimToCaller, alwaysPanic: alwaysPanic
							)
						} then {
							elideMarks:set(key: mark, value: true);
						}
					}
				}
				ii++;
			}
			bi++;
		}

		if { elideMarks:length() == 0 } then { return; }

		bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local [IrInst] is newInsts: [];
			local [Int] is newLines: [];
			local [Int] is newCols: [];
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				local Boolean is drop: match(on: inst, when: [
					IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						if { hasDst && callee == RuntimeSymbols:POOL_FRAME && elideMarks:has(key: dst) } then { return true; }
						if { callee == RuntimeSymbols:POOL_RELEASE && args:length() == 1 && elideMarks:has(key: args:get(index: 0)) } then { return true; }
						return false;
					},
					else: { return false; }
				]);
				if { !drop } then {
					newInsts:push(item: inst);
					newLines:push(item: blk:instLines:get(index: ii));
					newCols:push(item: blk:instCols:get(index: ii));
				}
				ii++;
			}
			blk:insts: newInsts;
			blk:instLines: newLines;
			blk:instCols: newCols;
			bi++;
		}
	}

	## True when [targetLbl] starts a straight-line error-unwind exit chain that
	## drains an enclosing outer pool frame ([otherMark != mark]) and returns,
	## never branching back into the inner loop or relying on [mark].
	local Function of Boolean is isOuterFrameUnwindExit(
		IrFunction is fn, String is targetLbl, String is mark, Map of Int is labelToIdx
	){
		if { !targetLbl:startsWith(prefix: 'err_unwind') || !labelToIdx:has(key: targetLbl) } then { return false; }
		local String is curLbl: targetLbl;
		local Boolean is sawOuterRelease: false;
		local Int is steps: 0;
		while { steps < 8 } {
			steps++;
			if { !labelToIdx:has(key: curLbl) } then { return false; }
			local IrBlock is blk: fn:blocks:get(index: labelToIdx:get(key: curLbl, default: 0));
			local String is nextLbl: '';
			local Boolean is returned: false;
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Int is st: match(on: blk:insts:get(index: ii), when: [
					IrInst:IrCall: local Function of Int(
						String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is args
					){
						if { callee == RuntimeSymbols:POOL_RELEASE && args:length() == 1 } then {
							if { args:get(index: 0, default: '') == mark } then { return 2; }
							sawOuterRelease: true;
						}
						return 0;
					},
					IrInst:Br: local Function of Int(String is target){
						nextLbl: target;
						return 1;
					},
					IrInst:Ret: {
						returned: true;
						return 1;
					},
					IrInst:CondBr: { return 2; },
					else: { return 0; }
				]);
				if { st == 2 } then { return false; }
				if { st == 1 } then { ii: blk:insts:length(); } else { ii++; }
			}
			if { returned } then { return sawOuterRelease; }
			if { nextLbl == '' } then { return false; }
			curLbl: nextLbl;
		}
		return false;
	}

	local Function of Boolean is regionIsPoolFree(
		IrFunction is fn, Int is startBlk, Int is startInst, String is mark,
		Map of Int is labelToIdx, Map of String is vtableCalls, VtableFamily is vtFam,
		Map of IrFunction is fnMap, Map of Boolean is mayClaimToCaller, Map of Boolean is alwaysPanic
	){
		local [Int] is workBlk: [startBlk];
		local [Int] is workIdx: [startInst];
		local Map of Boolean is visited: Map();
		local Int is wi: 0;

		while { wi < workBlk:length() } {
			local Int is bi: workBlk:get(index: wi);
			local Int is ii: workIdx:get(index: wi);
			wi++;

			local IrBlock is blk: fn:blocks:get(index: bi);
			local Boolean is closed: false;
			while { ii < blk:insts:length() && !closed } {
				local IrInst is inst: blk:insts:get(index: ii);
				local Boolean is isRel: match(on: inst, when: [
					IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						return callee == 'spec_pool_release_to' && args:length() == 1 && args:get(index: 0, default: '') == mark;
					},
					else: { return false; }
				]);
				if { isRel || isPanicInst(inst: inst, alwaysPanic: alwaysPanic) } then {
					closed: true;
				} else {
					if { instMayClaim(inst: inst, vtableCalls: vtableCalls, vtFam: vtFam, fnMap: fnMap, mayClaimToCaller: mayClaimToCaller) } then {
						return false;
					}
				}
				ii++;
			}

			if { !closed && blk:insts:length() > 0 } then {
				local IrInst is term: blk:insts:get(index: blk:insts:length() - 1);
				local Boolean is escapedRet: false;
				match term when [
					IrInst:Br: local Function(String is target){
						if { isOuterFrameUnwindExit(fn: fn, targetLbl: target, mark: mark, labelToIdx: labelToIdx) } then {
							# Outer frame unwind drains and returns without relying on [mark].
						} else {
							if { labelToIdx:has(key: target) && !visited:has(key: target) } then {
								visited:set(key: target, value: true);
								workBlk:push(item: labelToIdx:get(key: target, default: 0));
								workIdx:push(item: 0);
							}
						}
					},
					IrInst:CondBr: local Function(String is cond, String is thenLabel, String is elseLabel){
						if { !isOuterFrameUnwindExit(fn: fn, targetLbl: thenLabel, mark: mark, labelToIdx: labelToIdx) } then {
							if { labelToIdx:has(key: thenLabel) && !visited:has(key: thenLabel) } then {
								visited:set(key: thenLabel, value: true);
								workBlk:push(item: labelToIdx:get(key: thenLabel, default: 0));
								workIdx:push(item: 0);
							}
						}
						if { !isOuterFrameUnwindExit(fn: fn, targetLbl: elseLabel, mark: mark, labelToIdx: labelToIdx) } then {
							if { labelToIdx:has(key: elseLabel) && !visited:has(key: elseLabel) } then {
								visited:set(key: elseLabel, value: true);
								workBlk:push(item: labelToIdx:get(key: elseLabel, default: 0));
								workIdx:push(item: 0);
							}
						}
					},
					IrInst:Ret: local Function(Boolean is _hv, String is _v, IrType is _t){
						escapedRet: true;
					},
					else: { }
				]
				if { escapedRet } then { return false; }
			}
		}
		return true;
	}
}
