#! Package base:compiler:opt
#! Known-type devirtualization and dead-receiver elision pass over IrModule.
##
## 1. Tracks concrete struct types from AllocObj through local SSA registers
##    and devirtualizes vtable IndirectCalls to direct IrCalls.
## 2. Structurally identifies functions that never read %self (and no-op
##    constructors), rewrites unused receiver args to null, and elides
##    non-escaping AllocObj + no-op init + spec_claim_pool sequences.

Class of SpecOptimizer is DevirtPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [SpecOptimizer, VtableFamily]],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'devirt';
	}

	replace Function of Int is order(){
		return 15;
	}

	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	replace Function is runOnModule(IrModule is mod){
		local Map of IrStruct is structMap: Map();
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			structMap:set(key: st:name, value: st);
		}

		local [[String]] is scanned: scanSelfAndInitRange(mod: mod, sIdx: 0, eIdx: mod:functions:length());
		local Map of Boolean is noOpInit: Map();
		local Map of Boolean is unusedSelf: Map();
		each scanned:get(index: 0) { (String is fnm) noOpInit:set(key: fnm, value: true); }
		each scanned:get(index: 1) { (String is fnm) unusedSelf:set(key: fnm, value: true); }

		local Boolean is useClosedWorld: !mod:splitOsShards;
		Process:mapFreeze(m: mod:cachedExportFns);
		local VtableFamily is vtFam: if({ useClosedWorld }, { VtableFamily(mod: mod) }, { VtableFamily(mod: IrModule()) });
		local Map of Boolean is itableKeys: Map();
		if { useClosedWorld } then {
			vtFam:precomputeFnCalls(mod: mod);
			each mod:structs { (IrStruct is st)
				each st:itableKeys { (String is ik)
					itableKeys:set(key: ik, value: true);
				}
			}
		}

		processRange(
			mod: mod, structMap: structMap, noOpInit: noOpInit, unusedSelf: unusedSelf,
			vtFam: vtFam, itableKeys: itableKeys, useClosedWorld: useClosedWorld,
			sIdx: 0, eIdx: mod:functions:length()
		);
	}

	## Parallelizes no-op init/self analysis and per-function devirtualization across [threads] workers.
	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			runOnModule(mod: mod);
			return;
		}
		local Map of IrStruct is structMap: Map();
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			st:freezeLookupMaps();
			structMap:set(key: st:name, value: st);
		}
		Process:mapFreeze(m: structMap);

		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of [[String]]] is scanTasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			scanTasks:push(item: spawnScanWorker(scope: scope, mod: mod, sIdx: sIdx, eIdx: eIdx));
		}
		local Map of Boolean is noOpInit: Map();
		local Map of Boolean is unusedSelf: Map();
		times scanTasks:length() { (Int is wi)
			local [[String]] is part: scanTasks:get(index: wi):await();
			each part:get(index: 0) { (String is fnm) noOpInit:set(key: fnm, value: true); }
			each part:get(index: 1) { (String is fnm) unusedSelf:set(key: fnm, value: true); }
		}
		Process:mapFreeze(m: noOpInit);
		Process:mapFreeze(m: unusedSelf);

		local Boolean is useClosedWorld: !mod:splitOsShards;
		Process:mapFreeze(m: mod:cachedExportFns);
		local VtableFamily is vtFam: if({ useClosedWorld }, { VtableFamily(mod: mod) }, { VtableFamily(mod: IrModule()) });
		local Map of Boolean is itableKeys: Map();
		if { useClosedWorld } then {
			vtFam:precomputeFnCallsScoped(mod: mod, scope: scope, threads: threads);
			each mod:structs { (IrStruct is st)
				each st:itableKeys { (String is ik)
					itableKeys:set(key: ik, value: true);
				}
			}
		}
		Process:mapFreeze(m: itableKeys);

		local [Task of Int] is procTasks: [];
		curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			procTasks:push(item: spawnProcessWorker(
				scope: scope, mod: mod, structMap: structMap, noOpInit: noOpInit, unusedSelf: unusedSelf,
				vtFam: vtFam, itableKeys: itableKeys, useClosedWorld: useClosedWorld, sIdx: sIdx, eIdx: eIdx
			));
		}
		times procTasks:length() { (Int is wi)
			procTasks:get(index: wi):await();
		}
	}

	local Function of [[String]] is scanSelfAndInitRange(IrModule is mod, Int is sIdx, Int is eIdx){
		local [String] is noOps: [];
		local [String] is unused: [];
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				if { isNoOpInit(fn: fn) } then { noOps:push(item: fn:name); }
				if { fnNeverReadsSelf(fn: fn) } then { unused:push(item: fn:name); }
			}
		}
		return [noOps, unused];
	}

	local Function of Task of [[String]] is spawnScanWorker(ThreadScope is scope, IrModule is mod, Int is sIdx, Int is eIdx){
		local >>IrModule<< is modQ: ();
		local >>DevirtPass<< is passQ: ();
		modQ:push(item: mod);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of [[String]](){
			local DevirtPass is p: passQ:pop(default: DevirtPass());
			return p:scanSelfAndInitRange(mod: modQ:pop(default: IrModule()), sIdx: sIdx, eIdx: eIdx);
		});
	}

	local Function is processRange(
		IrModule is mod, Map of IrStruct is structMap, Map of Boolean is noOpInit, Map of Boolean is unusedSelf,
		VtableFamily is vtFam, Map of Boolean is itableKeys, Boolean is useClosedWorld, Int is sIdx, Int is eIdx
	){
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				local Boolean is fnClosedWorld: useClosedWorld && !mod:cachedExportFns:has(key: fn:name);
				processFunction(
					fn: fn, structMap: structMap, noOpInit: noOpInit, unusedSelf: unusedSelf,
					vtFam: vtFam, itableKeys: itableKeys, useClosedWorld: fnClosedWorld
				);
			}
		}
	}

	local Function of Task of Int is spawnProcessWorker(
		ThreadScope is scope, IrModule is mod, Map of IrStruct is structMap, Map of Boolean is noOpInit,
		Map of Boolean is unusedSelf, VtableFamily is vtFam, Map of Boolean is itableKeys,
		Boolean is useClosedWorld, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of IrStruct<< is smQ: ();
		local >>Map of Boolean<< is noQ: ();
		local >>Map of Boolean<< is usQ: ();
		local >>VtableFamily<< is vtQ: ();
		local >>Map of Boolean<< is ikQ: ();
		local >>DevirtPass<< is passQ: ();
		modQ:push(item: mod);
		smQ:push(item: structMap);
		noQ:push(item: noOpInit);
		usQ:push(item: unusedSelf);
		vtQ:push(item: vtFam);
		ikQ:push(item: itableKeys);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Int(){
			local DevirtPass is p: passQ:pop(default: DevirtPass());
			p:processRange(
				mod: modQ:pop(default: IrModule()),
				structMap: smQ:pop(default: Map()),
				noOpInit: noQ:pop(default: Map()),
				unusedSelf: usQ:pop(default: Map()),
				vtFam: vtQ:pop(default: VtableFamily(mod: IrModule())),
				itableKeys: ikQ:pop(default: Map()),
				useClosedWorld: useClosedWorld,
				sIdx: sIdx,
				eIdx: eIdx
			);
			return 0;
		});
	}

	## True if fn has 1 block, >=1 param (%self), and only stores params into
	## allocas and returns void (no calls, no field writes, no side effects).
	local Function of Boolean is isNoOpInit(IrFunction is fn){
		if { fn:blocks:length() != 1 || fn:params:length() == 0 } then { return false; }
		if { fn:retType != IrType:Void } then { return false; }
		local IrBlock is blk: fn:blocks:get(index: 0);
		local Map of Boolean is allocas: Map();
		local Int is ii: 0;
		while { ii < blk:insts:length() } {
			local IrInst is inst: blk:insts:get(index: ii);
			local Boolean is ok: match(on: inst, when: [
				IrInst:Alloca: local Function of Boolean(String is slot, IrType is ty){
					allocas:set(key: slot, value: true);
					return true;
				},
				IrInst:Store: local Function of Boolean(String is slot, String is val, IrType is ty){
					return allocas:has(key: slot);
				},
				IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
					return RuntimeSymbols:isPoolFrameOrRelease(callee: callee);
				},
				IrInst:Ret: local Function of Boolean(Boolean is hasVal, String is val, IrType is ty){
					return !hasVal;
				},
				else: { return false; }
			]);
			if { !ok } then { return false; }
			ii++;
		}
		return true;
	}

	## True if fn has >=1 param (%self) and %self is only ever stored into its
	## entry alloca slot (never loaded or passed anywhere else).
	local Function of Boolean is fnNeverReadsSelf(IrFunction is fn){
		if { fn:params:length() == 0 } then { return false; }
		local String is selfName: fn:params:get(index: 0):name;
		local Map of Boolean is selfSlots: Map();

		# Find alloca slots that only receive selfName.
		if { fn:blocks:length() > 0 } then {
			local IrBlock is entry: fn:blocks:get(index: 0);
			times entry:insts:length() { (Int is ii)
				match entry:insts:get(index: ii) when [
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						if { val == selfName } then { selfSlots:set(key: slot, value: true); }
					},
					else: { }
				]
			}
		}

		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				local Boolean is bad: match(on: inst, when: [
					IrInst:Store: local Function of Boolean(String is slot, String is val, IrType is ty){
						if { val == selfName && selfSlots:has(key: slot) } then { return false; }
						return val == selfName || slot == selfName || selfSlots:has(key: slot);
					},
					IrInst:Load: local Function of Boolean(String is dst, String is slot, IrType is ty){
						return slot == selfName || selfSlots:has(key: slot);
					},
					IrInst:FieldPtr: local Function of Boolean(String is dst, String is objPtr, String is structName, Int is fieldIndex){
						return objPtr == selfName;
					},
					IrInst:PtrElem: local Function of Boolean(String is dst, String is basePtr, Int is index){
						return basePtr == selfName;
					},
					IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						local Int is ai: 0;
						while { ai < args:length() } {
							if { args:get(index: ai, default: '') == selfName } then { return true; }
							ai++;
						}
						return false;
					},
					IrInst:IrCallVariadic: local Function of Boolean(
						String is dst, Boolean is hasDst, IrType is retType, String is callee,
						[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
					){
						local Int is ai: 0;
						while { ai < args:length() } {
							if { args:get(index: ai, default: '') == selfName } then { return true; }
							ai++;
						}
						return false;
					},
					IrInst:IndirectCall: local Function of Boolean(
						String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args
					){
						if { fnPtr == selfName } then { return true; }
						local Int is ai: 0;
						while { ai < args:length() } {
							if { args:get(index: ai, default: '') == selfName } then { return true; }
							ai++;
						}
						return false;
					},
					IrInst:IndirectCallVariadic: local Function of Boolean(
						String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
						[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
					){
						if { fnPtr == selfName } then { return true; }
						local Int is ai: 0;
						while { ai < args:length() } {
							if { args:get(index: ai, default: '') == selfName } then { return true; }
							ai++;
						}
						return false;
					},
					IrInst:IndirectCallAbi: local Function of Boolean(
						String is _d, Boolean is _hd, String is _ra, String is retOutPtr,
						String is fnPtr, [String] is _aa, [String] is args
					){
						if { fnPtr == selfName || retOutPtr == selfName } then { return true; }
						local Int is ai: 0;
						while { ai < args:length() } {
							if { args:get(index: ai, default: '') == selfName } then { return true; }
							ai++;
						}
						return false;
					},
					IrInst:Retain: local Function of Boolean(String is val){ return val == selfName; },
					IrInst:Release: local Function of Boolean(String is val){ return val == selfName; },
					IrInst:Ret: local Function of Boolean(Boolean is hasVal, String is val, IrType is ty){ return hasVal && val == selfName; },
					IrInst:IrCast: local Function of Boolean(String is dst, String is val, IrType is fromType, IrType is toType){ return val == selfName; },
					IrInst:IrCastU: local Function of Boolean(String is dst, String is val, IrType is fromType, IrType is toType){ return val == selfName; },
					IrInst:Cmp: local Function of Boolean(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
						return lhs == selfName || rhs == selfName;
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

	local Function is collapseDevirtBranches(IrFunction is fn, Map of String is devirtTargets){
		if { devirtTargets:length() == 0 } then { return; }
		local Map of IrBlock is blkByLabel: Map();
		each fn:blocks { (IrBlock is b)
			blkByLabel:set(key: b:label, value: b);
		}
		local Map of Boolean is dropped: Map();
		each fn:blocks { (IrBlock is blk)
			local Int is n: blk:insts:length();
			if { n > 0 } then {
				local IrInst is last: blk:insts:get(index: n - 1);
				local String is newTarget: match(on: last, when: [
					IrInst:CondBr: local Function of String(String is _c, String is tLbl, String is eLbl){
						if { devirtTargets:has(key: tLbl) && eLbl:startsWith(prefix: 'dir_call_') && blkByLabel:has(key: eLbl) } then {
							local String is expected: devirtTargets:get(key: tLbl, default: '');
							local IrBlock is dBlk: blkByLabel:get(key: eLbl, default: IrBlock(label: ''));
							local Boolean is matched: false;
							each dBlk:insts { (IrInst is di)
								match di when [
									IrInst:IrCall: local Function(
										String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _av
									){
										if { callee == expected } then { matched: true; }
									},
									else: {}
								]
							}
							if { matched } then {
								dropped:set(key: tLbl, value: true);
								return eLbl;
							}
						}
						return '';
					},
					else: { return ''; }
				]);
				if { newTarget != '' } then {
					blk:insts:set(index: n - 1, item: IrInst:Br(target: newTarget));
				}
			}
		}
		if { dropped:length() == 0 } then { return; }
		local [IrBlock] is kept: [];
		each fn:blocks { (IrBlock is b)
			if { !dropped:has(key: b:label) } then {
				kept:push(item: b);
			}
		}
		fn:blocks: kept;
	}

	local Function of [String] is nullUnusedSelfArg(String is target, Map of Boolean is unusedSelf, [IrType] is argTypes, [String] is args){
		if { unusedSelf:has(key: target) && args:length() > 0 && argTypes:length() > 0
			&& argTypes:get(index: 0) == IrType:Ptr
			&& args:get(index: 0, default: '') != 'null' } then {
			local [String] is nulled: ['null'];
			range 1 args:length() { (Int is ai)
				nulled:push(item: args:get(index: ai, default: ''));
			}
			return nulled;
		}
		return args;
	}

	local Function is dropBypassedVtableFor(IrFunction is fn, Map of String is vtAlias){
		if { vtAlias:length() == 0 } then { return; }
		each fn:blocks { (IrBlock is blk)
			local [IrInst] is newInsts: [];
			local [Int] is newLines: [];
			local [Int] is newCols: [];
			times blk:insts:length() { (Int is ii)
				local IrInst is inst: blk:insts:get(index: ii);
				local Boolean is drop: match(on: inst, when: [
					IrInst:IrCall: local Function of Boolean(
						String is dst, Boolean is hasDst, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
					){
						return hasDst && callee == '__spec_vtable_for' && vtAlias:has(key: dst);
					},
					else: { return false; }
				]);
				if { !drop } then {
					newInsts:push(item: inst);
					newLines:push(item: blk:instLines:get(index: ii));
					newCols:push(item: blk:instCols:get(index: ii));
				}
			}
			blk:insts: newInsts;
			blk:instLines: newLines;
			blk:instCols: newCols;
		}
	}

	local Function of String is resolveDevirtTarget(
		String is fnPtr,
		Map of String is fnPtrTarget,
		Map of String is vtableCalls,
		VtableFamily is vtFam,
		Boolean is useClosedWorld
	){
		local String is target: fnPtrTarget:get(key: fnPtr, default: '');
		if { target == '' && useClosedWorld && vtableCalls:has(key: fnPtr) } then {
			local Array of String is targets: vtFam:targetsFor(slotKey: vtableCalls:get(key: fnPtr, default: ''));
			if { targets:length() == 1 } then {
				return targets:get(index: 0, default: '');
			}
		}
		return target;
	}

	local Function of IrInst is rewritePtrElem(
		IrInst is inst,
		String is dst,
		String is basePtr,
		Int is index,
		Map of IrStruct is structMap,
		Map of String is vtAlias,
		Map of String is vtLoadedType,
		Map of String is vtRecvStruct,
		Map of String is fnSlotTarget
	){
		local String is effBase: if({ vtAlias:has(key: basePtr) }, { vtAlias:get(key: basePtr, default: basePtr) }, { basePtr });
		if { vtLoadedType:has(key: effBase) } then {
			local String is sname: vtLoadedType:get(key: effBase, default: '');
			if { structMap:has(key: sname) } then {
				local IrStruct is st: structMap:get(key: sname, default: IrStruct(name: ''));
				local String is recvS: vtRecvStruct:get(key: effBase, default: '');
				local String is target: st:resolveVtableFn(recvStruct: recvS, slot: index);
				if { target != '' && target != 'null' } then {
					fnSlotTarget:set(key: dst, value: target);
				}
			}
		}
		if { effBase != basePtr } then {
			return IrInst:PtrElem(dst: dst, basePtr: effBase, index: index);
		}
		return inst;
	}

	local Function is processFunction(
		IrFunction is fn,
		Map of IrStruct is structMap,
		Map of Boolean is noOpInit,
		Map of Boolean is unusedSelf,
		VtableFamily is vtFam,
		Map of Boolean is itableKeys,
		Boolean is useClosedWorld
	){
		# Pass 1: Track known struct types from AllocObj and devirtualize IndirectCalls.
		local Map of String is knownType: Map();
		local Map of String is vtPtrType: Map();
		local Map of String is vtLoadedType: Map();
		local Map of String is vtRecvStruct: Map();
		local Map of String is tagStruct: Map();
		local Map of String is fnSlotTarget: Map();
		local Map of String is fnPtrTarget: Map();
		local Map of String is devirtTargets: Map();
		local Map of String is vtAlias: Map();
		local Map of String is vtableCalls: if({ useClosedWorld }, { vtFam:resolveVtableCalls(fn: fn) }, { Map() });

		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				local IrInst is nextInst: match(on: inst, when: [
					IrInst:AllocObj: local Function of IrInst(String is dst, String is structName, String is destroyFn){
						knownType:set(key: dst, value: structName);
						return inst;
					},
					IrInst:FieldPtr: local Function of IrInst(String is dst, String is objPtr, String is structName, Int is fieldIndex){
						if { fieldIndex == 1 && knownType:has(key: objPtr) } then {
							vtPtrType:set(key: dst, value: knownType:get(key: objPtr, default: ''));
						}
						return inst;
					},
					IrInst:Load: local Function of IrInst(String is dst, String is slot, IrType is ty){
						if { vtPtrType:has(key: slot) } then {
							vtLoadedType:set(key: dst, value: vtPtrType:get(key: slot, default: ''));
						} else {
							if { fnSlotTarget:has(key: slot) } then {
								fnPtrTarget:set(key: dst, value: fnSlotTarget:get(key: slot, default: ''));
							}
						}
						return inst;
					},
					IrInst:GlobalAddr: local Function of IrInst(String is dst, String is globalName){
						if { globalName:startsWith(prefix: '.typename.') } then {
							tagStruct:set(key: dst, value: globalName:substring(start: 10, end: globalName:length()));
						}
						return inst;
					},
					IrInst:PtrElem: local Function of IrInst(String is dst, String is basePtr, Int is index){
						return rewritePtrElem(
							inst: inst, dst: dst, basePtr: basePtr, index: index,
							structMap: structMap, vtAlias: vtAlias, vtLoadedType: vtLoadedType,
							vtRecvStruct: vtRecvStruct, fnSlotTarget: fnSlotTarget
						);
					},
					IrInst:IndirectCall: local Function of IrInst(
						String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args
					){
						local String is target: resolveDevirtTarget(
							fnPtr: fnPtr, fnPtrTarget: fnPtrTarget, vtableCalls: vtableCalls,
							vtFam: vtFam, useClosedWorld: useClosedWorld
						);
						if { target != '' } then {
							if { blk:label:startsWith(prefix: 'vt_call_') } then {
								devirtTargets:set(key: blk:label, value: target);
							}
							local [String] is newArgs: nullUnusedSelfArg(target: target, unusedSelf: unusedSelf, argTypes: argTypes, args: args);
							return IrInst:IrCall(
								dst: dst, hasDst: hasDst, retType: retType, callee: target, argTypes: argTypes, args: newArgs
							);
						}
						return inst;
					},
					IrInst:IrCall: local Function of IrInst(
						String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args
					){
						if { hasDst && callee == '__spec_vtable_for' && args:length() >= 2 && tagStruct:has(key: args:get(index: 1)) } then {
							local String is tagS: tagStruct:get(key: args:get(index: 1), default: '');
							if { vtLoadedType:has(key: args:get(index: 0)) } then {
								vtLoadedType:set(key: dst, value: vtLoadedType:get(key: args:get(index: 0), default: ''));
								vtRecvStruct:set(key: dst, value: tagS);
							}
							if { useClosedWorld && !itableKeys:has(key: tagS) } then {
								vtAlias:set(key: dst, value: args:get(index: 0, default: ''));
							}
							return inst;
						}
						local [String] is newArgs: nullUnusedSelfArg(target: callee, unusedSelf: unusedSelf, argTypes: argTypes, args: args);
						if { newArgs != args } then {
							return IrInst:IrCall(
								dst: dst, hasDst: hasDst, retType: retType, callee: callee, argTypes: argTypes, args: newArgs
							);
						}
						return inst;
					},
					else: { return inst; }
				]);
				blk:insts:set(index: ii, item: nextInst);
				ii++;
			}
			bi++;
		}

		collapseDevirtBranches(fn: fn, devirtTargets: devirtTargets);
		dropBypassedVtableFor(fn: fn, vtAlias: vtAlias);
		if { knownType:length() == 0 } then { return; }

		removeDeadVtableLoads(fn: fn, vtPtrType: vtPtrType, vtLoadedType: vtLoadedType, fnSlotTarget: fnSlotTarget, fnPtrTarget: fnPtrTarget);
		elideDeadAllocs(fn: fn, knownType: knownType, noOpInit: noOpInit);
	}

	local Function is elideDeadAllocs(
		IrFunction is fn,
		Map of String is knownType,
		Map of Boolean is noOpInit
	){
		# Fold Cmp(!=, allocReg, null) -> ConstBool(true) and elide AllocObj + noOpInit + spec_claim_pool.
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				local IrInst is nextInst: match(on: inst, when: [
					IrInst:Cmp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
						if { op == '!=' && rhs == 'null' && knownType:has(key: lhs) } then {
							return IrInst:ConstBool(dst: dst, value: true);
						}
						return inst;
					},
					else: { return inst; }
				]);
				blk:insts:set(index: ii, item: nextInst);
				ii++;
			}
			bi++;
		}

		local Map of Boolean is deadAllocs: Map();
		local Map of Boolean is badAllocs: Map();
		bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				scanUsesForAlloc(inst: blk:insts:get(index: ii), knownType: knownType, noOpInit: noOpInit, badAllocs: badAllocs);
			}
			bi++;
		}

		bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:AllocObj: local Function(String is dst, String is structName, String is destroyFn){
						if { !badAllocs:has(key: dst) } then { deadAllocs:set(key: dst, value: true); }
					},
					else: { }
				]
			}
			bi++;
		}
		if { deadAllocs:length() == 0 } then { return; }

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
					IrInst:AllocObj: local Function of Boolean(String is dst, String is structName, String is destroyFn){
						return deadAllocs:has(key: dst);
					},
					IrInst:IrCall: local Function of Boolean(
						String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args
					){
						if { args:length() == 1 && deadAllocs:has(key: args:get(index: 0)) } then {
							return callee == RuntimeSymbols:CLAIM_POOL || noOpInit:has(key: callee);
						}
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

	local Function is removeDeadVtableLoads(
		IrFunction is fn,
		Map of String is vtPtrType,
		Map of String is vtLoadedType,
		Map of String is fnSlotTarget,
		Map of String is fnPtrTarget
	){
		# Iterate to drop unused fnPtr -> fnSlot -> vtLoaded -> vtPtr chain.
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			local Map of Boolean is usedRegs: Map();
			local Int is bi: 0;
			while { bi < fn:blocks:length() } {
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					collectUsedRegs(inst: blk:insts:get(index: ii), usedRegs: usedRegs);
				}
				bi++;
			}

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
						IrInst:FieldPtr: local Function of Boolean(String is dst, String is objPtr, String is structName, Int is fieldIndex){
							return vtPtrType:has(key: dst) && !usedRegs:has(key: dst);
						},
						IrInst:PtrElem: local Function of Boolean(String is dst, String is basePtr, Int is index){
							return fnSlotTarget:has(key: dst) && !usedRegs:has(key: dst);
						},
						IrInst:Load: local Function of Boolean(String is dst, String is slot, IrType is ty){
							return (vtLoadedType:has(key: dst) || fnPtrTarget:has(key: dst)) && !usedRegs:has(key: dst);
						},
						else: { return false; }
					]);
					if { drop } then {
						changed: true;
					} else {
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
	}

	local Function is collectUsedRegs(IrInst is inst, Map of Boolean is usedRegs){
		match inst when [
			IrInst:Load: local Function(String is dst, String is slot, IrType is ty){ usedRegs:set(key: slot, value: true); },
			IrInst:Store: local Function(String is slot, String is val, IrType is ty){ usedRegs:set(key: slot, value: true); usedRegs:set(key: val, value: true); },
			IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				usedRegs:set(key: lhs, value: true);
				usedRegs:set(key: rhs, value: true);
			},
			IrInst:UnaryOp: local Function(String is dst, String is op, String is operand, IrType is ty){ usedRegs:set(key: operand, value: true); },
			IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				usedRegs:set(key: lhs, value: true);
				usedRegs:set(key: rhs, value: true);
			},
			IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				local Int is i: 0;
				while { i < args:length() } { usedRegs:set(key: args:get(index: i, default: ''), value: true); i++; }
			},
			IrInst:IrCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is callee,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				local Int is i: 0;
				while { i < args:length() } { usedRegs:set(key: args:get(index: i, default: ''), value: true); i++; }
			},
			IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				usedRegs:set(key: fnPtr, value: true);
				local Int is i: 0;
				while { i < args:length() } { usedRegs:set(key: args:get(index: i, default: ''), value: true); i++; }
			},
			IrInst:IndirectCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				usedRegs:set(key: fnPtr, value: true);
				local Int is i: 0;
				while { i < args:length() } { usedRegs:set(key: args:get(index: i, default: ''), value: true); i++; }
			},
			IrInst:IndirectCallAbi: local Function(
				String is _d, Boolean is _hd, String is _ra, String is retOutPtr,
				String is fnPtr, [String] is _aa, [String] is args
			){
				if { retOutPtr != '' } then { usedRegs:set(key: retOutPtr, value: true); }
				usedRegs:set(key: fnPtr, value: true);
				local Int is i: 0;
				while { i < args:length() } { usedRegs:set(key: args:get(index: i, default: ''), value: true); i++; }
			},
			IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is structName, Int is fieldIndex){ usedRegs:set(key: objPtr, value: true); },
			IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){ usedRegs:set(key: basePtr, value: true); },
			IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){ usedRegs:set(key: val, value: true); },
			IrInst:IrCastU: local Function(String is dst, String is val, IrType is fromType, IrType is toType){ usedRegs:set(key: val, value: true); },
			IrInst:Retain: local Function(String is val){ usedRegs:set(key: val, value: true); },
			IrInst:Release: local Function(String is val){ usedRegs:set(key: val, value: true); },
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){ if { hasVal } then { usedRegs:set(key: val, value: true); } },
			IrInst:CondBr: local Function(String is cond, String is thenLabel, String is elseLabel){ usedRegs:set(key: cond, value: true); },
			else: { }
		]
	}

	local Function is scanUsesForAlloc(
		IrInst is inst,
		Map of String is knownType,
		Map of Boolean is noOpInit,
		Map of Boolean is badAllocs
	){
		match inst when [
			IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				local Boolean is safeCall: args:length() == 1 && (callee == RuntimeSymbols:CLAIM_POOL || noOpInit:has(key: callee));
				times args:length() { (Int is i)
					local String is a: args:get(index: i, default: '');
					if { knownType:has(key: a) && !(safeCall && i == 0) } then {
						badAllocs:set(key: a, value: true);
					}
				}
			},
			IrInst:IrCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is callee,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				times args:length() { (Int is i)
					local String is a: args:get(index: i, default: '');
					if { knownType:has(key: a) } then {
						badAllocs:set(key: a, value: true);
					}
				}
			},
			IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				if { knownType:has(key: fnPtr) } then { badAllocs:set(key: fnPtr, value: true); }
				times args:length() { (Int is i)
					local String is a: args:get(index: i, default: '');
					if { knownType:has(key: a) } then { badAllocs:set(key: a, value: true); }
				}
			},
			IrInst:IndirectCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				if { knownType:has(key: fnPtr) } then { badAllocs:set(key: fnPtr, value: true); }
				times args:length() { (Int is i)
					local String is a: args:get(index: i, default: '');
					if { knownType:has(key: a) } then { badAllocs:set(key: a, value: true); }
				}
			},
			IrInst:IndirectCallAbi: local Function(
				String is _d, Boolean is _hd, String is _ra, String is retOutPtr,
				String is fnPtr, [String] is _aa, [String] is args
			){
				if { retOutPtr != '' && knownType:has(key: retOutPtr) } then { badAllocs:set(key: retOutPtr, value: true); }
				if { knownType:has(key: fnPtr) } then { badAllocs:set(key: fnPtr, value: true); }
				times args:length() { (Int is i)
					local String is a: args:get(index: i, default: '');
					if { knownType:has(key: a) } then { badAllocs:set(key: a, value: true); }
				}
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is ty){
				if { knownType:has(key: val) } then { badAllocs:set(key: val, value: true); }
				if { knownType:has(key: slot) } then { badAllocs:set(key: slot, value: true); }
			},
			IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is structName, Int is fieldIndex){
				if { knownType:has(key: objPtr) } then { badAllocs:set(key: objPtr, value: true); }
			},
			IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){
				if { knownType:has(key: basePtr) } then { badAllocs:set(key: basePtr, value: true); }
			},
			IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				if { knownType:has(key: val) } then { badAllocs:set(key: val, value: true); }
			},
			IrInst:IrCastU: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				if { knownType:has(key: val) } then { badAllocs:set(key: val, value: true); }
			},
			IrInst:Retain: local Function(String is val){
				if { knownType:has(key: val) } then { badAllocs:set(key: val, value: true); }
			},
			IrInst:Release: local Function(String is val){
				if { knownType:has(key: val) } then { badAllocs:set(key: val, value: true); }
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
				if { hasVal && knownType:has(key: val) } then { badAllocs:set(key: val, value: true); }
			},
			IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { knownType:has(key: lhs) } then { badAllocs:set(key: lhs, value: true); }
				if { knownType:has(key: rhs) } then { badAllocs:set(key: rhs, value: true); }
			},
			else: { }
		]
	}
}
