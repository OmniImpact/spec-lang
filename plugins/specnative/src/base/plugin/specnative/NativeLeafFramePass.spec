#! Package base:plugin:specnative
#! Identifies leaf functions that require zero stack slots and zero callee-saved
#! registers so [SpecNativeLowerer] can omit the frame pointer prologue/epilogue.

Class of INativePass is NativeLeafFramePass{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrParam, IrType]],
		['base', 'plugin', 'specnative', [INativePass, NativeFnPlan]]
	];

	replace Function of String is name(){
		return 'native-leaf-frame';
	}

	replace Function of Int is order(){
		return 40;
	}

	local Function of Boolean is hasReg(NativeFnPlan is plan, String is name){
		if { name == '' } then { return false; }
		return plan:ssaRegs:has(key: name)
			|| (plan:xmmRegs:has(key: name) && !plan:scalarAllocas:has(key: name));
	}

	local Function of Boolean is isInstSlotFree(NativeFnPlan is plan, IrBlock is blk, Int is ii){
		local IrInst is inst: blk:insts:get(index: ii);
		return match inst when [
			IrInst:ConstInt: { true },
			IrInst:ConstIntTy: { true },
			IrInst:ConstBool: { true },
			IrInst:ConstFloat: { true },
			IrInst:Br: { true },
			IrInst:CondBr: { true },
			IrInst:Ret: { true },
			IrInst:FieldPtr: { true },
			IrInst:PtrElem: { true },
			IrInst:Alloca: local Function of Boolean(String is slot, IrType is _ty){
				return plan:allocaRegs:has(key: slot) || plan:xmmRegs:has(key: slot);
			},
			IrInst:Store: local Function of Boolean(String is _slot, String is _val, IrType is _ty){
				return true;
			},
			IrInst:Load: local Function of Boolean(String is dst, String is _slot, IrType is _ty){
				return hasReg(plan: plan, name: dst);
			},
			IrInst:BinOp: local Function of Boolean(String is dst, String is _op, String is _l, String is _r, IrType is _ty){
				return hasReg(plan: plan, name: dst);
			},
			IrInst:UnaryOp: local Function of Boolean(String is dst, String is _op, String is _v, IrType is _ty){
				return hasReg(plan: plan, name: dst);
			},
			IrInst:Cmp: local Function of Boolean(String is dst, String is _op, String is _l, String is _r, IrType is ty){
				if { hasReg(plan: plan, name: dst) } then { return true; }
				if { ty == IrType:F64 || ty == IrType:F32 } then { return false; }
				if { ii + 1 != blk:insts:length() - 1 || plan:useCounts:get(key: dst, default: 0) != 1 } then { return false; }
				return match blk:insts:get(index: ii + 1) when [
					IrInst:CondBr: local Function of Boolean(String is cond, String is _t, String is _e){
						return cond == dst;
					},
					else: { false }
				];
			},
			else: { false }
		];
	}

	replace Function is runOnFunction(IrFunction is fn, NativeFnPlan is plan, Boolean is debugMode){
		plan:isFramelessLeaf: false;
		if { debugMode || !plan:isLeaf || plan:usedRegs:length() > 0 } then {
			return;
		}
		local Int is gpCount: 0;
		local Int is fpCount: 0;
		local Boolean is ok: true;
		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			if { p:ty == IrType:F64 || p:ty == IrType:F32 } then {
				fpCount++;
				if { fpCount > 8 || (plan:useCounts:get(key: p:name, default: 0) > 0 && !plan:xmmRegs:has(key: p:name)) } then {
					ok: false;
				}
			} else {
				gpCount++;
				if { gpCount > 6 || (plan:useCounts:get(key: p:name, default: 0) > 0 && !plan:paramRegs:has(key: p:name)) } then {
					ok: false;
				}
			}
		}
		if { !ok } then { return; }
		times fn:blocks:length() { (Int is bi)
			if { ok } then {
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					if { ok && !isInstSlotFree(plan: plan, blk: blk, ii: ii) } then {
						ok: false;
					}
				}
			}
		}
		plan:isFramelessLeaf: ok;
	}
}
