#! Package base:compiler:opt
#! Block-local ARC Retain/Release peephole pass over IrModule.
##
## 1. Tracks known-null registers and Alloca slots within each basic block and
##    eliminates Retain/Release on known-null values.
## 2. Cancels redundant Retain(x) / Release(x) pairs on the same register within
##    a basic block when no intervening instruction can observe or drop x.

Class of SpecOptimizer is ArcPeepholePass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', Map]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'arc-peephole';
	}

	replace Function of Int is order(){
		return 18;
	}

	replace Function is runOnFunction(IrFunction is fn){
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			peepholeBlock(blk: blk);
		}
	}

	local Function of Boolean is isPureForArc(IrInst is inst){
		return match(on: inst, when: [
			IrInst:ConstInt: { return true; },
			IrInst:ConstFloat: { return true; },
			IrInst:ConstBool: { return true; },
			IrInst:ConstString: { return true; },
			IrInst:Alloca: { return true; },
			IrInst:Load: { return true; },
			IrInst:BinOp: { return true; },
			IrInst:UnaryOp: { return true; },
			IrInst:Cmp: { return true; },
			IrInst:GlobalAddr: { return true; },
			IrInst:FieldPtr: { return true; },
			IrInst:PtrElem: { return true; },
			IrInst:IrCast: { return true; },
			else: { return false; }
		]);
	}

	local Function is tryCancelRetainAt(IrBlock is blk, [Boolean] is drop, Int is startIdx, String is retVal){
		local Int is n: blk:insts:length();
		local Int is j: startIdx + 1;
		while { j < n } {
			if { !drop:get(index: j) } then {
				local IrInst is jInst: blk:insts:get(index: j);
				local String is relVal: match(on: jInst, when: [
					IrInst:Release: local Function of String(String is val){ return val; },
					else: { return ''; }
				]);
				if { relVal == retVal } then {
					drop:set(index: startIdx, item: true);
					drop:set(index: j, item: true);
					return;
				}
				if { !isPureForArc(inst: jInst) } then { return; }
			}
			j++;
		}
	}

	local Function is cancelRetainReleasePairs(IrBlock is blk, [Boolean] is drop){
		local Int is n: blk:insts:length();
		local Int is i: 0;
		while { i < n } {
			if { !drop:get(index: i) } then {
				local String is retVal: match(on: blk:insts:get(index: i), when: [
					IrInst:Retain: local Function of String(String is val){ return val; },
					else: { return ''; }
				]);
				if { retVal != '' } then {
					tryCancelRetainAt(blk: blk, drop: drop, startIdx: i, retVal: retVal);
				}
			}
			i++;
		}
	}

	local Function of String is claimPoolArg(IrInst is inst){
		return match(on: inst, when: [
			IrInst:IrCall: local Function of String(
				String is _dst, Boolean is _hasDst, IrType is _retType, String is callee, [IrType] is _argTypes, [String] is args
			){
				if { callee == RuntimeSymbols:CLAIM_POOL && args:length() == 1 } then { return args:get(index: 0, default: ''); }
				return '';
			},
			else: { return ''; }
		]);
	}

	local Function is elideRedundantClaimPool(IrBlock is blk, [Boolean] is drop){
		local Int is n: blk:insts:length();
		local Int is i: 0;
		while { i + 3 < n } {
			if { !drop:get(index: i) && !drop:get(index: i + 1) && !drop:get(index: i + 2) && !drop:get(index: i + 3) } then {
				local String is c1: claimPoolArg(inst: blk:insts:get(index: i));
				local String is r1: match(on: blk:insts:get(index: i + 1), when: [
					IrInst:Retain: local Function of String(String is val){ return val; },
					else: { return ''; }
				]);
				local Boolean is isRel: match(on: blk:insts:get(index: i + 2), when: [
					IrInst:IrCall: local Function of Boolean(
						String is _dst, Boolean is _hasDst, IrType is _retType, String is callee, [IrType] is _argTypes, [String] is _args
					){
						return RuntimeSymbols:isPoolRelease(callee: callee);
					},
					else: { return false; }
				]);
				if { c1 != '' && r1 == c1 && isRel && claimPoolArg(inst: blk:insts:get(index: i + 3)) == c1 } then {
					drop:set(index: i, item: true);
					drop:set(index: i + 1, item: true);
				}
			}
			i++;
		}
	}

	local Function is peepholeBlock(IrBlock is blk){
		local Int is n: blk:insts:length();
		if { n == 0 } then { return; }

		local Map of Boolean is nullRegs: Map();
		local Map of Boolean is nullSlots: Map();
		nullRegs:set(key: 'null', value: true);

		local [Boolean] is drop: [];
		times n { (Int is di)
			drop:push(item: false);
		}
		local Int is i: 0;

		# Pass 1: Eliminate Retain/Release on known-null registers.
		i: 0;
		while { i < n } {
			local IrInst is inst: blk:insts:get(index: i);
			match inst when [
				IrInst:Store: local Function(String is slot, String is val, IrType is ty){
					if { nullRegs:has(key: val) } then {
						nullSlots:set(key: slot, value: true);
					} else {
						nullSlots:set(key: slot, value: false);
					}
				},
				IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
					if { nullSlots:get(key: slot, default: false) } then {
						nullRegs:set(key: dst, value: true);
					}
				},
				IrInst:Retain: local Function(String is val){
					if { nullRegs:has(key: val) } then {
						drop:set(index: i, item: true);
					}
				},
				IrInst:Release: local Function(String is val){
					if { nullRegs:has(key: val) } then {
						drop:set(index: i, item: true);
					}
				},
				else: { }
			]
			i++;
		}

		# Pass 2: Cancel local Retain(x) ... Release(x) separated only by pure ops.
		cancelRetainReleasePairs(blk: blk, drop: drop);

		# Pass 3: Elide claim_pool(x); Retain(x); pool_release_to(f); claim_pool(x) -> pool_release_to(f); claim_pool(x).
		elideRedundantClaimPool(blk: blk, drop: drop);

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
