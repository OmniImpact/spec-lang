#! Package base:plugin:specnative
#! Identifies leaf functions that require zero stack slots and zero callee-saved
#! registers so [SpecNativeLowerer] can omit the frame pointer prologue/epilogue.

Class of INativePass is NativeLeafFramePass{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrParam, IrType]],
		['base', 'plugin', 'specnative', [INativePass, NativeFnPlan, X64Encoder, X64RegAlloc]],
		['base', 'struct', [Array, Map]]
	];

	replace Function of String is name(){
		return 'native-leaf-frame';
	}

	replace Function of Int is order(){
		return 40;
	}

	local Function of Boolean is hasReg(
		NativeFnPlan is plan,
		Map of Int is blkScratch,
		Map of Int is blkXmmScratch,
		String is name
	){
		if { name == '' } then { return false; }
		return plan:ssaRegs:has(key: name)
			|| blkScratch:has(key: name)
			|| blkXmmScratch:has(key: name)
			|| (plan:xmmRegs:has(key: name) && !plan:scalarAllocas:has(key: name));
	}

	local Function of Boolean is isInstSlotFree(
		NativeFnPlan is plan,
		Map of Int is blkScratch,
		Map of Int is blkXmmScratch,
		IrBlock is blk,
		Int is ii
	){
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
				return hasReg(plan: plan, blkScratch: blkScratch, blkXmmScratch: blkXmmScratch, name: dst);
			},
			IrInst:BinOp: local Function of Boolean(String is dst, String is _op, String is _l, String is _r, IrType is _ty){
				return hasReg(plan: plan, blkScratch: blkScratch, blkXmmScratch: blkXmmScratch, name: dst);
			},
			IrInst:UnaryOp: local Function of Boolean(String is dst, String is _op, String is _v, IrType is _ty){
				return hasReg(plan: plan, blkScratch: blkScratch, blkXmmScratch: blkXmmScratch, name: dst);
			},
			IrInst:IrCast: local Function of Boolean(String is dst, String is _v, IrType is _ft, IrType is _tt){
				return hasReg(plan: plan, blkScratch: blkScratch, blkXmmScratch: blkXmmScratch, name: dst);
			},
			IrInst:IrCastU: local Function of Boolean(String is dst, String is _v, IrType is _ft, IrType is _tt){
				return hasReg(plan: plan, blkScratch: blkScratch, blkXmmScratch: blkXmmScratch, name: dst);
			},
			IrInst:Cmp: local Function of Boolean(String is dst, String is _op, String is _l, String is _r, IrType is ty){
				if { hasReg(plan: plan, blkScratch: blkScratch, blkXmmScratch: blkXmmScratch, name: dst) } then { return true; }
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

	## Checks if all blocks in [fn] are slot-free under [plan], using intra-block scratch allocation.
	local Function of Boolean is allBlocksSlotFree(IrFunction is fn, NativeFnPlan is plan){
		local X64RegAlloc is regAlloc: ();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Map of Int is blkScratch: regAlloc:allocateBlockScratch(plan: plan, blk: blk, disabled: false);
			local Map of Int is blkXmmScratch: regAlloc:allocateBlockXmmScratch(plan: plan, blk: blk, disabled: false);
			times blk:insts:length() { (Int is ii)
				if { !isInstSlotFree(plan: plan, blkScratch: blkScratch, blkXmmScratch: blkXmmScratch, blk: blk, ii: ii) } then {
					return false;
				}
			}
		}
		return true;
	}

	replace Function is runOnFunction(IrFunction is fn, NativeFnPlan is plan, Boolean is debugMode){
		plan:isFramelessLeaf: false;
		if { debugMode || !plan:isLeaf || plan:hasAnyCall } then {
			return;
		}
		local Boolean is singleBlock: fn:blocks:length() == 1;
		local Boolean is canRemapGpParams: singleBlock
			&& plan:ssaRegs:length() == 0
			&& plan:allocaRegs:length() == 0;
		if { plan:usedRegs:length() > 0 && !canRemapGpParams } then {
			return;
		}

		local [Int] is abiGp: [X64Encoder:RDI, X64Encoder:RSI];
		local Map of Int is remapParams: Map();
		local Int is gpCount: 0;
		local Int is fpCount: 0;
		local Boolean is ok: true;
		local Boolean is didRemap: false;
		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			local Boolean is used: plan:useCounts:get(key: p:name, default: 0) > 0;
			if { p:ty == IrType:F64 || p:ty == IrType:F32 } then {
				fpCount++;
				if { fpCount > 8 || (used && !plan:xmmRegs:has(key: p:name)) } then {
					ok: false;
				}
			} else {
				if { gpCount >= 6 } then {
					ok: false;
				} else if { canRemapGpParams && gpCount < 2 } then {
					if { used } then {
						remapParams:set(key: p:name, value: abiGp:get(index: gpCount));
						didRemap: true;
					}
				} else if { used && !plan:paramRegs:has(key: p:name) } then {
					ok: false;
				}
				gpCount++;
			}
		}
		if { !ok } then { return; }
		if { plan:usedRegs:length() > 0 && (!didRemap || gpCount > 2) } then { return; }
		if { !allBlocksSlotFree(fn: fn, plan: plan) } then { return; }

		if { didRemap } then {
			local Array of String is rKeys: remapParams:keys();
			times rKeys:length() { (Int is ri)
				local String is rk: rKeys:get(index: ri, default: '');
				plan:paramRegs:set(key: rk, value: remapParams:get(key: rk, default: X64Encoder:RDI));
			}
			plan:usedRegs: Array();
		}
		plan:isFramelessLeaf: true;
	}
}
