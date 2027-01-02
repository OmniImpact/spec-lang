#! Package base:plugin:specnative
#! Per-function callee-saved register assignment (`RBX`, `R12`..`R15`) for
#! non-address-taken scalar [Alloca] slots and integer [IrParam] values.

Class of INativePass is X64RegAlloc{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrParam, IrType]],
		['base', 'plugin', 'specnative', [INativePass, NativeFnPlan, NativeLoopAndColdPass, X64Encoder]],
		['base', 'struct', [Array, Map]]
	];

	replace Function of String is name(){
		return 'x64-regalloc';
	}

	replace Function of Int is order(){
		return 20;
	}

	replace Function is runOnFunction(IrFunction is fn, NativeFnPlan is plan, Boolean is debugMode){
		analyze(fn: fn, plan: plan, disabled: debugMode);
	}

	local Function of Boolean is isFloat(IrType is ty){
		return ty == IrType:F64 || ty == IrType:F32;
	}

	local Function of String is stripAt(String is sym){
		if { sym:startsWith(prefix: '@') } then {
			return sym:substring(start: 1, end: sym:length());
		}
		return sym;
	}

	local Function is markUsed(
		NativeFnPlan is plan,
		Map of Int is weightedUses,
		Map of Int is lastUseBlk,
		Int is bi,
		Int is weight,
		String is name,
		Boolean is isAddrUse
	){
		if { name == '' || !name:startsWith(prefix: '%') } then { return; }
		if { isAddrUse } then { plan:addrTaken:set(key: name, value: true); }
		plan:useCounts:set(key: name, value: plan:useCounts:get(key: name, default: 0) + 1);
		weightedUses:set(key: name, value: weightedUses:get(key: name, default: 0) + weight);
		if { bi > lastUseBlk:get(key: name, default: -1) } then {
			lastUseBlk:set(key: name, value: bi);
		}
	}

	local Function is markList(
		NativeFnPlan is plan,
		Map of Int is weightedUses,
		Map of Int is lastUseBlk,
		Int is bi,
		Int is weight,
		[String] is vals
	){
		times vals:length() { (Int is i)
			markUsed(
				plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi,
				weight: weight, name: vals:get(index: i, default: ''), isAddrUse: true
			);
		}
	}

	local Function is scanInst(
		NativeFnPlan is plan,
		Map of Int is weightedUses,
		Map of Int is lastUseBlk,
		Map of String is fieldBaseOf,
		Int is bi,
		Int is weight,
		IrInst is inst,
		Map of Boolean is allocaCands,
		Map of Boolean is floatSlots,
		Map of Boolean is f64AllocaCands,
		Map of Boolean is nonF64Slots
	){
		match inst when [
			IrInst:Alloca: local Function(String is slot, IrType is ty){
				plan:scalarAllocas:set(key: slot, value: true);
				if { !isFloat(ty: ty) } then {
					allocaCands:set(key: slot, value: true);
					nonF64Slots:set(key: slot, value: true);
				} else {
					floatSlots:set(key: slot, value: true);
					if { ty == IrType:F64 } then {
						f64AllocaCands:set(key: slot, value: true);
					} else {
						nonF64Slots:set(key: slot, value: true);
					}
				}
			},
			IrInst:Load: local Function(String is _d, String is slot, IrType is ty){
				if { isFloat(ty: ty) } then { floatSlots:set(key: slot, value: true); }
				if { ty != IrType:F64 } then { nonF64Slots:set(key: slot, value: true); }
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: slot, isAddrUse: false);
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is ty){
				if { isFloat(ty: ty) } then { floatSlots:set(key: slot, value: true); }
				if { ty != IrType:F64 } then { nonF64Slots:set(key: slot, value: true); }
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: slot, isAddrUse: false);
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: val, isAddrUse: true);
			},
			IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is _s, Int is _fi){
				if { dst != '' && objPtr != '' } then { fieldBaseOf:set(key: dst, value: objPtr); }
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: objPtr, isAddrUse: true);
			},
			IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is _idx){
				if { dst != '' && basePtr != '' } then { fieldBaseOf:set(key: dst, value: basePtr); }
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: basePtr, isAddrUse: true);
			},
			IrInst:BinOp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: lhs, isAddrUse: true);
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: rhs, isAddrUse: true);
			},
			IrInst:UnaryOp: local Function(String is _d, String is _op, String is operand, IrType is _ty){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: operand, isAddrUse: true);
			},
			IrInst:Cmp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: lhs, isAddrUse: true);
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: rhs, isAddrUse: true);
			},
			IrInst:IrCast: local Function(String is _d, String is val, IrType is _f, IrType is _t){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: val, isAddrUse: true);
			},
			IrInst:IrCastU: local Function(String is _d, String is val, IrType is _f, IrType is _t){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: val, isAddrUse: true);
			},
			IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _at, [String] is args){
				markList(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, vals: args);
			},
			IrInst:IrCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _ft, [IrType] is _at, [String] is args){
				markList(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, vals: args);
			},
			IrInst:IndirectCall: local Function(String is _d, Boolean is _h, IrType is _r, String is fnPtr, [IrType] is _at, [String] is args){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: fnPtr, isAddrUse: true);
				markList(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, vals: args);
			},
			IrInst:IndirectCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is fnPtr, [IrType] is _ft, [IrType] is _at, [String] is args){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: fnPtr, isAddrUse: true);
				markList(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, vals: args);
			},
			IrInst:IndirectCallAbi: local Function(String is _d, Boolean is _h, String is _ra, String is ro, String is fnPtr, [String] is _aa, [String] is args){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: ro, isAddrUse: true);
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: fnPtr, isAddrUse: true);
				markList(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, vals: args);
			},
			IrInst:Retain: local Function(String is val){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: val, isAddrUse: true);
			},
			IrInst:Release: local Function(String is val){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: val, isAddrUse: true);
			},
			IrInst:CondBr: local Function(String is cond, String is _t, String is _e){
				markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: cond, isAddrUse: true);
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
				if { hasVal } then {
					markUsed(plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, bi: bi, weight: weight, name: val, isAddrUse: true);
				}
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
	Function of Boolean is isLoadLocalBeforeStore(NativeFnPlan is plan, IrBlock is blk, Int is loadIdx, String is dst, String is slot){
		local Int is totalUses: plan:useCounts:get(key: dst, default: 0);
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
		NativeFnPlan is plan,
		String is dst,
		Int is defBi,
		Map of Boolean is added,
		Array of String is candNames,
		Array of Int is candKinds,
		Array of Int is candDefBlks
	){
		if { dst != '' && !added:has(key: dst) && plan:useCounts:get(key: dst, default: 0) >= 2 } then {
			added:set(key: dst, value: true);
			candNames:add(item: dst);
			candKinds:add(item: 2);
			candDefBlks:add(item: defBi);
		}
	}

	local Function is collectCandidates(
		IrFunction is fn,
		NativeFnPlan is plan,
		Map of Boolean is allocaCands,
		Map of Boolean is floatSlots,
		Map of Boolean is f64AllocaCands,
		Map of Boolean is nonF64Slots,
		Array of String is candNames,
		Array of Int is candKinds,
		Array of Int is candDefBlks
	){
		local Map of Boolean is added: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Alloca: local Function(String is slot, IrType is _ty){
						local Boolean is gpAlloca: allocaCands:has(key: slot) && !floatSlots:has(key: slot);
						local Boolean is f64NonLeaf: !plan:isLeaf && f64AllocaCands:has(key: slot) && !nonF64Slots:has(key: slot);
						local Boolean is okSlot: (gpAlloca || f64NonLeaf)
							&& !plan:addrTaken:has(key: slot)
							&& !added:has(key: slot)
							&& plan:useCounts:get(key: slot, default: 0) >= 2;
						if { okSlot } then {
							added:set(key: slot, value: true);
							candNames:add(item: slot);
							candKinds:add(item: 1);
							candDefBlks:add(item: 0);
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						if { !isFloat(ty: ty) && !allocaCands:has(key: slot) } then {
							tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
						}
					},
					IrInst:BinOp: local Function(String is dst, String is _op, String is _l, String is _r, IrType is ty){
						if { !isFloat(ty: ty) } then {
							tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
						}
					},
					IrInst:UnaryOp: local Function(String is dst, String is _op, String is _v, IrType is ty){
						if { !isFloat(ty: ty) } then {
							tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
						}
					},
					IrInst:Cmp: local Function(String is dst, String is _op, String is _l, String is _r, IrType is _ty){
						tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
					},
					IrInst:IrCast: local Function(String is dst, String is _v, IrType is _f, IrType is toType){
						if { !isFloat(ty: toType) } then {
							tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
						}
					},
					IrInst:IrCastU: local Function(String is dst, String is _v, IrType is _f, IrType is toType){
						if { !isFloat(ty: toType) } then {
							tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
						}
					},
					IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is _c, [IrType] is _at, [String] is _args){
						if { hasDst && !isFloat(ty: retType) } then {
							tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
						}
					},
					IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is _fp, [IrType] is _at, [String] is _args){
						if { hasDst && !isFloat(ty: retType) } then {
							tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
						}
					},
					IrInst:IndirectCallVariadic: local Function(
						String is dst, Boolean is hasDst, IrType is retType, String is _fp,
						[IrType] is _ft, [IrType] is _at, [String] is _args
					){
						if { hasDst && !isFloat(ty: retType) } then {
							tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
						}
					},
					IrInst:AllocObj: local Function(String is dst, String is _s, String is _d){
						tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
					},
					IrInst:ConstString: local Function(String is dst, Int is _sid){
						tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
					},
					IrInst:GlobalAddr: local Function(String is dst, String is _g){
						tryAddSsaCand(plan: plan, dst: dst, defBi: bi, added: added, candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks);
					},
					else: {}
				]
			}
		}
		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			local Boolean is okParam: !isFloat(ty: p:ty) || (!plan:isLeaf && p:ty == IrType:F64);
			if { okParam && !added:has(key: p:name) && plan:useCounts:get(key: p:name, default: 0) >= 2 } then {
				added:set(key: p:name, value: true);
				candNames:add(item: p:name);
				candKinds:add(item: 0);
				candDefBlks:add(item: 0);
			}
		}
	}

	local Function of String is scratchDefName(NativeFnPlan is plan, IrInst is inst){
		return match inst when [
			IrInst:Load: local Function of String(String is dst, String is slot, IrType is ty){
				return if({ isFloat(ty: ty) || plan:allocaRegs:has(key: slot) }, { '' }, { dst });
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
				return if({ plan:useCounts:get(key: dst, default: 0) <= 1 }, { '' }, { dst });
			},
			IrInst:GlobalAddr: local Function of String(String is dst, String is _g){
				return if({ plan:useCounts:get(key: dst, default: 0) <= 1 }, { '' }, { dst });
			},
			else: { '' }
		];
	}

	local Function of Boolean is isCallClobber(IrInst is inst){
		return match inst when [
			IrInst:IrCall: local Function of Boolean(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is args){
				local String is bare: stripAt(sym: callee);
				return !NativeLoopAndColdPass:isInlinedZeroCallIntrinsic(bareCallee: bare, argc: args:length());
			},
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

	local Function of String is xmmScratchDefName(IrInst is inst){
		return match inst when [
			IrInst:Load: local Function of String(String is dst, String is _s, IrType is ty){
				return if({ ty == IrType:F64 }, { dst }, { '' });
			},
			IrInst:BinOp: local Function of String(String is dst, String is op, String is _l, String is _r, IrType is ty){
				return if({ ty == IrType:F64 && op != '%' }, { dst }, { '' });
			},
			IrInst:UnaryOp: local Function of String(String is dst, String is _op, String is _o, IrType is ty){
				return if({ ty == IrType:F64 }, { dst }, { '' });
			},
			IrInst:IrCast: local Function of String(String is dst, String is _v, IrType is _ft, IrType is toType){
				return if({ toType == IrType:F64 }, { dst }, { '' });
			},
			IrInst:IrCastU: local Function of String(String is dst, String is _v, IrType is _ft, IrType is toType){
				return if({ toType == IrType:F64 }, { dst }, { '' });
			},
			IrInst:IrCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is _c, [IrType] is _at, [String] is _args){
				return if({ hasDst && retType == IrType:F64 }, { dst }, { '' });
			},
			IrInst:IndirectCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is _fp, [IrType] is _at, [String] is _args){
				return if({ hasDst && retType == IrType:F64 }, { dst }, { '' });
			},
			else: { '' }
		];
	}

	local Function of Boolean is canUseXmmScratchInterval([Boolean] is callFlags, Int is defAt, Int is endAt){
		local Int is k: defAt + 1;
		while { k <= endAt } {
			if { callFlags:get(index: k) } then { return false; }
			k++;
		}
		return true;
	}

	local Function of Int is pickFreePoolReg(Array of Int is regEnd, Int is ii){
		times regEnd:length() { (Int is pi)
			if { regEnd:get(index: pi, default: -1) < ii } then {
				return pi;
			}
		}
		return -1;
	}

	## Allocates volatile XMM scratch registers (`XMM8`..`XMM15`, then `XMM2`..`XMM7`, skipping
	## registers in `plan:xmmRegs`) to intra-block, call-free `F64` SSA temporaries in [blk].
	Function of Map of Int is allocateBlockXmmScratch(NativeFnPlan is plan, IrBlock is blk, Boolean is disabled){
		local Map of Int is result: Map();
		local Int is n: blk:insts:length();
		if { disabled || n < 2 } then { return result; }
		local [Int] is candRegs: [
			X64Encoder:XMM8, X64Encoder:XMM9, X64Encoder:XMM10, X64Encoder:XMM11,
			X64Encoder:XMM12, X64Encoder:XMM13, X64Encoder:XMM14, X64Encoder:XMM15,
			X64Encoder:XMM2, X64Encoder:XMM3, X64Encoder:XMM4,
			X64Encoder:XMM5, X64Encoder:XMM6, X64Encoder:XMM7
		];
		local Map of Boolean is usedByPlan: Map();
		local Array of String is xKeys: plan:xmmRegs:keys();
		times xKeys:length() { (Int is ki)
			local Int is xr: plan:xmmRegs:get(key: xKeys:get(index: ki, default: ''), default: -1);
			if { xr >= 0 } then { usedByPlan:set(key: "{{xr}}", value: true); }
		}
		local [Int] is pool: [];
		local Array of Int is regEnd: Array();
		times candRegs:length() { (Int is ci)
			local Int is r: candRegs:get(index: ci);
			if { !usedByPlan:has(key: "{{r}}") } then {
				pool:push(item: r);
				regEnd:add(item: -1);
			}
		}
		if { pool:length() == 0 } then { return result; }

		local Map of Int is defIdx: Map();
		local Map of Int is localUses: Map();
		local Map of Int is lastUse: Map();
		local Map of Boolean is disq: Map();
		local [Boolean] is callFlags: [];
		times n { (Int is ii)
			local IrInst is inst: blk:insts:get(index: ii);
			callFlags:push(item: isCallClobber(inst: inst));
			local String is d: xmmScratchDefName(inst: inst);
			if { d != '' && !plan:xmmRegs:has(key: d) && plan:useCounts:get(key: d, default: 0) >= 1 } then {
				defIdx:set(key: d, value: ii);
			}
			scanScratchUses(inst: inst, ii: ii, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
		}
		times n { (Int is ii)
			local String is d: xmmScratchDefName(inst: blk:insts:get(index: ii));
			local Int is lu: localUses:get(key: d, default: 0);
			local Int is endAt: lastUse:get(key: d, default: -1);
			local Boolean is eligible: d != '' && defIdx:has(key: d) && !disq:has(key: d)
				&& lu > 0 && lu == plan:useCounts:get(key: d, default: 0) && endAt > ii;
			if { eligible && canUseXmmScratchInterval(callFlags: callFlags, defAt: ii, endAt: endAt) } then {
				local Int is picked: pickFreePoolReg(regEnd: regEnd, ii: ii);
				if { picked >= 0 } then {
					result:set(key: d, value: pool:get(index: picked));
					regEnd:set(index: picked, item: endAt);
				}
			}
		}
		return result;
	}

	## Allocates volatile scratch registers (`R8`, `R9`, `R11`) to intra-block, call-free SSA temporaries in [blk].
	Function of Map of Int is allocateBlockScratch(NativeFnPlan is plan, IrBlock is blk, Boolean is disabled){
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
			local String is d: scratchDefName(plan: plan, inst: inst);
			if { d != '' && !plan:ssaRegs:has(key: d) && plan:useCounts:get(key: d, default: 0) >= 1 } then {
				defIdx:set(key: d, value: ii);
			}
			scanScratchUses(inst: inst, ii: ii, defIdx: defIdx, localUses: localUses, lastUse: lastUse, disq: disq);
		}
		local [Int] is rawPool: [X64Encoder:R8, X64Encoder:R9, X64Encoder:R11];
		local [Int] is pool: [];
		local Array of Int is regEnd: Array();
		times rawPool:length() { (Int is ri)
			local Int is r: rawPool:get(index: ri);
			if { !plan:leafScratchReserved:has(key: "{{r}}") } then {
				pool:push(item: r);
				regEnd:add(item: -1);
			}
		}
		if { pool:length() == 0 } then { return result; }
		times n { (Int is ii)
			local String is d: scratchDefName(plan: plan, inst: blk:insts:get(index: ii));
			local Int is lu: localUses:get(key: d, default: 0);
			local Int is endAt: lastUse:get(key: d, default: -1);
			local Boolean is eligible: d != '' && defIdx:has(key: d) && !disq:has(key: d)
				&& lu > 0 && lu == plan:useCounts:get(key: d, default: 0) && endAt > ii;
			if { eligible && canUseScratchInterval(blk: blk, callFlags: callFlags, defAt: ii, endAt: endAt) } then {
				local Int is picked: pickFreePoolReg(regEnd: regEnd, ii: ii);
				if { picked >= 0 } then {
					result:set(key: d, value: pool:get(index: picked));
					regEnd:set(index: picked, item: endAt);
				}
			}
		}
		return result;
	}

	local Function is analyzeEntrySkipZeroInit(IrFunction is fn, NativeFnPlan is plan){
		if { fn:blocks:length() == 0 } then { return; }
		local IrBlock is entry: fn:blocks:get(index: 0);
		local Map of Boolean is seenLoad: Map();
		times entry:insts:length() { (Int is ii)
			match entry:insts:get(index: ii) when [
				IrInst:Load: local Function(String is _d, String is slot, IrType is _ty){
					seenLoad:set(key: slot, value: true);
				},
				IrInst:Store: local Function(String is slot, String is _v, IrType is _ty){
					if { plan:scalarAllocas:has(key: slot) && !plan:addrTaken:has(key: slot) && !seenLoad:has(key: slot) } then {
						plan:skipZeroInit:set(key: slot, value: true);
					}
				},
				else: {}
			]
		}
	}

	local Function is allocateLeafXmmRegs(
		IrFunction is fn,
		NativeFnPlan is plan,
		Map of Int is weightedUses,
		Map of Boolean is f64AllocaCands,
		Map of Boolean is nonF64Slots
	){
		local Int is fpParamCount: 0;
		times fn:params:length() { (Int is pi)
			if { isFloat(ty: fn:params:get(index: pi):ty) } then { fpParamCount++; }
		}
		# Use XMM8..XMM15 first (never overlap incoming FP params XMM0..XMM7), then XMM2..XMM7 above fpParamCount.
		local Array of Int is pool: Array([
			X64Encoder:XMM8, X64Encoder:XMM9, X64Encoder:XMM10, X64Encoder:XMM11,
			X64Encoder:XMM12, X64Encoder:XMM13, X64Encoder:XMM14, X64Encoder:XMM15
		]);
		local Int is r: if({ fpParamCount > 2 }, { fpParamCount }, { 2 });
		while { r <= 7 } {
			pool:add(item: r);
			r++;
		}
		local Array of String is cands: Array();
		local Map of Boolean is added: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Alloca: local Function(String is slot, IrType is _ty){
						local Boolean is ok: f64AllocaCands:has(key: slot)
							&& !nonF64Slots:has(key: slot)
							&& !plan:addrTaken:has(key: slot)
							&& !added:has(key: slot)
							&& plan:useCounts:get(key: slot, default: 0) >= 2;
						if { ok } then {
							added:set(key: slot, value: true);
							cands:add(item: slot);
						}
					},
					IrInst:BinOp: local Function(String is dst, String is _op, String is _l, String is _r, IrType is ty){
						if { ty == IrType:F64 && dst != '' && !added:has(key: dst) && plan:useCounts:get(key: dst, default: 0) >= 2 } then {
							added:set(key: dst, value: true);
							cands:add(item: dst);
						}
					},
					IrInst:UnaryOp: local Function(String is dst, String is _op, String is _v, IrType is ty){
						if { ty == IrType:F64 && dst != '' && !added:has(key: dst) && plan:useCounts:get(key: dst, default: 0) >= 2 } then {
							added:set(key: dst, value: true);
							cands:add(item: dst);
						}
					},
					IrInst:IrCast: local Function(String is dst, String is _v, IrType is _f, IrType is toType){
						if { toType == IrType:F64 && dst != '' && !added:has(key: dst) && plan:useCounts:get(key: dst, default: 0) >= 2 } then {
							added:set(key: dst, value: true);
							cands:add(item: dst);
						}
					},
					IrInst:IrCastU: local Function(String is dst, String is _v, IrType is _f, IrType is toType){
						if { toType == IrType:F64 && dst != '' && !added:has(key: dst) && plan:useCounts:get(key: dst, default: 0) >= 2 } then {
							added:set(key: dst, value: true);
							cands:add(item: dst);
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						if { ty == IrType:F64 && !f64AllocaCands:has(key: slot) && dst != '' && !added:has(key: dst) && plan:useCounts:get(key: dst, default: 0) >= 2 } then {
							added:set(key: dst, value: true);
							cands:add(item: dst);
						}
					},
					else: {}
				]
			}
		}
		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			if { p:ty == IrType:F64 && !added:has(key: p:name) && plan:useCounts:get(key: p:name, default: 0) >= 2 } then {
				added:set(key: p:name, value: true);
				cands:add(item: p:name);
			}
		}
		local Array of Boolean is picked: Array();
		times cands:length() { picked:add(item: false); }
		times pool:length() { (Int is ri)
			local Int is bestIdx: -1;
			local Int is bestScore: 1;
			times cands:length() { (Int is ci)
				if { !picked:get(index: ci, default: false) } then {
					local Int is sc: weightedUses:get(key: cands:get(index: ci, default: ''), default: 0);
					if { sc > bestScore } then {
						bestScore: sc;
						bestIdx: ci;
					}
				}
			}
			if { bestIdx >= 0 } then {
				picked:set(index: bestIdx, item: true);
				plan:xmmRegs:set(key: cands:get(index: bestIdx, default: ''), value: pool:get(index: ri, default: X64Encoder:XMM8));
			}
		}
	}

	local Function is collectLoopBackEdges(IrFunction is fn, Array of Int is loopHdrs, Array of Int is loopTails){
		local Map of Int is blkIdx: Map();
		times fn:blocks:length() { (Int is bi)
			blkIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
		}
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Br: local Function(String is target){
						local Int is ti: blkIdx:get(key: target, default: -1);
						if { ti >= 0 && ti <= bi } then {
							loopHdrs:add(item: ti);
							loopTails:add(item: bi);
						}
					},
					IrInst:CondBr: local Function(String is _c, String is thenLabel, String is elseLabel){
						local Int is ti: blkIdx:get(key: thenLabel, default: -1);
						if { ti >= 0 && ti <= bi } then {
							loopHdrs:add(item: ti);
							loopTails:add(item: bi);
						}
						local Int is ei: blkIdx:get(key: elseLabel, default: -1);
						if { ei >= 0 && ei <= bi } then {
							loopHdrs:add(item: ei);
							loopTails:add(item: bi);
						}
					},
					else: {}
				]
			}
		}
	}

	local Function of Boolean is regIntervalFree(Array of Int is starts, Array of Int is ends, Int is s, Int is e){
		times starts:length() { (Int is i)
			local Int is rs: starts:get(index: i, default: 0);
			local Int is re: ends:get(index: i, default: 0);
			if { !(e < rs || re < s) } then { return false; }
		}
		return true;
	}

	local Function is assignGpRegisters(
		IrFunction is fn,
		NativeFnPlan is plan,
		Map of Int is weightedUses,
		Map of Int is lastUseBlk,
		Array of String is candNames,
		Array of Int is candKinds,
		Array of Int is candDefBlks
	){
		local Array of Int is loopHdrs: Array();
		local Array of Int is loopTails: Array();
		collectLoopBackEdges(fn: fn, loopHdrs: loopHdrs, loopTails: loopTails);

		local Int is gpParams: 0;
		times fn:params:length() { (Int is pi)
			if { !isFloat(ty: fn:params:get(index: pi):ty) } then { gpParams++; }
		}
		local Array of Int is pool: Array();
		local Array of Boolean is isVolatile: Array();
		if { plan:isLeaf } then {
			pool:add(item: X64Encoder:R11);
			isVolatile:add(item: true);
			if { gpParams < 6 } then {
				pool:add(item: X64Encoder:R9);
				isVolatile:add(item: true);
			}
			if { gpParams < 5 } then {
				pool:add(item: X64Encoder:R8);
				isVolatile:add(item: true);
			}
		}
		local [Int] is savedPool: [X64Encoder:RBX, X64Encoder:R12, X64Encoder:R13, X64Encoder:R14, X64Encoder:R15];
		times savedPool:length() { (Int is si)
			pool:add(item: savedPool:get(index: si));
			isVolatile:add(item: false);
		}

		local [Array of Int] is regStarts: [];
		local [Array of Int] is regEnds: [];
		local Map of Boolean is addedUsedReg: Map();
		times pool:length() { (Int is _ri)
			regStarts:push(item: Array());
			regEnds:push(item: Array());
		}

		local Int is nCands: candNames:length();
		local Array of Boolean is visited: Array();
		times nCands { visited:add(item: false); }

		times nCands { (Int is _step)
			local Int is bestIdx: -1;
			local Int is bestScore: 1;
			times nCands { (Int is ci)
				if { !visited:get(index: ci, default: false) } then {
					local Int is sc: weightedUses:get(key: candNames:get(index: ci, default: ''), default: 0);
					if { sc > bestScore } then {
						bestScore: sc;
						bestIdx: ci;
					}
				}
			}
			if { bestIdx < 0 } then { return; }
			visited:set(index: bestIdx, item: true);
			local String is nm: candNames:get(index: bestIdx, default: '');
			local Int is kind: candKinds:get(index: bestIdx, default: 0);
			local Int is s: candDefBlks:get(index: bestIdx, default: 0);
			local Int is e: lastUseBlk:get(key: nm, default: s);
			if { e < s } then { e: s; }
			local Boolean is changed: true;
			while { changed } {
				changed: false;
				times loopHdrs:length() { (Int is li)
					local Int is h: loopHdrs:get(index: li, default: 0);
					local Int is t: loopTails:get(index: li, default: 0);
					if { s <= t && e >= h } then {
						if { h < s } then { s: h; changed: true; }
						if { t > e } then { e: t; changed: true; }
					}
				}
			}
			local Int is pickedRegIdx: -1;
			times pool:length() { (Int is ri)
				if { pickedRegIdx < 0 && regIntervalFree(starts: regStarts:get(index: ri), ends: regEnds:get(index: ri), s: s, e: e) } then {
					pickedRegIdx: ri;
				}
			}
			if { pickedRegIdx >= 0 } then {
				regStarts:get(index: pickedRegIdx):add(item: s);
				regEnds:get(index: pickedRegIdx):add(item: e);
				local Int is reg: pool:get(index: pickedRegIdx, default: X64Encoder:RBX);
				if { isVolatile:get(index: pickedRegIdx, default: false) } then {
					plan:leafScratchReserved:set(key: "{{reg}}", value: true);
				} else if { !addedUsedReg:has(key: "{{reg}}") } then {
					addedUsedReg:set(key: "{{reg}}", value: true);
					plan:usedRegs:add(item: reg);
				}
				if { kind == 1 } then {
					plan:allocaRegs:set(key: nm, value: reg);
				} else if { kind == 2 } then {
					plan:ssaRegs:set(key: nm, value: reg);
				} else {
					plan:paramRegs:set(key: nm, value: reg);
				}
			}
		}
	}

	local Function is propagateLazyBaseLiveness(Map of String is fieldBaseOf, Map of Int is lastUseBlk){
		local Array of String is fKeys: fieldBaseOf:keys();
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			times fKeys:length() { (Int is fi)
				local String is dst: fKeys:get(index: fi, default: '');
				local String is base: fieldBaseOf:get(key: dst, default: '');
				local Int is dEnd: lastUseBlk:get(key: dst, default: -1);
				if { dEnd > lastUseBlk:get(key: base, default: -1) } then {
					lastUseBlk:set(key: base, value: dEnd);
					changed: true;
				}
			}
		}
	}

	## Analyzes [fn] and assigns loop-weighted GP registers (interval-reused `RBX`, `R12`..`R15`
	## plus zero-save `R11`/`R9`/`R8` for leaf functions) and leaf `XMM2`..`XMM15` registers in [plan].
	Function is analyze(IrFunction is fn, NativeFnPlan is plan, Boolean is disabled){
		plan:allocaRegs: Map();
		plan:paramRegs: Map();
		plan:ssaRegs: Map();
		plan:xmmRegs: Map();
		plan:usedRegs: Array();
		plan:leafScratchReserved: Map();
		plan:useCounts: Map();
		plan:addrTaken: Map();
		plan:scalarAllocas: Map();
		plan:skipZeroInit: Map();

		local Map of Int is weightedUses: Map();
		local Map of Int is lastUseBlk: Map();
		local Map of String is fieldBaseOf: Map();
		local Map of Boolean is allocaCands: Map();
		local Map of Boolean is floatSlots: Map();
		local Map of Boolean is f64AllocaCands: Map();
		local Map of Boolean is nonF64Slots: Map();
		local Array of String is candNames: Array();
		local Array of Int is candKinds: Array(); # 0=param, 1=alloca, 2=ssa
		local Array of Int is candDefBlks: Array();

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is depth: plan:blockLoopDepths:get(index: bi, default: 0);
			local Boolean is cold: plan:blockIsCold:get(index: bi, default: false);
			local Int is weight: if({ cold }, { 1 }, { 1 << (depth * 3) });
			times blk:insts:length() { (Int is ii)
				scanInst(
					plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk, fieldBaseOf: fieldBaseOf,
					bi: bi, weight: weight, inst: blk:insts:get(index: ii), allocaCands: allocaCands,
					floatSlots: floatSlots, f64AllocaCands: f64AllocaCands, nonF64Slots: nonF64Slots
				);
			}
		}
		if { disabled } then { return; }

		propagateLazyBaseLiveness(fieldBaseOf: fieldBaseOf, lastUseBlk: lastUseBlk);

		analyzeEntrySkipZeroInit(fn: fn, plan: plan);
		collectCandidates(
			fn: fn, plan: plan, allocaCands: allocaCands, floatSlots: floatSlots,
			f64AllocaCands: f64AllocaCands, nonF64Slots: nonF64Slots,
			candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks
		);
		assignGpRegisters(
			fn: fn, plan: plan, weightedUses: weightedUses, lastUseBlk: lastUseBlk,
			candNames: candNames, candKinds: candKinds, candDefBlks: candDefBlks
		);

		if { plan:isLeaf } then {
			allocateLeafXmmRegs(
				fn: fn, plan: plan, weightedUses: weightedUses,
				f64AllocaCands: f64AllocaCands, nonF64Slots: nonF64Slots
			);
		}
	}
}
