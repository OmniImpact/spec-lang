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
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope]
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

	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		runParallelFunctions(mod: mod, scope: scope, threads: threads);
	}

	replace Function is runOnFunction(IrFunction is fn){
		elideRedundantAddrRetain(fn: fn);
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			peepholeBlock(blk: blk);
		}
	}

	## Cancels redundant `retain_addr(slot); claim_pool_addr(slot); Br(B2)` when
	## `B2` immediately converts `slot` via `addr_to_obj` and executes the return
	## retain/release/claim sequence (`Retain(rv); pool_release_to; claim_pool(rv); Ret(rv)`).
	local Function is elideRedundantAddrRetain(IrFunction is fn){
		local Map of Int is blkIdx: Map();
		times fn:blocks:length() { (Int is bi)
			blkIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
		}

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is n: blk:insts:length();
			if { n == 5 } then {
				local String is slot1: match(on: blk:insts:get(index: 0), when: [
					IrInst:Load: local Function of String(String is _d, String is slot, IrType is ty){
						if { ty == IrType:I64 } then { return slot; }
						return '';
					},
					else: { return ''; }
				]);
				local String is a1: match(on: blk:insts:get(index: 0), when: [
					IrInst:Load: local Function of String(String is dst, String is _s, IrType is _t){ return dst; },
					else: { return ''; }
				]);
				local Boolean is isRetAddr: match(on: blk:insts:get(index: 1), when: [
					IrInst:IrCall: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is args
					){
						return callee == RuntimeSymbols:MEM_RETAIN_ADDR && args:length() == 1 && args:get(index: 0, default: '') == a1;
					},
					else: { return false; }
				]);
				local String is slot2: match(on: blk:insts:get(index: 2), when: [
					IrInst:Load: local Function of String(String is _d, String is slot, IrType is ty){
						if { ty == IrType:I64 } then { return slot; }
						return '';
					},
					else: { return ''; }
				]);
				local String is a2: match(on: blk:insts:get(index: 2), when: [
					IrInst:Load: local Function of String(String is dst, String is _s, IrType is _t){ return dst; },
					else: { return ''; }
				]);
				local Boolean is isClaimAddr: match(on: blk:insts:get(index: 3), when: [
					IrInst:IrCall: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is args
					){
						return callee == RuntimeSymbols:MEM_CLAIM_POOL_ADDR && args:length() == 1 && args:get(index: 0, default: '') == a2;
					},
					else: { return false; }
				]);
				local String is targetLbl: match(on: blk:insts:get(index: 4), when: [
					IrInst:Br: local Function of String(String is target){ return target; },
					else: { return ''; }
				]);

				if { slot1 != '' && slot1 == slot2 && isRetAddr && isClaimAddr && targetLbl != '' && blkIdx:has(key: targetLbl) } then {
					local IrBlock is succ: fn:blocks:get(index: blkIdx:get(key: targetLbl, default: 0));
					if { succRetainsAndReturnsSlot(blk: succ, slot: slot1) } then {
						local [IrInst] is kept: [blk:insts:get(index: 4)];
						local [Int] is keptL: [blk:instLines:get(index: 4)];
						local [Int] is keptC: [blk:instCols:get(index: 4)];
						blk:insts: kept;
						blk:instLines: keptL;
						blk:instCols: keptC;
					}
				}
			}
		}
	}

	local Function of Boolean is succRetainsAndReturnsSlot(IrBlock is blk, String is slot){
		if { blk:insts:length() < 6 } then { return false; }
		local String is a3: match(on: blk:insts:get(index: 0), when: [
			IrInst:Load: local Function of String(String is dst, String is s, IrType is ty){
				if { s == slot && ty == IrType:I64 } then { return dst; }
				return '';
			},
			else: { return ''; }
		]);
		if { a3 == '' } then { return false; }
		local String is rv: match(on: blk:insts:get(index: 1), when: [
			IrInst:IrCall: local Function of String(
				String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is _at, [String] is args
			){
				if { hasDst && retType == IrType:Ptr && callee == RuntimeSymbols:MEM_ADDR_TO_OBJ && args:length() == 1 && args:get(index: 0, default: '') == a3 } then {
					return dst;
				}
				return '';
			},
			else: { return ''; }
		]);
		if { rv == '' } then { return false; }
		local Boolean is okRetain: match(on: blk:insts:get(index: 2), when: [
			IrInst:Retain: local Function of Boolean(String is val){ return val == rv; },
			else: { return false; }
		]);
		local Boolean is okRel: match(on: blk:insts:get(index: 3), when: [
			IrInst:IrCall: local Function of Boolean(
				String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
			){
				return RuntimeSymbols:isPoolRelease(callee: callee);
			},
			else: { return false; }
		]);
		local Boolean is okClaim: claimPoolArg(inst: blk:insts:get(index: 4)) == rv;
		local Boolean is okRet: match(on: blk:insts:get(index: 5), when: [
			IrInst:Ret: local Function of Boolean(Boolean is hasVal, String is val, IrType is ty){
				return hasVal && ty == IrType:Ptr && val == rv;
			},
			else: { return false; }
		]);
		return okRetain && okRel && okClaim && okRet;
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
