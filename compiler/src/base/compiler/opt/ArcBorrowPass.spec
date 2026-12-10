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
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrParam, IrType, RuntimeSymbols]],
		['base', 'struct', [Array, Map]]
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

	replace Function is runOnModule(IrModule is mod){
		local Map of Boolean is definedFns: Map();
		local Map of Boolean is alwaysPanic: Map();
		local Map of Boolean is readOnly: Map();

		local Int is fi: 0;
		while { fi < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				definedFns:set(key: fn:name, value: true);
				if { fnAlwaysPanics(fn: fn) } then {
					alwaysPanic:set(key: fn:name, value: true);
				}
				readOnly:set(key: fn:name, value: isLocallyReadOnly(fn: fn));
			}
			fi++;
		}

		# Fixed-point: propagate non-read-only status from callees to callers.
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			fi: 0;
			while { fi < mod:functions:length() } {
				local IrFunction is fn: mod:functions:get(index: fi);
				if { !fn:isExternal && readOnly:get(key: fn:name, default: false) } then {
					if { !callsOnlyReadOnly(fn: fn, definedFns: definedFns, readOnly: readOnly, alwaysPanic: alwaysPanic) } then {
						readOnly:set(key: fn:name, value: false);
						changed: true;
					}
				}
				fi++;
			}
		}

		local Map of Boolean is returnsClaimed: Map();
		fi: 0;
		while { fi < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				if { readOnly:get(key: fn:name, default: false) } then {
					elideBorrowedRetains(fn: fn);
				}
				if { fnReturnsClaimedPtr(fn: fn) } then {
					returnsClaimed:set(key: fn:name, value: true);
				}
			}
			fi++;
		}

		fi: 0;
		while { fi < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				elideDuplicatePoolClaims(fn: fn, returnsClaimed: returnsClaimed);
			}
			fi++;
		}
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

	## Returns true when [fn] is a single-block noreturn panic helper calling spec_panic.
	local Function of Boolean is fnAlwaysPanics(IrFunction is fn){
		if { fn:blocks:length() != 1 } then { return false; }
		local IrBlock is blk: fn:blocks:get(index: 0);
		local Int is ii: 0;
		while { ii < blk:insts:length() } {
			local Boolean is hit: match(on: blk:insts:get(index: ii), when: [
				IrInst:IrCall: local Function of Boolean(
					String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
				){
					return callee == RuntimeSymbols:SPEC_PANIC;
				},
				else: { return false; }
			]);
			if { hit } then { return true; }
			ii++;
		}
		return false;
	}

	## Returns true when [fn] performs no heap Ptr stores, no AllocObj, no Release,
	## and no IndirectCall. Scalar field stores (F64/I64/I1) cannot drop ARC refs.
	local Function of Boolean is isLocallyReadOnly(IrFunction is fn){
		if { fn:blocks:length() == 0 } then { return false; }
		local Map of Boolean is safeAllocas: collectLocalAllocas(fn: fn);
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
					IrInst:IndirectCall: { return true; },
					else: { return false; }
				]);
				if { bad } then { return false; }
				ii++;
			}
			bi++;
		}
		return true;
	}

	## Returns true when every direct call in [fn] targets a pool intrinsic,
	## pure read-only/math intrinsic, noreturn panic helper, or Ptr-read-only defined function.
	local Function of Boolean is callsOnlyReadOnly(
		IrFunction is fn, Map of Boolean is definedFns, Map of Boolean is readOnly, Map of Boolean is alwaysPanic
	){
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
						if { callee == RuntimeSymbols:SPEC_PANIC } then { return true; }
						if { alwaysPanic:has(key: callee) } then { return true; }
						if { definedFns:has(key: callee) } then {
							return readOnly:get(key: callee, default: false);
						}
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

	## Computes the set of caller-owned live pointer registers in read-only [fn].
	local Function of Map of Boolean is computeCallerOwnedRegs(IrFunction is fn){
		local Map of Boolean is safeAllocas: collectLocalAllocas(fn: fn);
		local Map of Boolean is liveRegs: Map();
		local Map of Boolean is fieldPtrFromLive: Map();
		liveRegs:set(key: 'null', value: true);

		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			if { p:ty == IrType:Ptr } then {
				liveRegs:set(key: p:name, value: true);
			}
		}

		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				match blk:insts:get(index: ii) when [
					IrInst:ConstString: local Function(String is dst, Int is _strId){
						liveRegs:set(key: dst, value: true);
					},
					else: { }
				]
				ii++;
			}
			bi++;
		}

		local Boolean is changed: true;
		while { changed } {
			changed: false;

			# Determine which non-escaping local allocas ONLY ever receive liveRegs.
			local Map of Boolean is slotHasStore: Map();
			local Map of Boolean is slotPoisoned: Map();
			bi: 0;
			while { bi < fn:blocks:length() } {
				local IrBlock is blk: fn:blocks:get(index: bi);
				local Int is ii: 0;
				while { ii < blk:insts:length() } {
					match blk:insts:get(index: ii) when [
						IrInst:Store: local Function(String is slot, String is val, IrType is ty){
							if { ty == IrType:Ptr && safeAllocas:has(key: slot) } then {
								slotHasStore:set(key: slot, value: true);
								if { !liveRegs:has(key: val) } then {
									slotPoisoned:set(key: slot, value: true);
								}
							}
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
						IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is _sn, Int is _fi){
							if { liveRegs:has(key: objPtr) && !fieldPtrFromLive:has(key: dst) } then {
								fieldPtrFromLive:set(key: dst, value: true);
								changed: true;
							}
						},
						IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
							if { fromType == IrType:Ptr && toType == IrType:Ptr && liveRegs:has(key: val) && !liveRegs:has(key: dst) } then {
								liveRegs:set(key: dst, value: true);
								changed: true;
							}
						},
						IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
							if { ty == IrType:Ptr && !liveRegs:has(key: dst) } then {
								if { fieldPtrFromLive:has(key: slot) } then {
									liveRegs:set(key: dst, value: true);
									changed: true;
								} else {
									if { safeAllocas:has(key: slot) && slotHasStore:has(key: slot) && !slotPoisoned:has(key: slot) } then {
										liveRegs:set(key: dst, value: true);
										changed: true;
									}
								}
							}
						},
						else: { }
					]
					ii++;
				}
				bi++;
			}
		}
		return liveRegs;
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
}
