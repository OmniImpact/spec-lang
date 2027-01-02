#! Package base:plugin:specnative
#! Per-function callee-saved register assignment (`RBX`, `R12`..`R15`) for
#! non-address-taken scalar [Alloca] slots and integer [IrParam] values.

Class is X64RegAlloc{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrParam, IrType]],
		['base', 'plugin', 'specnative', X64Encoder],
		['base', 'struct', [Array, Map]]
	];

	## Maps non-address-taken scalar `Alloca` slot name -> callee-saved register.
	Map of Int is allocaRegs: Map();
	## Maps read-only integer `IrParam` name -> callee-saved register.
	Map of Int is paramRegs: Map();
	## Maps hot multi-use integer SSA value name -> callee-saved register.
	Map of Int is ssaRegs: Map();
	## Ordered list of callee-saved registers used by the current function.
	Array of Int is usedRegs: Array();
	## Total operand use count of every `%name` across the function (for single-use Cmp+CondBr fusion).
	Map of Int is useCounts: Map();
	## Set of `%name` slots whose address escaped beyond direct `Load`/`Store`.
	Map of Boolean is addrTaken: Map();
	## Set of `%name` slots created by scalar `Alloca` (eligible for block-local load aliasing).
	Map of Boolean is scalarAllocas: Map();
	## Set of `Alloca` slots unconditionally written in the entry block before any read (skip zero-init).
	Map of Boolean is skipZeroInit: Map();

	local Function of Boolean is isFloat(IrType is ty){
		return ty == IrType:F64 || ty == IrType:F32;
	}

	local Function is markUsed(String is name, Boolean is isAddrUse){
		if { name == '' || !name:startsWith(prefix: '%') } then { return; }
		if { isAddrUse } then { addrTaken:set(key: name, value: true); }
		useCounts:set(key: name, value: useCounts:get(key: name, default: 0) + 1);
	}

	local Function is markList([String] is vals){
		times vals:length() { (Int is i)
			markUsed(name: vals:get(index: i, default: ''), isAddrUse: true);
		}
	}

	local Function is scanInst(IrInst is inst, Map of Boolean is allocaCands, Map of Boolean is floatSlots){
		match inst when [
			IrInst:Alloca: local Function(String is slot, IrType is ty){
				scalarAllocas:set(key: slot, value: true);
				if { !isFloat(ty: ty) } then { allocaCands:set(key: slot, value: true); }
				else { floatSlots:set(key: slot, value: true); }
			},
			IrInst:Load: local Function(String is _d, String is slot, IrType is ty){
				if { isFloat(ty: ty) } then { floatSlots:set(key: slot, value: true); }
				markUsed(name: slot, isAddrUse: false);
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is ty){
				if { isFloat(ty: ty) } then { floatSlots:set(key: slot, value: true); }
				markUsed(name: slot, isAddrUse: false);
				markUsed(name: val, isAddrUse: true);
			},
			IrInst:FieldPtr: local Function(String is _d, String is objPtr, String is _s, Int is _fi){
				markUsed(name: objPtr, isAddrUse: true);
			},
			IrInst:PtrElem: local Function(String is _d, String is basePtr, Int is _idx){
				markUsed(name: basePtr, isAddrUse: true);
			},
			IrInst:BinOp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				markUsed(name: lhs, isAddrUse: true);
				markUsed(name: rhs, isAddrUse: true);
			},
			IrInst:UnaryOp: local Function(String is _d, String is _op, String is operand, IrType is _ty){
				markUsed(name: operand, isAddrUse: true);
			},
			IrInst:Cmp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				markUsed(name: lhs, isAddrUse: true);
				markUsed(name: rhs, isAddrUse: true);
			},
			IrInst:IrCast: local Function(String is _d, String is val, IrType is _f, IrType is _t){
				markUsed(name: val, isAddrUse: true);
			},
			IrInst:IrCastU: local Function(String is _d, String is val, IrType is _f, IrType is _t){
				markUsed(name: val, isAddrUse: true);
			},
			IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _at, [String] is args){
				markList(vals: args);
			},
			IrInst:IrCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _ft, [IrType] is _at, [String] is args){
				markList(vals: args);
			},
			IrInst:IndirectCall: local Function(String is _d, Boolean is _h, IrType is _r, String is fnPtr, [IrType] is _at, [String] is args){
				markUsed(name: fnPtr, isAddrUse: true);
				markList(vals: args);
			},
			IrInst:IndirectCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is fnPtr, [IrType] is _ft, [IrType] is _at, [String] is args){
				markUsed(name: fnPtr, isAddrUse: true);
				markList(vals: args);
			},
			IrInst:IndirectCallAbi: local Function(String is _d, Boolean is _h, String is _ra, String is ro, String is fnPtr, [String] is _aa, [String] is args){
				markUsed(name: ro, isAddrUse: true);
				markUsed(name: fnPtr, isAddrUse: true);
				markList(vals: args);
			},
			IrInst:Retain: local Function(String is val){
				markUsed(name: val, isAddrUse: true);
			},
			IrInst:Release: local Function(String is val){
				markUsed(name: val, isAddrUse: true);
			},
			IrInst:CondBr: local Function(String is cond, String is _t, String is _e){
				markUsed(name: cond, isAddrUse: true);
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
				if { hasVal } then { markUsed(name: val, isAddrUse: true); }
			},
			else: {}
		]
	}

	local Function of Int is countListUses([String] is vals, String is target){
		local Int is n: 0;
		times vals:length() { (Int is i)
			if { vals:get(index: i, default: '') == target } then { n++; }
		}
		return n;
	}

	## Counts direct operand uses of [target] in a single [IrInst].
	Function of Int is countUsesInInst(IrInst is inst, String is target){
		return match inst when [
			IrInst:Load: local Function of Int(String is _d, String is slot, IrType is _ty){
				return if({ slot == target }, { 1 }, { 0 });
			},
			IrInst:Store: local Function of Int(String is slot, String is val, IrType is _ty){
				return if({ slot == target }, { 1 }, { 0 }) + if({ val == target }, { 1 }, { 0 });
			},
			IrInst:FieldPtr: local Function of Int(String is _d, String is objPtr, String is _s, Int is _fi){
				return if({ objPtr == target }, { 1 }, { 0 });
			},
			IrInst:PtrElem: local Function of Int(String is _d, String is basePtr, Int is _idx){
				return if({ basePtr == target }, { 1 }, { 0 });
			},
			IrInst:BinOp: local Function of Int(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				return if({ lhs == target }, { 1 }, { 0 }) + if({ rhs == target }, { 1 }, { 0 });
			},
			IrInst:UnaryOp: local Function of Int(String is _d, String is _op, String is operand, IrType is _ty){
				return if({ operand == target }, { 1 }, { 0 });
			},
			IrInst:Cmp: local Function of Int(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				return if({ lhs == target }, { 1 }, { 0 }) + if({ rhs == target }, { 1 }, { 0 });
			},
			IrInst:IrCast: local Function of Int(String is _d, String is val, IrType is _f, IrType is _t){
				return if({ val == target }, { 1 }, { 0 });
			},
			IrInst:IrCastU: local Function of Int(String is _d, String is val, IrType is _f, IrType is _t){
				return if({ val == target }, { 1 }, { 0 });
			},
			IrInst:IrCall: local Function of Int(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _at, [String] is args){
				return countListUses(vals: args, target: target);
			},
			IrInst:IrCallVariadic: local Function of Int(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _ft, [IrType] is _at, [String] is args){
				return countListUses(vals: args, target: target);
			},
			IrInst:IndirectCall: local Function of Int(String is _d, Boolean is _h, IrType is _r, String is fnPtr, [IrType] is _at, [String] is args){
				return if({ fnPtr == target }, { 1 }, { 0 }) + countListUses(vals: args, target: target);
			},
			IrInst:IndirectCallVariadic: local Function of Int(
				String is _d, Boolean is _h, IrType is _r, String is fnPtr,
				[IrType] is _ft, [IrType] is _at, [String] is args
			){
				return if({ fnPtr == target }, { 1 }, { 0 }) + countListUses(vals: args, target: target);
			},
			IrInst:IndirectCallAbi: local Function of Int(String is _d, Boolean is _h, String is _ra, String is ro, String is fnPtr, [String] is _aa, [String] is args){
				return if({ ro == target }, { 1 }, { 0 }) + if({ fnPtr == target }, { 1 }, { 0 }) + countListUses(vals: args, target: target);
			},
			IrInst:Retain: local Function of Int(String is val){
				return if({ val == target }, { 1 }, { 0 });
			},
			IrInst:Release: local Function of Int(String is val){
				return if({ val == target }, { 1 }, { 0 });
			},
			IrInst:CondBr: local Function of Int(String is cond, String is _t, String is _e){
				return if({ cond == target }, { 1 }, { 0 });
			},
			IrInst:Ret: local Function of Int(Boolean is hasVal, String is val, IrType is _ty){
				return if({ hasVal && val == target }, { 1 }, { 0 });
			},
			else: { 0 }
		];
	}

	## Returns true when every use of [dst] in the function occurs inside [blk] after [loadIdx]
	## and before any `Store` overwrites [slot], and [dst] is not captured by a lazy `FieldPtr`/`PtrElem`.
	Function of Boolean is isLoadLocalBeforeStore(IrBlock is blk, Int is loadIdx, String is dst, String is slot){
		local Int is totalUses: useCounts:get(key: dst, default: 0);
		if { totalUses == 0 } then { return true; }
		local Int is seen: 0;
		local Int is j: loadIdx + 1;
		while { j < blk:insts:length() } {
			local IrInst is inst: blk:insts:get(index: j);
			local Boolean is capturedLazy: match inst when [
				IrInst:FieldPtr: local Function of Boolean(String is _d, String is objPtr, String is _s, Int is _fi){
					return objPtr == dst;
				},
				IrInst:PtrElem: local Function of Boolean(String is _d, String is basePtr, Int is _idx){
					return basePtr == dst;
				},
				else: { false }
			];
			if { capturedLazy } then { return false; }
			seen: seen + countUsesInInst(inst: inst, target: dst);
			local Boolean is overwrites: match inst when [
				IrInst:Store: local Function of Boolean(String is s, String is _v, IrType is _ty){
					return s == slot;
				},
				else: { false }
			];
			if { overwrites } then {
				return seen == totalUses;
			}
			j++;
		}
		return seen == totalUses;
	}

	local Function is tryAddSsaCand(
		String is dst,
		Map of Boolean is added,
		Array of String is candNames,
		Array of Int is candKinds
	){
		if { dst != '' && !added:has(key: dst) && useCounts:get(key: dst, default: 0) >= 2 } then {
			added:set(key: dst, value: true);
			candNames:add(item: dst);
			candKinds:add(item: 2);
		}
	}

	local Function is collectCandidates(
		IrFunction is fn,
		Map of Boolean is allocaCands,
		Map of Boolean is floatSlots,
		Array of String is candNames,
		Array of Int is candKinds
	){
		local Map of Boolean is added: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Alloca: local Function(String is slot, IrType is _ty){
						local Boolean is okSlot: allocaCands:has(key: slot)
							&& !floatSlots:has(key: slot)
							&& !addrTaken:has(key: slot)
							&& !added:has(key: slot)
							&& useCounts:get(key: slot, default: 0) >= 2;
						if { okSlot } then {
							added:set(key: slot, value: true);
							candNames:add(item: slot);
							candKinds:add(item: 1);
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						if { !isFloat(ty: ty) && !allocaCands:has(key: slot) } then {
							tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
						}
					},
					IrInst:BinOp: local Function(String is dst, String is _op, String is _l, String is _r, IrType is ty){
						if { !isFloat(ty: ty) } then {
							tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
						}
					},
					IrInst:UnaryOp: local Function(String is dst, String is _op, String is _v, IrType is ty){
						if { !isFloat(ty: ty) } then {
							tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
						}
					},
					IrInst:Cmp: local Function(String is dst, String is _op, String is _l, String is _r, IrType is _ty){
						tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
					},
					IrInst:IrCast: local Function(String is dst, String is _v, IrType is _f, IrType is toType){
						if { !isFloat(ty: toType) } then {
							tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
						}
					},
					IrInst:IrCastU: local Function(String is dst, String is _v, IrType is _f, IrType is toType){
						if { !isFloat(ty: toType) } then {
							tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
						}
					},
					IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is _c, [IrType] is _at, [String] is _args){
						if { hasDst && !isFloat(ty: retType) } then {
							tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
						}
					},
					IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is _fp, [IrType] is _at, [String] is _args){
						if { hasDst && !isFloat(ty: retType) } then {
							tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
						}
					},
					IrInst:IndirectCallVariadic: local Function(
						String is dst, Boolean is hasDst, IrType is retType, String is _fp,
						[IrType] is _ft, [IrType] is _at, [String] is _args
					){
						if { hasDst && !isFloat(ty: retType) } then {
							tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
						}
					},
					IrInst:AllocObj: local Function(String is dst, String is _s, String is _d){
						tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
					},
					IrInst:ConstString: local Function(String is dst, Int is _sid){
						tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
					},
					IrInst:GlobalAddr: local Function(String is dst, String is _g){
						tryAddSsaCand(dst: dst, added: added, candNames: candNames, candKinds: candKinds);
					},
					else: {}
				]
			}
		}
		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			if { !isFloat(ty: p:ty) && !added:has(key: p:name) && useCounts:get(key: p:name, default: 0) >= 2 } then {
				added:set(key: p:name, value: true);
				candNames:add(item: p:name);
				candKinds:add(item: 0);
			}
		}
	}

	local Function of String is scratchDefName(IrInst is inst){
		return match inst when [
			IrInst:Load: local Function of String(String is dst, String is slot, IrType is ty){
				return if({ isFloat(ty: ty) || allocaRegs:has(key: slot) }, { '' }, { dst });
			},
			IrInst:BinOp: local Function of String(String is dst, String is _op, String is _l, String is _r, IrType is ty){
				return if({ isFloat(ty: ty) }, { '' }, { dst });
			},
			IrInst:UnaryOp: local Function of String(String is dst, String is _op, String is _v, IrType is ty){
				return if({ isFloat(ty: ty) }, { '' }, { dst });
			},
			IrInst:Cmp: local Function of String(String is dst, String is _op, String is _l, String is _r, IrType is _ty){
				return dst;
			},
			IrInst:IrCast: local Function of String(String is dst, String is _v, IrType is _f, IrType is toType){
				return if({ isFloat(ty: toType) }, { '' }, { dst });
			},
			IrInst:IrCastU: local Function of String(String is dst, String is _v, IrType is _f, IrType is toType){
				return if({ isFloat(ty: toType) }, { '' }, { dst });
			},
			IrInst:IrCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is _c, [IrType] is _at, [String] is _args){
				return if({ hasDst && !isFloat(ty: retType) }, { dst }, { '' });
			},
			IrInst:IndirectCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is _fp, [IrType] is _at, [String] is _args){
				return if({ hasDst && !isFloat(ty: retType) }, { dst }, { '' });
			},
			IrInst:AllocObj: local Function of String(String is dst, String is _s, String is _d){
				return dst;
			},
			IrInst:ConstString: local Function of String(String is dst, Int is _sid){
				return if({ useCounts:get(key: dst, default: 0) <= 1 }, { '' }, { dst });
			},
			IrInst:GlobalAddr: local Function of String(String is dst, String is _g){
				return if({ useCounts:get(key: dst, default: 0) <= 1 }, { '' }, { dst });
			},
			else: { '' }
		];
	}

	local Function of Boolean is isCallClobber(IrInst is inst){
		return match inst when [
			IrInst:IrCall: { true },
			IrInst:IrCallVariadic: { true },
			IrInst:IndirectCall: { true },
			IrInst:IndirectCallVariadic: { true },
			IrInst:IndirectCallAbi: { true },
			IrInst:AllocObj: { true },
			IrInst:Retain: { true },
			IrInst:Release: { true },
			IrInst:BinOp: local Function of Boolean(String is _d, String is op, String is _l, String is _r, IrType is ty){
				return op == '%' && isFloat(ty: ty);
			},
			else: { false }
		];
	}

	local Function of Boolean is isSafeLastUseCall(IrInst is inst){
		return match inst when [
			IrInst:Retain: { true },
			IrInst:Release: { true },
			IrInst:IrCall: local Function of Boolean(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is args){
				if { callee:startsWith(prefix: '__spec_dynlib_call_') || callee:startsWith(prefix: '@__spec_dynlib_call_') } then {
					return false;
				}
				return args:length() <= 4;
			},
			else: { false }
		];
	}

	local Function is recordScratchUse(
		String is name,
		Int is ii,
		Boolean is isLazyCap,
		Map of Int is defIdx,
		Map of Int is localUses,
		Map of Int is lastUse,
		Map of Boolean is disq
	){
		if { !defIdx:has(key: name) } then { return; }
		localUses:set(key: name, value: localUses:get(key: name, default: 0) + 1);
		lastUse:set(key: name, value: ii);
		if { isLazyCap } then { disq:set(key: name, value: true); }
	}

	local Function is recordScratchList(
		[String] is vals,
		Int is ii,
		Map of Int is defIdx,
		Map of Int is localUses,
		Map of Int is lastUse,
		Map of Boolean is disq
	){
		times vals:length() { (Int is i)
			recordScratchUse(
				name: vals:get(index: i, default: ''), ii: ii, isLazyCap: false,
				defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq
			);
		}
	}

	local Function is scanScratchUses(
		IrInst is inst,
		Int is ii,
		Map of Int is defIdx,
		Map of Int is localUses,
		Map of Int is lastUse,
		Map of Boolean is disq
	){
		match inst when [
			IrInst:Load: local Function(String is _d, String is slot, IrType is _ty){
				recordScratchUse(name: slot, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is _ty){
				recordScratchUse(name: slot, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
				recordScratchUse(name: val, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:FieldPtr: local Function(String is _d, String is objPtr, String is _s, Int is _fi){
				recordScratchUse(name: objPtr, ii: ii, isLazyCap: true, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:PtrElem: local Function(String is _d, String is basePtr, Int is _idx){
				recordScratchUse(name: basePtr, ii: ii, isLazyCap: true, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:BinOp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				recordScratchUse(name: lhs, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
				recordScratchUse(name: rhs, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:UnaryOp: local Function(String is _d, String is _op, String is operand, IrType is _ty){
				recordScratchUse(name: operand, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:Cmp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				recordScratchUse(name: lhs, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
				recordScratchUse(name: rhs, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:IrCast: local Function(String is _d, String is val, IrType is _f, IrType is _t){
				recordScratchUse(name: val, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:IrCastU: local Function(String is _d, String is val, IrType is _f, IrType is _t){
				recordScratchUse(name: val, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _at, [String] is args){
				recordScratchList(vals: args, ii: ii, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:IrCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _ft, [IrType] is _at, [String] is args){
				recordScratchList(vals: args, ii: ii, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:IndirectCall: local Function(String is _d, Boolean is _h, IrType is _r, String is fnPtr, [IrType] is _at, [String] is args){
				recordScratchUse(name: fnPtr, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
				recordScratchList(vals: args, ii: ii, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:IndirectCallVariadic: local Function(
				String is _d, Boolean is _h, IrType is _r, String is fnPtr,
				[IrType] is _ft, [IrType] is _at, [String] is args
			){
				recordScratchUse(name: fnPtr, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
				recordScratchList(vals: args, ii: ii, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:IndirectCallAbi: local Function(String is _d, Boolean is _h, String is _ra, String is ro, String is fnPtr, [String] is _aa, [String] is args){
				recordScratchUse(name: ro, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
				recordScratchUse(name: fnPtr, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
				recordScratchList(vals: args, ii: ii, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:Retain: local Function(String is val){
				recordScratchUse(name: val, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:Release: local Function(String is val){
				recordScratchUse(name: val, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:CondBr: local Function(String is cond, String is _t, String is _e){
				recordScratchUse(name: cond, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
				if { hasVal } then {
					recordScratchUse(name: val, ii: ii, isLazyCap: false, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
				}
			},
			else: {}
		]
	}

	local Function of Boolean is canUseScratchInterval(IrBlock is blk, [Boolean] is callFlags, Int is defAt, Int is endAt){
		local Int is k: defAt + 1;
		while { k < endAt } {
			if { callFlags:get(index: k) } then { return false; }
			k++;
		}
		if { callFlags:get(index: endAt) && !isSafeLastUseCall(inst: blk:insts:get(index: endAt)) } then {
			return false;
		}
		return true;
	}

	local Function of Int is pickFreeScratchReg(Array of Int is regEnd, Int is ii){
		times 3 { (Int is pi)
			if { regEnd:get(index: pi, default: -1) < ii } then {
				return pi;
			}
		}
		return -1;
	}

	## Allocates volatile scratch registers (`R8`, `R9`, `R11`) to intra-block, call-free SSA temporaries in [blk].
	Function of Map of Int is allocateBlockScratch(IrBlock is blk, Boolean is disabled){
		local Map of Int is result: Map();
		local Int is n: blk:insts:length();
		if { disabled || n < 2 } then { return result; }
		local Map of Int is defIdx: Map();
		local Map of Int is localUses: Map();
		local Map of Int is lastUse: Map();
		local Map of Boolean is disq: Map();
		local [Boolean] is callFlags: [];
		times n { (Int is ii)
			local IrInst is inst: blk:insts:get(index: ii);
			callFlags:push(item: isCallClobber(inst: inst));
			local String is d: scratchDefName(inst: inst);
			if { d != '' && !ssaRegs:has(key: d) && useCounts:get(key: d, default: 0) >= 1 } then {
				defIdx:set(key: d, value: ii);
			}
			scanScratchUses(inst: inst, ii: ii, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
		}
		local [Int] is pool: [X64Encoder:R8, X64Encoder:R9, X64Encoder:R11];
		local Array of Int is regEnd: Array([-1, -1, -1]);
		times n { (Int is ii)
			local String is d: scratchDefName(inst: blk:insts:get(index: ii));
			local Int is lu: localUses:get(key: d, default: 0);
			local Int is endAt: lastUse:get(key: d, default: -1);
			local Boolean is eligible: d != '' && defIdx:has(key: d) && !disq:has(key: d)
				&& lu > 0 && lu == useCounts:get(key: d, default: 0) && endAt > ii;
			if { eligible && canUseScratchInterval(blk: blk, callFlags: callFlags, defAt: ii, endAt: endAt) } then {
				local Int is picked: pickFreeScratchReg(regEnd: regEnd, ii: ii);
				if { picked >= 0 } then {
					result:set(key: d, value: pool:get(index: picked));
					regEnd:set(index: picked, item: endAt);
				}
			}
		}
		return result;
	}

	local Function is analyzeEntrySkipZeroInit(IrFunction is fn){
		if { fn:blocks:length() == 0 } then { return; }
		local IrBlock is entry: fn:blocks:get(index: 0);
		local Map of Boolean is seenLoad: Map();
		times entry:insts:length() { (Int is ii)
			match entry:insts:get(index: ii) when [
				IrInst:Load: local Function(String is _d, String is slot, IrType is _ty){
					seenLoad:set(key: slot, value: true);
				},
				IrInst:Store: local Function(String is slot, String is _v, IrType is _ty){
					if { scalarAllocas:has(key: slot) && !addrTaken:has(key: slot) && !seenLoad:has(key: slot) } then {
						skipZeroInit:set(key: slot, value: true);
					}
				},
				else: {}
			]
		}
	}

	## Analyzes [fn] and assigns up to 5 hot scalar allocas / integer params / SSA values to `RBX`, `R12`..`R15`.
	Function is analyze(IrFunction is fn, Boolean is disabled){
		allocaRegs: Map();
		paramRegs: Map();
		ssaRegs: Map();
		usedRegs: Array();
		useCounts: Map();
		addrTaken: Map();
		scalarAllocas: Map();
		skipZeroInit: Map();

		local Map of Boolean is allocaCands: Map();
		local Map of Boolean is floatSlots: Map();
		local Array of String is candNames: Array();
		local Array of Int is candKinds: Array(); # 0=param, 1=alloca, 2=ssa

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				scanInst(inst: blk:insts:get(index: ii), allocaCands: allocaCands, floatSlots: floatSlots);
			}
		}
		if { disabled } then { return; }

		analyzeEntrySkipZeroInit(fn: fn);
		collectCandidates(
			fn: fn, allocaCands: allocaCands, floatSlots: floatSlots,
			candNames: candNames, candKinds: candKinds
		);

		# Greedily pick up to 5 highest-use candidates for RBX, R12, R13, R14, R15
		local [Int] is pool: [X64Encoder:RBX, X64Encoder:R12, X64Encoder:R13, X64Encoder:R14, X64Encoder:R15];
		local Array of Boolean is picked: Array();
		times candNames:length() { picked:add(item: false); }

		times pool:length() { (Int is ri)
			local Int is bestIdx: -1;
			local Int is bestScore: 1;
			times candNames:length() { (Int is ci)
				if { !picked:get(index: ci, default: false) } then {
					local Int is sc: useCounts:get(key: candNames:get(index: ci, default: ''), default: 0);
					if { sc > bestScore } then {
						bestScore: sc;
						bestIdx: ci;
					}
				}
			}
			if { bestIdx >= 0 } then {
				picked:set(index: bestIdx, item: true);
				local Int is reg: pool:get(index: ri);
				local String is nm: candNames:get(index: bestIdx, default: '');
				local Int is kind: candKinds:get(index: bestIdx, default: 0);
				usedRegs:add(item: reg);
				if { kind == 1 } then {
					allocaRegs:set(key: nm, value: reg);
				} else if { kind == 2 } then {
					ssaRegs:set(key: nm, value: reg);
				} else {
					paramRegs:set(key: nm, value: reg);
				}
			}
		}
	}
}
