#! Package base:compiler:opt
#! Interprocedural read-only ARC borrow elision pass over IrModule.
##
## 1. Runs a fixed-point analysis over all defined functions in [IrModule] to
##    identify memory-read-only functions: functions that only store into
##    non-escaping local allocas, emit no explicit Release or AllocObj or
##    IndirectCall, and only call pool intrinsics, pure read-only intrinsics,
##    or other memory-read-only defined functions.
## 2. Within each memory-read-only function, tracks caller-owned live pointer
##    registers (parameters, immortal string constants, casts, non-escaping
##    local slots holding only caller-owned pointers, and fields loaded from
##    caller-owned pointers).
## 3. Elides adjacent `Retain(v); spec_claim_pool(v)` pairs when [v] is a
##    caller-owned live register. Removing both preserves the net refcount (+0)
##    and enables downstream [PoolElisionPass] to remove the enclosing pool
##    frame when no claims remain.

Class of SpecOptimizer is ArcBorrowPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [SpecOptimizer, VtableFamily, PanicAnalysis]],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	Int is passOrder: 19;
	String is passName: 'arc-borrow';

	replace Function is init(Int is passOrder: 19, String is passName: 'arc-borrow'){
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

	local Function of [String] is borrowRange(
		IrModule is mod,
		VtableFamily is vtFam,
		Map of Boolean is definedFns,
		Map of Boolean is readOnly,
		Map of Boolean is alwaysPanic,
		Int is sIdx,
		Int is eIdx
	){
		local [String] is claimed: [];
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				if { readOnly:get(key: fn:name, default: false) } then {
					elideBorrowedRetains(fn: fn);
				} else {
					elideBorrowedRetainsInPoolRegions(
						fn: fn, vtFam: vtFam, definedFns: definedFns, readOnly: readOnly, alwaysPanic: alwaysPanic
					);
				}
				if { fnReturnsClaimedPtr(fn: fn) } then {
					claimed:push(item: fn:name);
				}
			}
		}
		return claimed;
	}

	local Function is dupClaimRange(IrModule is mod, Map of Boolean is returnsClaimed, Int is sIdx, Int is eIdx){
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				elideDuplicatePoolClaims(fn: fn, returnsClaimed: returnsClaimed);
			}
		}
	}

	local Function of Task of [String] is spawnBorrowWorker(
		ThreadScope is scope,
		IrModule is mod,
		VtableFamily is vtFam,
		Map of Boolean is definedFns,
		Map of Boolean is readOnly,
		Map of Boolean is alwaysPanic,
		Int is sIdx,
		Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>VtableFamily<< is vtQ: ();
		local >>Map of Boolean<< is defQ: ();
		local >>Map of Boolean<< is roQ: ();
		local >>Map of Boolean<< is panQ: ();
		local >>ArcBorrowPass<< is passQ: ();
		modQ:push(item: mod);
		vtQ:push(item: vtFam);
		defQ:push(item: definedFns);
		roQ:push(item: readOnly);
		panQ:push(item: alwaysPanic);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of [String](){
			local ArcBorrowPass is p: passQ:pop(default: ArcBorrowPass());
			return p:borrowRange(
				mod: modQ:pop(default: IrModule()),
				vtFam: vtQ:pop(default: VtableFamily(mod: IrModule())),
				definedFns: defQ:pop(default: Map()),
				readOnly: roQ:pop(default: Map()),
				alwaysPanic: panQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
		});
	}

	local Function of Task of Int is spawnDupClaimWorker(
		ThreadScope is scope,
		IrModule is mod,
		Map of Boolean is returnsClaimed,
		Int is sIdx,
		Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is rcQ: ();
		local >>ArcBorrowPass<< is passQ: ();
		modQ:push(item: mod);
		rcQ:push(item: returnsClaimed);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Int(){
			local ArcBorrowPass is p: passQ:pop(default: ArcBorrowPass());
			p:dupClaimRange(mod: modQ:pop(default: IrModule()), returnsClaimed: rcQ:pop(default: Map()), sIdx: sIdx, eIdx: eIdx);
			return 0;
		});
	}

	local Function of Map of [String] is scanReadOnlyRange(
		IrModule is mod, VtableFamily is vtFam, Map of Boolean is definedFns, Map of Boolean is alwaysPanic,
		Int is sIdx, Int is eIdx
	){
		local Map of [String] is out: Map();
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && isLocallyReadOnly(fn: fn, vtFam: vtFam) } then {
				local [String] is deps: [];
				if { collectReadOnlyDeps(fn: fn, vtFam: vtFam, definedFns: definedFns, alwaysPanic: alwaysPanic, outDeps: deps) } then {
					out:set(key: fn:name, value: deps);
				}
			}
		}
		return out;
	}

	local Function of Task of Map of [String] is spawnReadOnlyScanWorker(
		ThreadScope is scope, IrModule is mod, VtableFamily is vtFam,
		Map of Boolean is definedFns, Map of Boolean is alwaysPanic, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>VtableFamily<< is vtQ: ();
		local >>Map of Boolean<< is defQ: ();
		local >>Map of Boolean<< is panQ: ();
		local >>ArcBorrowPass<< is passQ: ();
		modQ:push(item: mod);
		vtQ:push(item: vtFam);
		defQ:push(item: definedFns);
		panQ:push(item: alwaysPanic);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Map of [String](){
			local ArcBorrowPass is p: passQ:pop(default: ArcBorrowPass());
			return p:scanReadOnlyRange(
				mod: modQ:pop(default: IrModule()),
				vtFam: vtQ:pop(default: VtableFamily(mod: IrModule())),
				definedFns: defQ:pop(default: Map()),
				alwaysPanic: panQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
		});
	}

	local Function is propagateReadOnly(Map of [String] is depsByFn, Map of Boolean is readOnly){
		local Array of String is candNames: depsByFn:keys();
		times candNames:length() { (Int is ci)
			readOnly:set(key: candNames:get(index: ci, default: ''), value: true);
		}
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			times candNames:length() { (Int is ci)
				local String is fnm: candNames:get(index: ci, default: '');
				if { readOnly:get(key: fnm, default: false) } then {
					local [String] is deps: depsByFn:get(key: fnm, default: []);
					local Int is di: 0;
					local Boolean is ok: true;
					while { di < deps:length() && ok } {
						if { !readOnly:get(key: deps:get(index: di), default: false) } then {
							ok: false;
						}
						di++;
					}
					if { !ok } then {
						readOnly:set(key: fnm, value: false);
						changed: true;
					}
				}
			}
		}
	}

	local Function is analyzeModule(
		IrModule is mod, VtableFamily is vtFam,
		Map of Boolean is definedFns, Map of Boolean is alwaysPanic, Map of Boolean is readOnly
	){
		vtFam:precomputeFnCalls(mod: mod);
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				definedFns:set(key: fn:name, value: true);
			}
		}
		local Map of Boolean is panics: PanicAnalysis:compute(mod: mod);
		each panics:keys() { (String is pk)
			alwaysPanic:set(key: pk, value: true);
		}
		local Map of [String] is depsByFn: scanReadOnlyRange(
			mod: mod, vtFam: vtFam, definedFns: definedFns, alwaysPanic: alwaysPanic, sIdx: 0, eIdx: mod:functions:length()
		);
		propagateReadOnly(depsByFn: depsByFn, readOnly: readOnly);
	}

	local Function is analyzeModuleScoped(
		IrModule is mod, VtableFamily is vtFam, ThreadScope is scope, Int is threads,
		Map of Boolean is definedFns, Map of Boolean is alwaysPanic, Map of Boolean is readOnly
	){
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			analyzeModule(mod: mod, vtFam: vtFam, definedFns: definedFns, alwaysPanic: alwaysPanic, readOnly: readOnly);
			return;
		}
		vtFam:precomputeFnCallsScoped(mod: mod, scope: scope, threads: threads);
		times nFn { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				definedFns:set(key: fn:name, value: true);
			}
		}
		local Map of Boolean is panics: PanicAnalysis:computeScoped(mod: mod, scope: scope, threads: threads);
		each panics:keys() { (String is pk)
			alwaysPanic:set(key: pk, value: true);
		}
		Process:mapFreeze(m: definedFns);
		Process:mapFreeze(m: alwaysPanic);

		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of Map of [String]] is scanTasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			scanTasks:push(item: spawnReadOnlyScanWorker(
				scope: scope, mod: mod, vtFam: vtFam, definedFns: definedFns, alwaysPanic: alwaysPanic,
				sIdx: sIdx, eIdx: eIdx
			));
		}
		local Map of [String] is depsByFn: Map();
		times scanTasks:length() { (Int is wi)
			local Map of [String] is part: scanTasks:get(index: wi):await();
			each part:keys() { (String is fnm)
				depsByFn:set(key: fnm, value: part:get(key: fnm, default: []));
			}
		}
		propagateReadOnly(depsByFn: depsByFn, readOnly: readOnly);
	}

	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local VtableFamily is vtFam: (mod: mod);
		local Map of Boolean is definedFns: Map();
		local Map of Boolean is alwaysPanic: Map();
		local Map of Boolean is readOnly: Map();
		analyzeModuleScoped(
			mod: mod, vtFam: vtFam, scope: scope, threads: threads,
			definedFns: definedFns, alwaysPanic: alwaysPanic, readOnly: readOnly
		);

		local Int is nFn: mod:functions:length();
		local Map of Boolean is returnsClaimed: Map();
		if { threads <= 1 || nFn <= 1 } then {
			local [String] is claimed: borrowRange(
				mod: mod, vtFam: vtFam, definedFns: definedFns, readOnly: readOnly, alwaysPanic: alwaysPanic,
				sIdx: 0, eIdx: nFn
			);
			each claimed { (String is fnm) returnsClaimed:set(key: fnm, value: true); }
			dupClaimRange(mod: mod, returnsClaimed: returnsClaimed, sIdx: 0, eIdx: nFn);
			return;
		}
		Process:mapFreeze(m: readOnly);

		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of [String]] is bTasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			bTasks:push(item: spawnBorrowWorker(
				scope: scope, mod: mod, vtFam: vtFam, definedFns: definedFns, readOnly: readOnly, alwaysPanic: alwaysPanic,
				sIdx: sIdx, eIdx: eIdx
			));
		}
		times bTasks:length() { (Int is wi)
			local [String] is claimed: bTasks:get(index: wi):await();
			each claimed { (String is fnm) returnsClaimed:set(key: fnm, value: true); }
		}
		Process:mapFreeze(m: returnsClaimed);

		local [Task of Int] is dTasks: [];
		curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			dTasks:push(item: spawnDupClaimWorker(
				scope: scope, mod: mod, returnsClaimed: returnsClaimed, sIdx: sIdx, eIdx: eIdx
			));
		}
		times dTasks:length() { (Int is wi)
			dTasks:get(index: wi):await();
		}
	}

	replace Function is runOnModule(IrModule is mod){
		local VtableFamily is vtFam: (mod: mod);
		local Map of Boolean is definedFns: Map();
		local Map of Boolean is alwaysPanic: Map();
		local Map of Boolean is readOnly: Map();
		analyzeModule(mod: mod, vtFam: vtFam, definedFns: definedFns, alwaysPanic: alwaysPanic, readOnly: readOnly);

		local Int is nFn: mod:functions:length();
		local Map of Boolean is returnsClaimed: Map();
		local [String] is claimed: borrowRange(
			mod: mod, vtFam: vtFam, definedFns: definedFns, readOnly: readOnly, alwaysPanic: alwaysPanic,
			sIdx: 0, eIdx: nFn
		);
		each claimed { (String is fnm) returnsClaimed:set(key: fnm, value: true); }
		dupClaimRange(mod: mod, returnsClaimed: returnsClaimed, sIdx: 0, eIdx: nFn);
	}

	## Returns true when every Ptr return in [fn] is immediately preceded by
	## claiming the returned value onto the caller's pool (or returning null).
	local Function of Boolean is fnReturnsClaimedPtr(IrFunction is fn){
		if { fn:retType != IrType:Ptr || fn:blocks:length() == 0 } then { return false; }
		local Boolean is sawRet: false;
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is n: blk:insts:length();
			local Int is ii: 0;
			while { ii < n } {
				local IrInst is inst: blk:insts:get(index: ii);
				local Boolean is isRet: false;
				local Boolean is retOk: true;
				match inst when [
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
						if { hasVal && ty == IrType:Ptr } then {
							isRet: true;
							if { val != 'null' } then {
								if { ii == 0 } then {
									retOk: false;
								} else {
									local IrInst is prev: blk:insts:get(index: ii - 1);
									retOk: match(on: prev, when: [
										IrInst:IrCall: local Function of Boolean(
											String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is args
										){
											if { callee == RuntimeSymbols:CLAIM_POOL && args:length() == 1 && args:get(index: 0, default: '') == val } then {
												return true;
											}
											if { callee == RuntimeSymbols:POOL_RELEASE_TRANSFER && args:length() == 2 && args:get(index: 1, default: '') == val } then {
												return true;
											}
											return false;
										},
										else: { return false; }
									]);
								}
							}
						}
					},
					else: { }
				]
				if { isRet } then {
					sawRet: true;
					if { !retOk } then { return false; }
				}
				ii++;
			}
			bi++;
		}
		return sawRet;
	}

	## Collects all Ptr registers directly returned by a Ret instruction in [fn].
	local Function of Map of Boolean is collectReturnedRegs(IrFunction is fn){
		local Map of Boolean is retRegs: Map();
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				match blk:insts:get(index: ii) when [
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
						if { hasVal && ty == IrType:Ptr && val != '' } then {
							retRegs:set(key: val, value: true);
						}
					},
					else: { }
				]
				ii++;
			}
			bi++;
		}
		return retRegs;
	}

	## Elides adjacent `Retain(v); spec_claim_pool(v)` when [v] was already
	## claimed onto the exact same pool frame in the current basic block.
	local Function is elideDuplicatePoolClaims(IrFunction is fn, Map of Boolean is returnsClaimed){
		local Map of Boolean is retRegs: collectReturnedRegs(fn: fn);
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is n: blk:insts:length();
			if { n >= 2 } then {
				local [Boolean] is drop: [];
				times n { (Int is di)
					drop:push(item: false);
				}
				local Map of Boolean is claimedInFrame: Map();
				local Boolean is anyDropped: false;
				local Int is i: 0;
				while { i < n } {
					local IrInst is inst: blk:insts:get(index: i);
					local String is retVal: match(on: inst, when: [
						IrInst:Retain: local Function of String(String is val){ return val; },
						else: { return ''; }
					]);
					if { retVal != '' && !retRegs:has(key: retVal) && i + 1 < n && claimedInFrame:get(key: retVal, default: false) } then {
						local String is claimVal: claimPoolArg(inst: blk:insts:get(index: i + 1));
						if { claimVal == retVal } then {
							drop:set(index: i, item: true);
							drop:set(index: i + 1, item: true);
							anyDropped: true;
							i: i + 2;
						} else {
							i++;
						}
					} else {
						match inst when [
							IrInst:IrCall: local Function(
								String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is _at, [String] is args
							){
								if { RuntimeSymbols:isPoolFrameOrRelease(callee: callee) } then {
									claimedInFrame: Map();
								} else {
									if { callee == RuntimeSymbols:CLAIM_POOL && args:length() == 1 } then {
										local String is ca: args:get(index: 0, default: '');
										if { ca != '' } then { claimedInFrame:set(key: ca, value: true); }
									} else {
										if { hasDst && retType == IrType:Ptr && returnsClaimed:get(key: callee, default: false) } then {
											claimedInFrame:set(key: dst, value: true);
										}
									}
								}
							},
							IrInst:Release: local Function(String is val){
								if { claimedInFrame:has(key: val) } then {
									claimedInFrame:set(key: val, value: false);
								}
							},
							else: { }
						]
						i++;
					}
				}
				if { anyDropped } then {
					local [IrInst] is newInsts: [];
					local [Int] is newLines: [];
					local [Int] is newCols: [];
					i: 0;
					while { i < n } {
						if { !drop:get(index: i) } then {
							newInsts:push(item: blk:insts:get(index: i));
							newLines:push(item: blk:instLines:get(index: i));
							newCols:push(item: blk:instCols:get(index: i));
						}
						i++;
					}
					blk:insts: newInsts;
					blk:instLines: newLines;
					blk:instCols: newCols;
				}
			}
			bi++;
		}
	}

	local Function is markEscapedSlot(String is reg, Map of Boolean is localAllocas, Map of Boolean is escapedAllocas){
		if { localAllocas:has(key: reg) } then {
			escapedAllocas:set(key: reg, value: true);
		}
	}

	## Collects non-escaping local alloca slots in [fn].
	local Function of Map of Boolean is collectLocalAllocas(IrFunction is fn){
		local Map of Boolean is localAllocas: Map();
		local Map of Boolean is escapedAllocas: Map();
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				match blk:insts:get(index: ii) when [
					IrInst:Alloca: local Function(String is slot, IrType is _ty){
						localAllocas:set(key: slot, value: true);
					},
					else: { }
				]
				ii++;
			}
			bi++;
		}

		bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				match blk:insts:get(index: ii) when [
					IrInst:Store: local Function(String is _slot, String is val, IrType is _ty){
						markEscapedSlot(reg: val, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:BinOp: local Function(String is _dst, String is _op, String is lhs, String is rhs, IrType is _ty){
						markEscapedSlot(reg: lhs, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						markEscapedSlot(reg: rhs, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:UnaryOp: local Function(String is _dst, String is _op, String is operand, IrType is _ty){
						markEscapedSlot(reg: operand, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:Cmp: local Function(String is _dst, String is _op, String is lhs, String is rhs, IrType is _ty){
						markEscapedSlot(reg: lhs, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						markEscapedSlot(reg: rhs, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:IrCall: local Function(String is _dst, Boolean is _hd, IrType is _rt, String is _c, [IrType] is _at, [String] is args){
						times args:length() { (Int is ai)
							markEscapedSlot(reg: args:get(index: ai), localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						}
					},
					IrInst:IndirectCall: local Function(String is _dst, Boolean is _hd, IrType is _rt, String is fnPtr, [IrType] is _at, [String] is args){
						markEscapedSlot(reg: fnPtr, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						times args:length() { (Int is ai)
							markEscapedSlot(reg: args:get(index: ai), localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						}
					},
					IrInst:IndirectCallVariadic: local Function(
						String is _dst, Boolean is _hd, IrType is _rt, String is fnPtr,
						[IrType] is _ft, [IrType] is _at, [String] is args
					){
						markEscapedSlot(reg: fnPtr, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						times args:length() { (Int is ai)
							markEscapedSlot(reg: args:get(index: ai), localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						}
					},
					IrInst:IndirectCallAbi: local Function(
						String is _dst, Boolean is _hd, String is _ra, String is retOutPtr,
						String is fnPtr, [String] is _aa, [String] is args
					){
						if { retOutPtr != '' } then { markEscapedSlot(reg: retOutPtr, localAllocas: localAllocas, escapedAllocas: escapedAllocas); }
						markEscapedSlot(reg: fnPtr, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						times args:length() { (Int is ai)
							markEscapedSlot(reg: args:get(index: ai), localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						}
					},
					IrInst:FieldPtr: local Function(String is _dst, String is objPtr, String is _sn, Int is _fi){
						markEscapedSlot(reg: objPtr, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:PtrElem: local Function(String is _dst, String is basePtr, Int is _idx){
						markEscapedSlot(reg: basePtr, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:IrCast: local Function(String is _dst, String is val, IrType is _ft, IrType is _tt){
						markEscapedSlot(reg: val, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:IrCastU: local Function(String is _dst, String is val, IrType is _ft, IrType is _tt){
						markEscapedSlot(reg: val, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:Retain: local Function(String is val){
						markEscapedSlot(reg: val, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:Release: local Function(String is val){
						markEscapedSlot(reg: val, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
					},
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
						if { hasVal } then {
							markEscapedSlot(reg: val, localAllocas: localAllocas, escapedAllocas: escapedAllocas);
						}
					},
					else: { }
				]
				ii++;
			}
			bi++;
		}

		local Map of Boolean is safeAllocas: Map();
		local Array of String is keys: localAllocas:keys();
		times keys:length() { (Int is ki)
			local String is k: keys:get(index: ki, default: '');
			if { !escapedAllocas:has(key: k) } then {
				safeAllocas:set(key: k, value: true);
			}
		}
		return safeAllocas;
	}

	local Function of Boolean is vtableCallIsReadOnly(
		String is fnPtr, Map of String is vtableCalls, VtableFamily is vtFam,
		Map of Boolean is definedFns, Map of Boolean is readOnly, Map of Boolean is alwaysPanic
	){
		if { !vtableCalls:has(key: fnPtr) } then { return false; }
		local Array of String is targets: vtFam:targetsFor(slotKey: vtableCalls:get(key: fnPtr, default: ''));
		if { targets:length() == 0 } then { return false; }
		local Int is ti: 0;
		while { ti < targets:length() } {
			local String is t: targets:get(index: ti, default: '');
			if { !alwaysPanic:has(key: t) && !(definedFns:has(key: t) && readOnly:get(key: t, default: false)) } then {
				return false;
			}
			ti++;
		}
		return true;
	}

	## Returns true when [fn] performs no heap Ptr stores, no AllocObj, no Release,
	## and no non-vtable IndirectCall. Scalar field stores (F64/I64/I1) cannot drop ARC refs.
	local Function of Boolean is isLocallyReadOnly(IrFunction is fn, VtableFamily is vtFam){
		if { fn:blocks:length() == 0 } then { return false; }
		local Map of Boolean is safeAllocas: collectLocalAllocas(fn: fn);
		local Map of String is vtableCalls: vtFam:resolveVtableCalls(fn: fn);
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Boolean is bad: match(on: blk:insts:get(index: ii), when: [
					IrInst:Store: local Function of Boolean(String is slot, String is _val, IrType is ty){
						return ty == IrType:Ptr && !safeAllocas:has(key: slot);
					},
					IrInst:Release: { return true; },
					IrInst:AllocObj: { return true; },
					IrInst:IndirectCall: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is fnPtr, [IrType] is _at, [String] is _args
					){
						if { !vtableCalls:has(key: fnPtr) } then { return true; }
						return vtFam:targetsFor(slotKey: vtableCalls:get(key: fnPtr, default: '')):length() == 0;
					},
					IrInst:IndirectCallVariadic: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is _fnPtr,
						[IrType] is _ft, [IrType] is _at, [String] is _args
					){
						return true;
					},
					IrInst:IndirectCallAbi: local Function of Boolean(
						String is _d, Boolean is _hd, String is _ra, String is _ro,
						String is _fnPtr, [String] is _aa, [String] is _args
					){
						return true;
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

	## Extracts the defined non-panic callee dependencies of [fn] for fixed-point
	## read-only propagation. Returns false immediately if any call cannot be read-only.
	local Function of Boolean is collectReadOnlyDeps(
		IrFunction is fn, VtableFamily is vtFam, Map of Boolean is definedFns, Map of Boolean is alwaysPanic, [String] is outDeps
	){
		local Map of String is vtableCalls: vtFam:resolveVtableCalls(fn: fn);
		local Map of Boolean is seenDep: Map();
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Boolean is ok: match(on: blk:insts:get(index: ii), when: [
					IrInst:IrCall: local Function of Boolean(
						String is _dst, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
					){
						if { RuntimeSymbols:isPoolFrameOrRelease(callee: callee) } then { return true; }
						if { RuntimeSymbols:isPoolClaim(callee: callee) } then { return true; }
						if { RuntimeSymbols:isPureReadIntrinsic(callee: callee) } then { return true; }
						if { RuntimeSymbols:isPanic(callee: callee) } then { return true; }
						if { alwaysPanic:has(key: callee) } then { return true; }
						if { definedFns:has(key: callee) } then {
							if { callee != fn:name && !seenDep:has(key: callee) } then {
								seenDep:set(key: callee, value: true);
								outDeps:push(item: callee);
							}
							return true;
						}
						return false;
					},
					IrInst:IndirectCall: local Function of Boolean(
						String is _dst, Boolean is _hd, IrType is _rt, String is fnPtr, [IrType] is _at, [String] is _args
					){
						if { !vtableCalls:has(key: fnPtr) } then { return false; }
						local Array of String is targets: vtFam:targetsFor(slotKey: vtableCalls:get(key: fnPtr, default: ''));
						if { targets:length() == 0 } then { return false; }
						local Int is ti: 0;
						while { ti < targets:length() } {
							local String is t: targets:get(index: ti, default: '');
							if { !alwaysPanic:has(key: t) } then {
								if { !definedFns:has(key: t) } then { return false; }
								if { t != fn:name && !seenDep:has(key: t) } then {
									seenDep:set(key: t, value: true);
									outDeps:push(item: t);
								}
							}
							ti++;
						}
						return true;
					},
					IrInst:IndirectCallVariadic: local Function of Boolean(
						String is _dst, Boolean is _hd, IrType is _rt, String is _fnPtr,
						[IrType] is _ft, [IrType] is _at, [String] is _args
					){
						return false;
					},
					IrInst:IndirectCallAbi: local Function of Boolean(
						String is _dst, Boolean is _hd, String is _ra, String is _ro,
						String is _fnPtr, [String] is _aa, [String] is _args
					){
						return false;
					},
					else: { return true; }
				]);
				if { !ok } then { return false; }
				ii++;
			}
			bi++;
		}
		return true;
	}

	local Function of String is claimPoolArg(IrInst is inst){
		return match(on: inst, when: [
			IrInst:IrCall: local Function of String(
				String is _dst, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is args
			){
				if { callee == RuntimeSymbols:CLAIM_POOL && args:length() == 1 } then {
					return args:get(index: 0, default: '');
				}
				return '';
			},
			else: { return ''; }
		]);
	}

	## Drops adjacent `Retain(v); spec_claim_pool(v)` pairs in Ptr-read-only [fn]
	## for any non-returned register [v] (nothing in [fn] can allocate or drop Ptr refs).
	local Function is elideBorrowedRetains(IrFunction is fn){
		local Map of Boolean is retRegs: collectReturnedRegs(fn: fn);
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is n: blk:insts:length();
			if { n >= 2 } then {
				local [Boolean] is drop: [];
				times n { (Int is di)
					drop:push(item: false);
				}
				local Boolean is anyDropped: false;
				local Int is i: 0;
				while { i + 1 < n } {
					local String is retVal: match(on: blk:insts:get(index: i), when: [
						IrInst:Retain: local Function of String(String is val){ return val; },
						else: { return ''; }
					]);
					if { retVal != '' && !retRegs:has(key: retVal) } then {
						local String is claimVal: claimPoolArg(inst: blk:insts:get(index: i + 1));
						if { claimVal == retVal } then {
							drop:set(index: i, item: true);
							drop:set(index: i + 1, item: true);
							anyDropped: true;
							i: i + 2;
						} else {
							i++;
						}
					} else {
						i++;
					}
				}
				if { anyDropped } then {
					local [IrInst] is newInsts: [];
					local [Int] is newLines: [];
					local [Int] is newCols: [];
					i: 0;
					while { i < n } {
						if { !drop:get(index: i) } then {
							newInsts:push(item: blk:insts:get(index: i));
							newLines:push(item: blk:instLines:get(index: i));
							newCols:push(item: blk:instCols:get(index: i));
						}
						i++;
					}
					blk:insts: newInsts;
					blk:instLines: newLines;
					blk:instCols: newCols;
				}
			}
			bi++;
		}
	}

	## Elides adjacent `Retain(v); spec_claim_pool(v)` pairs inside any balanced
	## (spec_pool_frame -> spec_pool_release_to) region of [fn] whose reachable
	## instructions are entirely Ptr-read-only (e.g. read-only hot loops inside
	## functions that allocate during setup).
	local Function is elideBorrowedRetainsInPoolRegions(
		IrFunction is fn, VtableFamily is vtFam, Map of Boolean is definedFns,
		Map of Boolean is readOnly, Map of Boolean is alwaysPanic
	){
		if { fn:blocks:length() == 0 } then { return; }
		local Map of Boolean is safeAllocas: collectLocalAllocas(fn: fn);
		local Map of String is vtableCalls: vtFam:resolveVtableCalls(fn: fn);
		local Map of Boolean is retRegs: collectReturnedRegs(fn: fn);
		local Map of Int is labelToIdx: Map();
		times fn:blocks:length() { (Int is bi)
			labelToIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
		}

		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local String is mark: match(on: blk:insts:get(index: ii), when: [
					IrInst:IrCall: local Function of String(
						String is dst, Boolean is hasDst, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
					){
						if { hasDst && callee == RuntimeSymbols:POOL_FRAME } then { return dst; }
						return '';
					},
					else: { return ''; }
				]);
				if { mark != '' } then {
					local [Int] is regBlks: [];
					local [Int] is regFrom: [];
					local [Int] is regTo: [];
					if {
						poolRegionIsPtrReadOnly(
							fn: fn, startBlk: bi, startInst: ii + 1, mark: mark,
							labelToIdx: labelToIdx, safeAllocas: safeAllocas, vtableCalls: vtableCalls,
							vtFam: vtFam, definedFns: definedFns, readOnly: readOnly, alwaysPanic: alwaysPanic,
							outBlks: regBlks, outFrom: regFrom, outTo: regTo
						)
					} then {
						times regBlks:length() { (Int is ri)
							elideBorrowedRetainsInSlice(
								blk: fn:blocks:get(index: regBlks:get(index: ri)),
								fromIdx: regFrom:get(index: ri),
								toIdx: regTo:get(index: ri),
								retRegs: retRegs
							);
						}
					}
				}
				ii++;
			}
			bi++;
		}
	}

	local Function of Boolean is poolRegionIsPtrReadOnly(
		IrFunction is fn, Int is startBlk, Int is startInst, String is mark,
		Map of Int is labelToIdx, Map of Boolean is safeAllocas, Map of String is vtableCalls,
		VtableFamily is vtFam, Map of Boolean is definedFns, Map of Boolean is readOnly, Map of Boolean is alwaysPanic,
		[Int] is outBlks, [Int] is outFrom, [Int] is outTo
	){
		local [Int] is workBlk: [startBlk];
		local [Int] is workIdx: [startInst];
		local Map of Boolean is visited: Map();
		visited:set(key: fn:blocks:get(index: startBlk):label, value: true);
		local Int is wi: 0;
		local Boolean is sawRelease: false;

		while { wi < workBlk:length() } {
			local Int is bi: workBlk:get(index: wi);
			local Int is fromIdx: workIdx:get(index: wi);
			local Int is ii: fromIdx;
			wi++;

			local IrBlock is blk: fn:blocks:get(index: bi);
			local Boolean is closed: false;
			local Boolean is panicked: false;
			while { ii < blk:insts:length() && !closed && !panicked } {
				local IrInst is inst: blk:insts:get(index: ii);
				local Int is status: match(on: inst, when: [
					IrInst:Ret: { return 3; },
					IrInst:AllocObj: { return 3; },
					IrInst:Release: { return 3; },
					IrInst:Store: local Function of Int(String is slot, String is _v, IrType is ty){
						if { ty == IrType:Ptr && !safeAllocas:has(key: slot) } then { return 3; }
						return 0;
					},
					IrInst:IrCall: local Function of Int(
						String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is args
					){
						if { callee == RuntimeSymbols:POOL_RELEASE && args:length() == 1 && args:get(index: 0, default: '') == mark } then {
							return 1;
						}
						if { RuntimeSymbols:isPanic(callee: callee) || alwaysPanic:has(key: callee) } then {
							return 2;
						}
						if { RuntimeSymbols:isPoolFrameOrRelease(callee: callee) } then { return 0; }
						if { RuntimeSymbols:isPoolClaim(callee: callee) } then { return 0; }
						if { RuntimeSymbols:isPureReadIntrinsic(callee: callee) } then { return 0; }
						if { definedFns:has(key: callee) && readOnly:get(key: callee, default: false) } then { return 0; }
						return 3;
					},
					IrInst:IndirectCall: local Function of Int(
						String is _d, Boolean is _hd, IrType is _rt, String is fnPtr, [IrType] is _at, [String] is _args
					){
						if {
							vtableCallIsReadOnly(
								fnPtr: fnPtr, vtableCalls: vtableCalls, vtFam: vtFam,
								definedFns: definedFns, readOnly: readOnly, alwaysPanic: alwaysPanic
							)
						} then { return 0; }
						return 3;
					},
					IrInst:IndirectCallVariadic: local Function of Int(
						String is _d, Boolean is _hd, IrType is _rt, String is _fnPtr,
						[IrType] is _ft, [IrType] is _at, [String] is _args
					){
						return 3;
					},
					IrInst:IndirectCallAbi: local Function of Int(
						String is _d, Boolean is _hd, String is _ra, String is _ro,
						String is _fnPtr, [String] is _aa, [String] is _args
					){
						return 3;
					},
					else: { return 0; }
				]);
				if { status == 1 } then {
					closed: true;
					sawRelease: true;
				} else {
					if { status == 2 } then {
						panicked: true;
					} else {
						if { status == 3 } then {
							return false;
						}
					}
				}
				ii++;
			}

			outBlks:push(item: bi);
			outFrom:push(item: fromIdx);
			outTo:push(item: ii);

			if { !closed && !panicked && blk:insts:length() > 0 } then {
				local IrInst is term: blk:insts:get(index: blk:insts:length() - 1);
				match term when [
					IrInst:Br: local Function(String is target){
						if { labelToIdx:has(key: target) && !visited:has(key: target) } then {
							visited:set(key: target, value: true);
							workBlk:push(item: labelToIdx:get(key: target, default: 0));
							workIdx:push(item: 0);
						}
					},
					IrInst:CondBr: local Function(String is _c, String is thenLabel, String is elseLabel){
						if { labelToIdx:has(key: thenLabel) && !visited:has(key: thenLabel) } then {
							visited:set(key: thenLabel, value: true);
							workBlk:push(item: labelToIdx:get(key: thenLabel, default: 0));
							workIdx:push(item: 0);
						}
						if { labelToIdx:has(key: elseLabel) && !visited:has(key: elseLabel) } then {
							visited:set(key: elseLabel, value: true);
							workBlk:push(item: labelToIdx:get(key: elseLabel, default: 0));
							workIdx:push(item: 0);
						}
					},
					else: { }
				]
			}
		}
		return sawRelease;
	}

	local Function is elideBorrowedRetainsInSlice(IrBlock is blk, Int is fromIdx, Int is toIdx, Map of Boolean is retRegs){
		local Int is n: blk:insts:length();
		if { n < 2 || fromIdx >= toIdx } then { return; }
		local Int is limit: if({ toIdx < n }, { toIdx }, { n });
		local [Boolean] is drop: [];
		times n { (Int is di)
			drop:push(item: false);
		}
		local Boolean is anyDropped: false;
		local Int is i: fromIdx;
		while { i + 1 < limit } {
			local String is retVal: match(on: blk:insts:get(index: i), when: [
				IrInst:Retain: local Function of String(String is val){ return val; },
				else: { return ''; }
			]);
			if { retVal != '' && !retRegs:has(key: retVal) } then {
				local String is claimVal: claimPoolArg(inst: blk:insts:get(index: i + 1));
				if { claimVal == retVal } then {
					drop:set(index: i, item: true);
					drop:set(index: i + 1, item: true);
					anyDropped: true;
					i: i + 2;
				} else {
					i++;
				}
			} else {
				i++;
			}
		}
		if { anyDropped } then {
			local [IrInst] is newInsts: [];
			local [Int] is newLines: [];
			local [Int] is newCols: [];
			i: 0;
			while { i < n } {
				if { !drop:get(index: i) } then {
					newInsts:push(item: blk:insts:get(index: i));
					newLines:push(item: blk:instLines:get(index: i));
					newCols:push(item: blk:instCols:get(index: i));
				}
				i++;
			}
			blk:insts: newInsts;
			blk:instLines: newLines;
			blk:instCols: newCols;
		}
	}
}
