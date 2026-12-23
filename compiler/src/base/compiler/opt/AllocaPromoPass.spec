#! Package base:compiler:opt
#! Promotes non-escaping single-store entry-block allocas and single-block
#! local allocas directly to SSA registers before LLVM IR emission.
#! Under `--debug`, slots with `IrDebugVar` metadata (`@llvm.dbg.declare`) are
#! preserved so GDB / `spec-gdb.py` can still inspect user locals and params.

Class of SpecOptimizer is AllocaPromoPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType]],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope]
	];

	Boolean is preserveDebugVars: false;

	replace Function is init(Boolean is preserveDebugVars: false){
		:preserveDebugVars: preserveDebugVars;
	}

	replace Function of String is name(){
		return 'alloca-promo';
	}

	replace Function of Int is order(){
		return 36;
	}

	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		runParallelFunctions(mod: mod, scope: scope, threads: threads);
	}

	local Function is markEscaped(String is reg, Map of IrType is allocTy, Map of Boolean is escaped){
		if { allocTy:has(key: reg) } then {
			escaped:set(key: reg, value: true);
		}
	}

	local Function is markEscapedList([String] is regs, Map of IrType is allocTy, Map of Boolean is escaped){
		times regs:length() { (Int is i)
			markEscaped(reg: regs:get(index: i), allocTy: allocTy, escaped: escaped);
		}
	}

	local Function of String is resolveSubst(String is reg, Map of String is subst){
		local String is cur: reg;
		local Int is hops: 0;
		while { subst:has(key: cur) && hops < 32 } {
			local String is next: subst:get(key: cur, default: cur);
			if { next == '' || next == cur } then { return cur; }
			cur: next;
			hops++;
		}
		return cur;
	}

	local Function of [String] is rewriteRegList([String] is regs, Map of String is subst){
		local [String] is out: [];
		times regs:length() { (Int is i)
			out:push(item: resolveSubst(reg: regs:get(index: i), subst: subst));
		}
		return out;
	}

	local Function of IrInst is rewriteInst(IrInst is inst, Map of String is subst){
		return match(on: inst, when: [
			IrInst:Load: local Function of IrInst(String is dst, String is slot, IrType is ty){
				return IrInst:Load(dst: dst, slot: resolveSubst(reg: slot, subst: subst), ty: ty);
			},
			IrInst:Store: local Function of IrInst(String is slot, String is val, IrType is ty){
				return IrInst:Store(slot: resolveSubst(reg: slot, subst: subst), val: resolveSubst(reg: val, subst: subst), ty: ty);
			},
			IrInst:BinOp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return IrInst:BinOp(dst: dst, op: op, lhs: resolveSubst(reg: lhs, subst: subst), rhs: resolveSubst(reg: rhs, subst: subst), ty: ty);
			},
			IrInst:UnaryOp: local Function of IrInst(String is dst, String is op, String is operand, IrType is ty){
				return IrInst:UnaryOp(dst: dst, op: op, operand: resolveSubst(reg: operand, subst: subst), ty: ty);
			},
			IrInst:Cmp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return IrInst:Cmp(dst: dst, op: op, lhs: resolveSubst(reg: lhs, subst: subst), rhs: resolveSubst(reg: rhs, subst: subst), ty: ty);
			},
			IrInst:IrCall: local Function of IrInst(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				return IrInst:IrCall(dst: dst, hasDst: hasDst, retType: retType, callee: callee, argTypes: argTypes, args: rewriteRegList(regs: args, subst: subst));
			},
			IrInst:IrCallVariadic: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is callee,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				return IrInst:IrCallVariadic(
					dst: dst, hasDst: hasDst, retType: retType, callee: callee,
					fixedTypes: fixedTypes, argTypes: argTypes, args: rewriteRegList(regs: args, subst: subst)
				);
			},
			IrInst:IndirectCall: local Function of IrInst(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				return IrInst:IndirectCall(
					dst: dst, hasDst: hasDst, retType: retType,
					fnPtr: resolveSubst(reg: fnPtr, subst: subst),
					argTypes: argTypes, args: rewriteRegList(regs: args, subst: subst)
				);
			},
			IrInst:IndirectCallVariadic: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				return IrInst:IndirectCallVariadic(
					dst: dst, hasDst: hasDst, retType: retType,
					fnPtr: resolveSubst(reg: fnPtr, subst: subst),
					fixedTypes: fixedTypes, argTypes: argTypes, args: rewriteRegList(regs: args, subst: subst)
				);
			},
			IrInst:IndirectCallAbi: local Function of IrInst(
				String is dst, Boolean is hasDst, String is retAbi, String is retOutPtr,
				String is fnPtr, [String] is argAbis, [String] is args
			){
				return IrInst:IndirectCallAbi(
					dst: dst, hasDst: hasDst, retAbi: retAbi,
					retOutPtr: if({ retOutPtr != '' }, { resolveSubst(reg: retOutPtr, subst: subst) }, { '' }),
					fnPtr: resolveSubst(reg: fnPtr, subst: subst),
					argAbis: argAbis, args: rewriteRegList(regs: args, subst: subst)
				);
			},
			IrInst:FieldPtr: local Function of IrInst(String is dst, String is objPtr, String is structName, Int is fieldIndex){
				return IrInst:FieldPtr(dst: dst, objPtr: resolveSubst(reg: objPtr, subst: subst), structName: structName, fieldIndex: fieldIndex);
			},
			IrInst:PtrElem: local Function of IrInst(String is dst, String is basePtr, Int is index){
				return IrInst:PtrElem(dst: dst, basePtr: resolveSubst(reg: basePtr, subst: subst), index: index);
			},
			IrInst:IrCast: local Function of IrInst(String is dst, String is val, IrType is fromType, IrType is toType){
				return IrInst:IrCast(dst: dst, val: resolveSubst(reg: val, subst: subst), fromType: fromType, toType: toType);
			},
			IrInst:IrCastU: local Function of IrInst(String is dst, String is val, IrType is fromType, IrType is toType){
				return IrInst:IrCastU(dst: dst, val: resolveSubst(reg: val, subst: subst), fromType: fromType, toType: toType);
			},
			IrInst:Retain: local Function of IrInst(String is val){
				return IrInst:Retain(val: resolveSubst(reg: val, subst: subst));
			},
			IrInst:Release: local Function of IrInst(String is val){
				return IrInst:Release(val: resolveSubst(reg: val, subst: subst));
			},
			IrInst:Ret: local Function of IrInst(Boolean is hasVal, String is val, IrType is ty){
				if { !hasVal } then { return inst; }
				return IrInst:Ret(hasVal: true, val: resolveSubst(reg: val, subst: subst), ty: ty);
			},
			IrInst:CondBr: local Function of IrInst(String is cond, String is thenLabel, String is elseLabel){
				return IrInst:CondBr(cond: resolveSubst(reg: cond, subst: subst), thenLabel: thenLabel, elseLabel: elseLabel);
			},
			else: { return inst; }
		]);
	}

	local Function is scanAllocaUses(
		IrFunction is fn,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Map of Int is storeCount,
		Map of Int is storeBlock,
		Map of Int is storeIdx,
		Map of String is singleStoreVal,
		Map of Int is loadCount,
		Map of Int is loadBlock,
		Map of Int is firstLoadIdx,
		Map of Int is entryFirstLoadIdx,
		Map of Int is firstStoreIdx
	){
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Load: local Function(String is _d, String is slot, IrType is ty){
						if { allocTy:has(key: slot) } then {
							if { allocTy:get(key: slot, default: IrType:Void) != ty } then {
								escaped:set(key: slot, value: true);
							} else {
								local Int is lc: loadCount:get(key: slot, default: 0) + 1;
								loadCount:set(key: slot, value: lc);
								if { bi == 0 && !entryFirstLoadIdx:has(key: slot) } then {
									entryFirstLoadIdx:set(key: slot, value: ii);
								}
								if { !loadBlock:has(key: slot) } then {
									loadBlock:set(key: slot, value: bi);
									firstLoadIdx:set(key: slot, value: ii);
								} else {
									if { loadBlock:get(key: slot, default: -2) != bi } then {
										loadBlock:set(key: slot, value: -2);
									}
								}
							}
						}
					},
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						markEscaped(reg: val, allocTy: allocTy, escaped: escaped);
						if { allocTy:has(key: slot) } then {
							if { allocTy:get(key: slot, default: IrType:Void) != ty } then {
								escaped:set(key: slot, value: true);
							} else {
								local Int is sc: storeCount:get(key: slot, default: 0) + 1;
								storeCount:set(key: slot, value: sc);
								if { sc == 1 } then {
									storeBlock:set(key: slot, value: bi);
									storeIdx:set(key: slot, value: ii);
									firstStoreIdx:set(key: slot, value: ii);
									singleStoreVal:set(key: slot, value: val);
								} else {
									if { storeBlock:get(key: slot, default: -2) != bi } then {
										storeBlock:set(key: slot, value: -2);
									}
								}
							}
						}
					},
					IrInst:BinOp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
						markEscaped(reg: lhs, allocTy: allocTy, escaped: escaped);
						markEscaped(reg: rhs, allocTy: allocTy, escaped: escaped);
					},
					IrInst:UnaryOp: local Function(String is _d, String is _op, String is operand, IrType is _ty){
						markEscaped(reg: operand, allocTy: allocTy, escaped: escaped);
					},
					IrInst:Cmp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
						markEscaped(reg: lhs, allocTy: allocTy, escaped: escaped);
						markEscaped(reg: rhs, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is _c, [IrType] is _at, [String] is args){
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IrCallVariadic: local Function(
						String is _d, Boolean is _hd, IrType is _rt, String is _c,
						[IrType] is _ft, [IrType] is _at, [String] is args
					){
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IndirectCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is fnPtr, [IrType] is _at, [String] is args){
						markEscaped(reg: fnPtr, allocTy: allocTy, escaped: escaped);
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IndirectCallVariadic: local Function(
						String is _d, Boolean is _hd, IrType is _rt, String is fnPtr,
						[IrType] is _ft, [IrType] is _at, [String] is args
					){
						markEscaped(reg: fnPtr, allocTy: allocTy, escaped: escaped);
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IndirectCallAbi: local Function(
						String is _d, Boolean is _hd, String is _ra, String is retOutPtr,
						String is fnPtr, [String] is _aa, [String] is args
					){
						if { retOutPtr != '' } then { markEscaped(reg: retOutPtr, allocTy: allocTy, escaped: escaped); }
						markEscaped(reg: fnPtr, allocTy: allocTy, escaped: escaped);
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:FieldPtr: local Function(String is _d, String is objPtr, String is _sn, Int is _fi){
						markEscaped(reg: objPtr, allocTy: allocTy, escaped: escaped);
					},
					IrInst:PtrElem: local Function(String is _d, String is basePtr, Int is _idx){
						markEscaped(reg: basePtr, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IrCast: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
						markEscaped(reg: val, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IrCastU: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
						markEscaped(reg: val, allocTy: allocTy, escaped: escaped);
					},
					IrInst:Retain: local Function(String is val){
						markEscaped(reg: val, allocTy: allocTy, escaped: escaped);
					},
					IrInst:Release: local Function(String is val){
						markEscaped(reg: val, allocTy: allocTy, escaped: escaped);
					},
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
						if { hasVal } then { markEscaped(reg: val, allocTy: allocTy, escaped: escaped); }
					},
					IrInst:CondBr: local Function(String is cond, String is _tl, String is _el){
						markEscaped(reg: cond, allocTy: allocTy, escaped: escaped);
					},
					else: { }
				]
			}
		}
	}

	replace Function is runOnFunction(IrFunction is fn){
		if { fn:isExternal || fn:blocks:length() == 0 } then { return; }

		local [String] is allocaOrder: [];
		local Map of IrType is allocTy: Map();
		local Map of Boolean is escaped: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Alloca: local Function(String is slot, IrType is ty){
						if { allocTy:has(key: slot) } then {
							escaped:set(key: slot, value: true);
						} else {
							allocTy:set(key: slot, value: ty);
							allocaOrder:push(item: slot);
						}
					},
					else: { }
				]
			}
		}
		if { allocaOrder:length() == 0 } then { return; }

		if { preserveDebugVars } then {
			times fn:debugVars:length() { (Int is di)
				escaped:set(key: fn:debugVars:get(index: di):slot, value: true);
			}
		}

		local Map of Int is storeCount: Map();
		local Map of Int is storeBlock: Map();
		local Map of Int is storeIdx: Map();
		local Map of String is singleStoreVal: Map();
		local Map of Int is loadCount: Map();
		local Map of Int is loadBlock: Map();
		local Map of Int is firstLoadIdx: Map();
		local Map of Int is entryFirstLoadIdx: Map();
		local Map of Int is firstStoreIdx: Map();

		scanAllocaUses(
			fn: fn, allocTy: allocTy, escaped: escaped,
			storeCount: storeCount, storeBlock: storeBlock, storeIdx: storeIdx,
			singleStoreVal: singleStoreVal, loadCount: loadCount, loadBlock: loadBlock,
			firstLoadIdx: firstLoadIdx, entryFirstLoadIdx: entryFirstLoadIdx, firstStoreIdx: firstStoreIdx
		);

		# Classify promotable allocas:
		#   entryPromo[slot] = true -> single store in entry block dominating all loads (or dead alloca)
		#   localPromo[slot] = blockIdx -> all stores and loads in one block, first store precedes first load
		local Map of Boolean is entryPromo: Map();
		local Map of Int is localPromo: Map();
		local Int is promoCount: 0;
		times allocaOrder:length() { (Int is ai)
			local String is slot: allocaOrder:get(index: ai);
			if { !escaped:has(key: slot) } then {
				local Int is sc: storeCount:get(key: slot, default: 0);
				local Int is lc: loadCount:get(key: slot, default: 0);
				if { sc == 0 && lc == 0 } then {
					entryPromo:set(key: slot, value: true);
					promoCount++;
				} else {
					local Int is sb: storeBlock:get(key: slot, default: -2);
					local Int is lb: loadBlock:get(key: slot, default: -1);
					if { sc == 1 && sb == 0 } then {
						local Int is efl: entryFirstLoadIdx:get(key: slot, default: -1);
						if { efl < 0 || efl >= storeIdx:get(key: slot, default: 0) } then {
							entryPromo:set(key: slot, value: true);
							promoCount++;
						}
					} else {
						if { sc >= 1 && sb >= 0 && (lc == 0 || (lb == sb && firstStoreIdx:get(key: slot, default: 0) < firstLoadIdx:get(key: slot, default: 0))) } then {
							localPromo:set(key: slot, value: sb);
							promoCount++;
						}
					}
				}
			}
		}
		if { promoCount == 0 } then { return; }
		applyPromotions(fn: fn, entryPromo: entryPromo, localPromo: localPromo);
	}

	local Function is applyPromotions(IrFunction is fn, Map of Boolean is entryPromo, Map of Int is localPromo){
		local Map of String is subst: Map();
		local Map of String is entryVals: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Map of String is blockVals: Map();
			local [IrInst] is nextInsts: [];
			local [Int] is nextLines: [];
			local [Int] is nextCols: [];
			local Int is nLines: blk:instLines:length();
			local Int is nCols: blk:instCols:length();

			times blk:insts:length() { (Int is ii)
				local IrInst is inst: blk:insts:get(index: ii);
				local Int is ln: if({ ii < nLines }, { blk:instLines:get(index: ii) }, { 0 });
				local Int is col: if({ ii < nCols }, { blk:instCols:get(index: ii) }, { 1 });
				local Boolean is drop: false;

				match inst when [
					IrInst:Alloca: local Function(String is slot, IrType is _ty){
						if { entryPromo:has(key: slot) || localPromo:has(key: slot) } then {
							drop: true;
						}
					},
					IrInst:Store: local Function(String is slot, String is val, IrType is _ty){
						if { entryPromo:has(key: slot) } then {
							entryVals:set(key: slot, value: resolveSubst(reg: val, subst: subst));
							drop: true;
						} else {
							if { localPromo:has(key: slot) && localPromo:get(key: slot, default: -1) == bi } then {
								blockVals:set(key: slot, value: resolveSubst(reg: val, subst: subst));
								drop: true;
							}
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is _ty){
						if { entryPromo:has(key: slot) && entryVals:has(key: slot) } then {
							subst:set(key: dst, value: entryVals:get(key: slot, default: ''));
							drop: true;
						} else {
							if { localPromo:has(key: slot) && localPromo:get(key: slot, default: -1) == bi && blockVals:has(key: slot) } then {
								subst:set(key: dst, value: blockVals:get(key: slot, default: ''));
								drop: true;
							}
						}
					},
					else: { }
				]

				if { !drop } then {
					nextInsts:push(item: inst);
					nextLines:push(item: ln);
					nextCols:push(item: col);
				}
			}

			blk:insts: nextInsts;
			blk:instLines: nextLines;
			blk:instCols: nextCols;
		}

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				blk:insts:set(index: ii, item: rewriteInst(inst: blk:insts:get(index: ii), subst: subst));
			}
		}
	}
}
