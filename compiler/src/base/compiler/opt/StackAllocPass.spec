#! Package base:compiler:opt
#! Escape-analyzed stack allocation pass over IrModule.
##
## Promotes non-escaping, trivial-destructor, small AllocObj allocations to
## entry-block AllocaStruct + in-place InitStackObj, eliding matching
## spec_claim_pool, Retain, and Release instructions so downstream
## PoolElisionPass and LLVM SROA can eliminate pool frames and promote fields
## directly into CPU registers.

Class of SpecOptimizer is StackAllocPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType, IrStruct, RuntimeSymbols]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	Int is passOrder: 31;
	String is passName: 'stack-alloc';
	Int is maxFields: 32;

	## Creates a stack-allocation optimizer pass with optional [passOrder] and [passName].
	replace Function is init(Int is passOrder: 31, String is passName: 'stack-alloc'){
		:passOrder: passOrder;
		:passName: passName;
	}

	## Returns the deterministic pass name.
	replace Function of String is name(){
		return passName;
	}

	## Returns the pipeline ordering key (31, after IrInlinePass and before cleanup passes).
	replace Function of Int is order(){
		return passOrder;
	}

	## Module-level pass; per-function hook is a no-op.
	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	## Runs stack-allocation promotion across [mod] using [threads] workers inside [scope].
	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			runOnModule(mod: mod);
			return;
		}
		local Map of Boolean is eligibleStructs: buildEligibleStructs(mod: mod);
		local Map of Boolean is arcFreeFns: buildArcFreeFnsScoped(mod: mod, scope: scope, threads: threads);
		Process:mapFreeze(m: eligibleStructs);
		Process:mapFreeze(m: arcFreeFns);

		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of Int] is tasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			tasks:push(item: spawnOptimizeWorker(
				scope: scope, mod: mod, eligibleStructs: eligibleStructs, arcFreeFns: arcFreeFns, sIdx: sIdx, eIdx: eIdx
			));
		}
		times tasks:length() { (Int is wi)
			tasks:get(index: wi):await();
		}
	}

	## Analyzes [mod] for eligible trivial structs and ARC-free callees, then promotes
	## non-escaping AllocObj instructions in each defined function.
	replace Function is runOnModule(IrModule is mod){
		local Map of Boolean is eligibleStructs: buildEligibleStructs(mod: mod);
		local Map of Boolean is arcFreeFns: buildArcFreeFns(mod: mod);
		optimizeRange(mod: mod, eligibleStructs: eligibleStructs, arcFreeFns: arcFreeFns, sIdx: 0, eIdx: mod:functions:length());
	}

	local Function is optimizeRange(
		IrModule is mod, Map of Boolean is eligibleStructs, Map of Boolean is arcFreeFns, Int is sIdx, Int is eIdx
	){
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:blocks:length() > 0 } then {
				optimizeFunction(fn: fn, eligibleStructs: eligibleStructs, arcFreeFns: arcFreeFns);
			}
		}
	}

	local Function of Task of Int is spawnOptimizeWorker(
		ThreadScope is scope, IrModule is mod, Map of Boolean is eligibleStructs, Map of Boolean is arcFreeFns,
		Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is esQ: ();
		local >>Map of Boolean<< is afQ: ();
		local >>StackAllocPass<< is passQ: ();
		modQ:push(item: mod);
		esQ:push(item: eligibleStructs);
		afQ:push(item: arcFreeFns);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Int(){
			local StackAllocPass is p: passQ:pop(default: StackAllocPass());
			p:optimizeRange(
				mod: modQ:pop(default: IrModule()),
				eligibleStructs: esQ:pop(default: Map()),
				arcFreeFns: afQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
			return 0;
		});
	}

	local Function of Map of Boolean is buildEligibleStructs(IrModule is mod){
		local Map of Boolean is out: Map();
		each mod:structs { (IrStruct is st)
			local Int is nFields: st:fieldTypes:length();
			if { st:name != '' && !st:isInterface && st:destroyFn == 'null'
				&& nFields >= 2 && nFields <= maxFields && st:fieldIsArc:length() == nFields } then {
				local Boolean is ok: true;
				times nFields { (Int is fi)
					if { fi >= 2 && st:fieldIsArc:get(index: fi) } then {
						ok: false;
					}
				}
				if { ok } then {
					out:set(key: st:name, value: true);
				}
			}
		}
		return out;
	}

	local Function of Boolean is isLocallyArcFree(IrFunction is fn){
		if { fn:retType == IrType:Ptr } then { return false; }
		local Map of Boolean is localAllocs: collectNonEscapingAllocas(fn: fn);
		local Boolean is ok: true;
		each fn:blocks { (IrBlock is blk)
			if { ok } then {
				each blk:insts { (IrInst is inst)
					if { ok } then {
						local Boolean is bad: match(on: inst, when: [
							IrInst:Retain: { true },
							IrInst:Release: { true },
							IrInst:AllocObj: { true },
							IrInst:IndirectCall: { true },
							IrInst:IndirectCallVariadic: { true },
							IrInst:IndirectCallAbi: { true },
							IrInst:IrCallVariadic: { true },
							IrInst:IrCast: local Function of Boolean(String is _d, String is _v, IrType is ft, IrType is tt){
								return ft == IrType:Ptr && tt != IrType:Ptr;
							},
							IrInst:IrCastU: local Function of Boolean(String is _d, String is _v, IrType is ft, IrType is tt){
								return ft == IrType:Ptr && tt != IrType:Ptr;
							},
							IrInst:Store: local Function of Boolean(String is slot, String is _v, IrType is _t){
								return !localAllocs:has(key: slot);
							},
							else: { false }
						]);
						if { bad } then { ok: false; }
					}
				}
			}
		}
		return ok;
	}

	local Function of Boolean is collectArcFreeDeps(IrFunction is fn, Map of Boolean is definedFns, [String] is outDeps){
		local Map of Boolean is seenDep: Map();
		local Boolean is ok: true;
		each fn:blocks { (IrBlock is blk)
			if { ok } then {
				each blk:insts { (IrInst is inst)
					if { ok } then {
						local Boolean is bad: match(on: inst, when: [
							IrInst:IrCall: local Function of Boolean(
								String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
							){
								if { callee == RuntimeSymbols:MEM_CHECK_PTR } then { return false; }
								if { callee == '__spec_mem_obj_to_addr' } then { return true; }
								if { RuntimeSymbols:isPureReadIntrinsic(callee: callee) } then { return false; }
								if { definedFns:has(key: callee) } then {
									if { callee != fn:name && !seenDep:has(key: callee) } then {
										seenDep:set(key: callee, value: true);
										outDeps:push(item: callee);
									}
									return false;
								}
								return true;
							},
							else: { false }
						]);
						if { bad } then { ok: false; }
					}
				}
			}
		}
		return ok;
	}

	local Function of Map of [String] is scanArcFreeRange(IrModule is mod, Map of Boolean is definedFns, Int is sIdx, Int is eIdx){
		local Map of [String] is out: Map();
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && isLocallyArcFree(fn: fn) } then {
				local [String] is deps: [];
				if { collectArcFreeDeps(fn: fn, definedFns: definedFns, outDeps: deps) } then {
					out:set(key: fn:name, value: deps);
				}
			}
		}
		return out;
	}

	local Function of Task of Map of [String] is spawnArcFreeScanWorker(
		ThreadScope is scope, IrModule is mod, Map of Boolean is definedFns, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is defQ: ();
		local >>StackAllocPass<< is passQ: ();
		modQ:push(item: mod);
		defQ:push(item: definedFns);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Map of [String](){
			local StackAllocPass is p: passQ:pop(default: StackAllocPass());
			return p:scanArcFreeRange(
				mod: modQ:pop(default: IrModule()),
				definedFns: defQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
		});
	}

	local Function of Map of Boolean is propagateArcFree(Map of [String] is depsByFn){
		local Map of Boolean is arcFree: Map();
		local Array of String is candNames: depsByFn:keys();
		times candNames:length() { (Int is ci)
			arcFree:set(key: candNames:get(index: ci, default: ''), value: true);
		}
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			times candNames:length() { (Int is ci)
				local String is fnm: candNames:get(index: ci, default: '');
				if { arcFree:get(key: fnm, default: false) } then {
					local [String] is deps: depsByFn:get(key: fnm, default: []);
					local Int is di: 0;
					local Boolean is ok: true;
					while { di < deps:length() && ok } {
						if { !arcFree:get(key: deps:get(index: di), default: false) } then {
							ok: false;
						}
						di++;
					}
					if { !ok } then {
						arcFree:set(key: fnm, value: false);
						changed: true;
					}
				}
			}
		}
		return arcFree;
	}

	local Function of Map of Boolean is buildArcFreeFns(IrModule is mod){
		local Map of Boolean is definedFns: Map();
		each mod:functions { (IrFunction is fn)
			if { !fn:isExternal } then {
				definedFns:set(key: fn:name, value: true);
			}
		}
		local Map of [String] is depsByFn: scanArcFreeRange(mod: mod, definedFns: definedFns, sIdx: 0, eIdx: mod:functions:length());
		return propagateArcFree(depsByFn: depsByFn);
	}

	local Function of Map of Boolean is buildArcFreeFnsScoped(IrModule is mod, ThreadScope is scope, Int is threads){
		local Map of Boolean is definedFns: Map();
		each mod:functions { (IrFunction is fn)
			if { !fn:isExternal } then {
				definedFns:set(key: fn:name, value: true);
			}
		}
		Process:mapFreeze(m: definedFns);
		local Int is nFn: mod:functions:length();
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of Map of [String]] is tasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			tasks:push(item: spawnArcFreeScanWorker(scope: scope, mod: mod, definedFns: definedFns, sIdx: sIdx, eIdx: eIdx));
		}
		local Map of [String] is depsByFn: Map();
		times tasks:length() { (Int is wi)
			local Map of [String] is part: tasks:get(index: wi):await();
			each part:keys() { (String is fnm)
				depsByFn:set(key: fnm, value: part:get(key: fnm, default: []));
			}
		}
		return propagateArcFree(depsByFn: depsByFn);
	}

	local Function is markEscapedSlot(String is reg, Map of Boolean is slots, Map of Boolean is escaped){
		if { slots:has(key: reg) } then {
			escaped:set(key: reg, value: true);
		}
	}

	local Function is markEscapedSlots([String] is regs, Map of Boolean is slots, Map of Boolean is escaped){
		each regs { (String is r)
			markEscapedSlot(reg: r, slots: slots, escaped: escaped);
		}
	}

	## Returns Alloca slots whose addresses are used exclusively as the slot operand
	## of Load and Store instructions (never passed, cast, returned, or stored as values).
	local Function of Map of Boolean is collectNonEscapingAllocas(IrFunction is fn){
		local Map of Boolean is slots: Map();
		each fn:blocks { (IrBlock is blk)
			each blk:insts { (IrInst is inst)
				match inst when [
					IrInst:Alloca: local Function(String is slot, IrType is _ty){
						slots:set(key: slot, value: true);
					}
				] default {}
			}
		}
		local Map of Boolean is escaped: Map();
		each fn:blocks { (IrBlock is blk)
			each blk:insts { (IrInst is inst)
				match inst when [
					IrInst:Store: local Function(String is _s, String is v, IrType is _t){
						markEscapedSlot(reg: v, slots: slots, escaped: escaped);
					},
					IrInst:FieldPtr: local Function(String is _d, String is op, String is _sn, Int is _fi){
						markEscapedSlot(reg: op, slots: slots, escaped: escaped);
					},
					IrInst:PtrElem: local Function(String is _d, String is bp, Int is _idx){
						markEscapedSlot(reg: bp, slots: slots, escaped: escaped);
					},
					IrInst:IrCast: local Function(String is _d, String is v, IrType is _ft, IrType is _tt){
						markEscapedSlot(reg: v, slots: slots, escaped: escaped);
					},
					IrInst:IrCastU: local Function(String is _d, String is v, IrType is _ft, IrType is _tt){
						markEscapedSlot(reg: v, slots: slots, escaped: escaped);
					},
					IrInst:BinOp: local Function(String is _d, String is _op, String is l, String is r, IrType is _t){
						markEscapedSlot(reg: l, slots: slots, escaped: escaped);
						markEscapedSlot(reg: r, slots: slots, escaped: escaped);
					},
					IrInst:UnaryOp: local Function(String is _d, String is _op, String is op, IrType is _t){
						markEscapedSlot(reg: op, slots: slots, escaped: escaped);
					},
					IrInst:Cmp: local Function(String is _d, String is _op, String is l, String is r, IrType is _t){
						markEscapedSlot(reg: l, slots: slots, escaped: escaped);
						markEscapedSlot(reg: r, slots: slots, escaped: escaped);
					},
					IrInst:Retain: local Function(String is v){
						markEscapedSlot(reg: v, slots: slots, escaped: escaped);
					},
					IrInst:Release: local Function(String is v){
						markEscapedSlot(reg: v, slots: slots, escaped: escaped);
					},
					IrInst:Ret: local Function(Boolean is hv, String is v, IrType is _t){
						if { hv } then { markEscapedSlot(reg: v, slots: slots, escaped: escaped); }
					},
					IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is _c, [IrType] is _at, [String] is args){
						markEscapedSlots(regs: args, slots: slots, escaped: escaped);
					},
					IrInst:IrCallVariadic: local Function(
						String is _d, Boolean is _hd, IrType is _rt, String is _c, [IrType] is _ft, [IrType] is _at, [String] is args
					){
						markEscapedSlots(regs: args, slots: slots, escaped: escaped);
					},
					IrInst:IndirectCall: local Function(
						String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _at, [String] is args
					){
						markEscapedSlot(reg: fp, slots: slots, escaped: escaped);
						markEscapedSlots(regs: args, slots: slots, escaped: escaped);
					},
					IrInst:IndirectCallVariadic: local Function(
						String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _ft, [IrType] is _at, [String] is args
					){
						markEscapedSlot(reg: fp, slots: slots, escaped: escaped);
						markEscapedSlots(regs: args, slots: slots, escaped: escaped);
					},
					IrInst:IndirectCallAbi: local Function(
						String is _d, Boolean is _hd, String is _ra, String is rop, String is fp, [String] is _aa, [String] is args
					){
						markEscapedSlot(reg: rop, slots: slots, escaped: escaped);
						markEscapedSlot(reg: fp, slots: slots, escaped: escaped);
						markEscapedSlots(regs: args, slots: slots, escaped: escaped);
					}
				] default {}
			}
		}
		local Map of Boolean is out: Map();
		each slots:keys() { (String is k)
			if { !escaped:has(key: k) } then {
				out:set(key: k, value: true);
			}
		}
		return out;
	}

	local Function of Boolean is entryBlockHasPredecessor(IrFunction is fn){
		local String is entryLbl: fn:blocks:get(index: 0):label;
		local Boolean is hasPred: false;
		each fn:blocks { (IrBlock is blk)
			each blk:insts { (IrInst is inst)
				local Boolean is hit: match(on: inst, when: [
					IrInst:Br: local Function of Boolean(String is target){ return target == entryLbl; },
					IrInst:CondBr: local Function of Boolean(String is _c, String is tl, String is el){
						return tl == entryLbl || el == entryLbl;
					},
					else: { false }
				]);
				if { hit } then { hasPred: true; }
			}
		}
		return hasPred;
	}

	local Function of Boolean is slotNotLoopCarried(IrFunction is fn, String is slot, Map of Boolean is aliases){
		local Boolean is ok: true;
		times fn:blocks:length() { (Int is bi)
			if { ok } then {
				local IrBlock is blk: fn:blocks:get(index: bi);
				local Boolean is storedInBlk: false;
				times blk:insts:length() { (Int is ii)
					if { ok } then {
						match blk:insts:get(index: ii) when [
							IrInst:Store: local Function(String is s, String is v, IrType is _t){
								if { s == slot } then {
									if { aliases:has(key: v) } then {
										storedInBlk: true;
									} else if { v != 'null' } then {
										ok: false;
									}
								}
							},
							IrInst:Load: local Function(String is _d, String is s, IrType is _t){
								if { s == slot && !storedInBlk } then {
									ok: false;
								}
							}
						] default {}
					}
				}
			}
		}
		return ok;
	}

	local Function of Boolean is regListHits(Map of Boolean is m, [String] is regs){
		local Boolean is hit: false;
		each regs { (String is r)
			if { m:has(key: r) } then { hit: true; }
		}
		return hit;
	}

	local Function of Int is stepAnalyzeInst(
		IrFunction is fn,
		IrInst is inst,
		Boolean is singleExec,
		Map of Boolean is localAllocas,
		Map of Boolean is outAliases,
		Map of Boolean is derivedPtrs,
		Map of Boolean is hostAllocas
	){
		# Returns: 0 = unchanged, 1 = changed, -1 = escaped
		local Int is res: 0;
		match inst when [
			IrInst:IrCast: local Function(String is d, String is v, IrType is _ft, IrType is tt){
				if { derivedPtrs:has(key: v) } then {
					res: -1;
				} else if { outAliases:has(key: v) } then {
					if { tt != IrType:Ptr } then {
						res: -1;
					} else if { !outAliases:has(key: d) } then {
						outAliases:set(key: d, value: true);
						res: 1;
					}
				}
			},
			IrInst:IrCastU: local Function(String is d, String is v, IrType is _ft, IrType is tt){
				if { derivedPtrs:has(key: v) } then {
					res: -1;
				} else if { outAliases:has(key: v) } then {
					if { tt != IrType:Ptr } then {
						res: -1;
					} else if { !outAliases:has(key: d) } then {
						outAliases:set(key: d, value: true);
						res: 1;
					}
				}
			},
			IrInst:FieldPtr: local Function(String is d, String is objPtr, String is _sn, Int is _fi){
				if { derivedPtrs:has(key: objPtr) } then {
					res: -1;
				} else if { outAliases:has(key: objPtr) && !derivedPtrs:has(key: d) } then {
					derivedPtrs:set(key: d, value: true);
					res: 1;
				}
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is _ty){
				if { derivedPtrs:has(key: val) } then {
					res: -1;
				} else if { outAliases:has(key: val) } then {
					if { !localAllocas:has(key: slot) } then {
						res: -1;
					} else if { !singleExec && !slotNotLoopCarried(fn: fn, slot: slot, aliases: outAliases) } then {
						res: -1;
					} else if { !hostAllocas:has(key: slot) } then {
						hostAllocas:set(key: slot, value: true);
						res: 1;
					}
				} else if { hostAllocas:has(key: slot) && val != 'null' } then {
					res: -1;
				}
			},
			IrInst:Load: local Function(String is d, String is slot, IrType is ty){
				if { hostAllocas:has(key: slot) } then {
					if { ty != IrType:Ptr } then {
						res: -1;
					} else if { !outAliases:has(key: d) } then {
						outAliases:set(key: d, value: true);
						res: 1;
					}
				}
			}
		] default {}
		return res;
	}

	local Function of Boolean is analyzeCandidate(
		IrFunction is fn,
		String is dst,
		Boolean is singleExec,
		Map of Boolean is localAllocas,
		Map of Boolean is arcFreeFns,
		Map of Boolean is outAliases
	){
		outAliases:set(key: dst, value: true);
		local Map of Boolean is derivedPtrs: Map();
		local Map of Boolean is hostAllocas: Map();
		local Boolean is escaped: false;
		local Boolean is changed: true;

		while { changed && !escaped } {
			changed: false;
			each fn:blocks { (IrBlock is blk)
				each blk:insts { (IrInst is inst)
					if { !escaped } then {
						local Int is st: stepAnalyzeInst(
							fn: fn, inst: inst, singleExec: singleExec,
							localAllocas: localAllocas, outAliases: outAliases, derivedPtrs: derivedPtrs, hostAllocas: hostAllocas
						);
						if { st < 0 } then {
							escaped: true;
						} else if { st > 0 } then {
							changed: true;
						}
					}
				}
			}
		}
		if { escaped } then { return false; }
		return verifyNoEscapeUses(fn: fn, aliases: outAliases, derivedPtrs: derivedPtrs, hostAllocas: hostAllocas, arcFreeFns: arcFreeFns);
	}

	local Function of Boolean is verifyNoEscapeUses(
		IrFunction is fn,
		Map of Boolean is aliases,
		Map of Boolean is derivedPtrs,
		Map of Boolean is hostAllocas,
		Map of Boolean is arcFreeFns
	){
		local Boolean is ok: true;
		each fn:blocks { (IrBlock is blk)
			if { ok } then {
				each blk:insts { (IrInst is inst)
					if { ok } then {
						local Boolean is bad: match(on: inst, when: [
							IrInst:Ret: local Function of Boolean(Boolean is hv, String is val, IrType is _ty){
								return hv && (aliases:has(key: val) || derivedPtrs:has(key: val) || hostAllocas:has(key: val));
							},
							IrInst:PtrElem: local Function of Boolean(String is _d, String is bp, Int is _idx){
								return aliases:has(key: bp) || derivedPtrs:has(key: bp) || hostAllocas:has(key: bp);
							},
							IrInst:BinOp: local Function of Boolean(String is _d, String is _op, String is l, String is r, IrType is _t){
								return aliases:has(key: l) || aliases:has(key: r) || derivedPtrs:has(key: l) || derivedPtrs:has(key: r);
							},
							IrInst:UnaryOp: local Function of Boolean(String is _d, String is _op, String is op, IrType is _t){
								return aliases:has(key: op) || derivedPtrs:has(key: op);
							},
							IrInst:Cmp: local Function of Boolean(String is _d, String is _op, String is l, String is r, IrType is _t){
								return derivedPtrs:has(key: l) || derivedPtrs:has(key: r) || hostAllocas:has(key: l) || hostAllocas:has(key: r);
							},
							IrInst:IndirectCall: local Function of Boolean(
								String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _at, [String] is args
							){
								return aliases:has(key: fp) || derivedPtrs:has(key: fp)
									|| regListHits(m: aliases, regs: args) || regListHits(m: derivedPtrs, regs: args)
									|| regListHits(m: hostAllocas, regs: args);
							},
							IrInst:IndirectCallVariadic: local Function of Boolean(
								String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _ft, [IrType] is _at, [String] is args
							){
								return aliases:has(key: fp) || derivedPtrs:has(key: fp)
									|| regListHits(m: aliases, regs: args) || regListHits(m: derivedPtrs, regs: args)
									|| regListHits(m: hostAllocas, regs: args);
							},
							IrInst:IndirectCallAbi: local Function of Boolean(
								String is _d, Boolean is _hd, String is _ra, String is rop, String is fp, [String] is _aa, [String] is args
							){
								return aliases:has(key: rop) || aliases:has(key: fp) || derivedPtrs:has(key: rop)
									|| regListHits(m: aliases, regs: args) || regListHits(m: derivedPtrs, regs: args)
									|| regListHits(m: hostAllocas, regs: args);
							},
							IrInst:IrCallVariadic: local Function of Boolean(
								String is _d, Boolean is _hd, IrType is _rt, String is _c, [IrType] is _ft, [IrType] is _at, [String] is args
							){
								return regListHits(m: aliases, regs: args) || regListHits(m: derivedPtrs, regs: args)
									|| regListHits(m: hostAllocas, regs: args);
							},
							IrInst:IrCall: local Function of Boolean(
								String is _d, Boolean is hd, IrType is _rt, String is callee, [IrType] is _at, [String] is args
							){
								if { regListHits(m: derivedPtrs, regs: args) || regListHits(m: hostAllocas, regs: args) } then {
									return true;
								}
								if { !regListHits(m: aliases, regs: args) } then { return false; }
								if { callee == RuntimeSymbols:CLAIM_POOL && !hd } then { return false; }
								if { callee == RuntimeSymbols:MEM_CHECK_PTR } then { return false; }
								return !arcFreeFns:get(key: callee, default: false);
							},
							else: { false }
						]);
						if { bad } then { ok: false; }
					}
				}
			}
		}
		return ok;
	}

	local Function is optimizeFunction(IrFunction is fn, Map of Boolean is eligibleStructs, Map of Boolean is arcFreeFns){
		local Map of Boolean is localAllocas: collectNonEscapingAllocas(fn: fn);
		local Boolean is entryHasPred: entryBlockHasPredecessor(fn: fn);
		local [IrInst] is entryAllocs: [];
		local Map of Boolean is promotedDsts: Map();
		local Map of Boolean is promotedAliases: Map();

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:AllocObj: local Function(String is dst, String is structName, String is destroyFn){
						if { destroyFn == 'null' && eligibleStructs:get(key: structName, default: false) } then {
							local Boolean is singleExec: bi == 0 && !entryHasPred;
							local Map of Boolean is aliases: Map();
							if { analyzeCandidate(
								fn: fn, dst: dst, singleExec: singleExec,
								localAllocas: localAllocas, arcFreeFns: arcFreeFns, outAliases: aliases
							) } then {
								promotedDsts:set(key: dst, value: true);
								entryAllocs:push(item: IrInst:AllocaStruct(slot: dst, structName: structName));
								each aliases:keys() { (String is ak)
									promotedAliases:set(key: ak, value: true);
								}
							}
						}
					}
				] default {}
			}
		}

		if { entryAllocs:length() == 0 } then { return; }

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			local [IrInst] is nInsts: [];
			local [Int] is nLines: [];
			local [Int] is nCols: [];
			if { bi == 0 } then {
				each entryAllocs { (IrInst is ea)
					nInsts:push(item: ea);
					nLines:push(item: 0);
					nCols:push(item: 1);
				}
			}
			times blk:insts:length() { (Int is ii)
				local IrInst is inst: blk:insts:get(index: ii);
				local Int is ln: blk:instLines:get(index: ii, default: 0);
				local Int is cl: blk:instCols:get(index: ii, default: 1);
				local Boolean is drop: match(on: inst, when: [
					IrInst:Retain: local Function of Boolean(String is v){ return promotedAliases:has(key: v); },
					IrInst:Release: local Function of Boolean(String is v){ return promotedAliases:has(key: v); },
					IrInst:IrCall: local Function of Boolean(
						String is _d, Boolean is hd, IrType is _rt, String is callee, [IrType] is _at, [String] is args
					){
						return !hd && callee == RuntimeSymbols:CLAIM_POOL && args:length() == 1
							&& promotedAliases:has(key: args:get(index: 0, default: ''));
					},
					else: { false }
				]);
				if { !drop } then {
					local IrInst is rewritten: match(on: inst, when: [
						IrInst:AllocObj: local Function of IrInst(String is dst, String is structName, String is _df){
							if { promotedDsts:has(key: dst) } then {
								return IrInst:InitStackObj(dst: dst, structName: structName);
							}
							return inst;
						},
						else: { inst }
					]);
					nInsts:push(item: rewritten);
					nLines:push(item: ln);
					nCols:push(item: cl);
				}
			}
			blk:insts: nInsts;
			blk:instLines: nLines;
			blk:instCols: nCols;
		}
	}
}
