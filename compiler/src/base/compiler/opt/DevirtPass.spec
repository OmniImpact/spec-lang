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
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', Map]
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

		local Map of Boolean is noOpInit: Map();
		local Map of Boolean is unusedSelf: Map();
		local Int is fi: 0;
		while { fi < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				if { isNoOpInit(fn: fn) } then {
					noOpInit:set(key: fn:name, value: true);
				}
				if { fnNeverReadsSelf(fn: fn) } then {
					unusedSelf:set(key: fn:name, value: true);
				}
			}
			fi++;
		}

		fi: 0;
		while { fi < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				processFunction(fn: fn, structMap: structMap, noOpInit: noOpInit, unusedSelf: unusedSelf);
			}
			fi++;
		}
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

	local Function is processFunction(
		IrFunction is fn,
		Map of IrStruct is structMap,
		Map of Boolean is noOpInit,
		Map of Boolean is unusedSelf
	){
		# Pass 1: Track known struct types from AllocObj and devirtualize IndirectCalls.
		local Map of String is knownType: Map();
		local Map of String is vtPtrType: Map();
		local Map of String is vtLoadedType: Map();
		local Map of String is vtRecvStruct: Map();
		local Map of String is tagStruct: Map();
		local Map of String is fnSlotTarget: Map();
		local Map of String is fnPtrTarget: Map();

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
						if { vtLoadedType:has(key: basePtr) } then {
							local String is sname: vtLoadedType:get(key: basePtr, default: '');
							if { structMap:has(key: sname) } then {
								local IrStruct is st: structMap:get(key: sname, default: IrStruct(name: ''));
								local String is recvS: vtRecvStruct:get(key: basePtr, default: '');
								local String is target: st:resolveVtableFn(recvStruct: recvS, slot: index);
								if { target != '' && target != 'null' } then {
									fnSlotTarget:set(key: dst, value: target);
								}
							}
						}
						return inst;
					},
					IrInst:IndirectCall: local Function of IrInst(
						String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args
					){
						if { fnPtrTarget:has(key: fnPtr) } then {
							local String is target: fnPtrTarget:get(key: fnPtr, default: '');
							local [String] is newArgs: args;
							if { unusedSelf:has(key: target) && newArgs:length() > 0 && argTypes:length() > 0
								&& argTypes:get(index: 0) == IrType:Ptr } then {
								local [String] is nulled: ['null'];
								range 1 newArgs:length() { (Int is ai)
									nulled:push(item: newArgs:get(index: ai, default: ''));
								}
								newArgs: nulled;
							}
							return IrInst:IrCall(
								dst: dst, hasDst: hasDst, retType: retType, callee: target, argTypes: argTypes, args: newArgs
							);
						}
						return inst;
					},
					IrInst:IrCall: local Function of IrInst(
						String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args
					){
						if { hasDst && callee == '__spec_vtable_for' && args:length() >= 2
							&& vtLoadedType:has(key: args:get(index: 0)) && tagStruct:has(key: args:get(index: 1)) } then {
							vtLoadedType:set(key: dst, value: vtLoadedType:get(key: args:get(index: 0), default: ''));
							vtRecvStruct:set(key: dst, value: tagStruct:get(key: args:get(index: 1), default: ''));
							return inst;
						}
						if { unusedSelf:has(key: callee) && args:length() > 0 && argTypes:length() > 0
							&& argTypes:get(index: 0) == IrType:Ptr
							&& args:get(index: 0, default: '') != 'null' } then {
							local [String] is nulled: ['null'];
							range 1 args:length() { (Int is ai)
								nulled:push(item: args:get(index: ai, default: ''));
							}
							return IrInst:IrCall(
								dst: dst, hasDst: hasDst, retType: retType, callee: callee, argTypes: argTypes, args: nulled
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
