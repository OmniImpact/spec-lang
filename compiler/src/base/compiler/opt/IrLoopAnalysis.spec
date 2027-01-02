#! Package base:compiler:opt
#! Shared CFG, dominator, natural-loop, and alloca-escape helpers for Spec IR passes.

Class is IrLoopAnalysis{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrFunction, IrBlock, IrInst, IrType]],
		['base', 'compiler', 'opt', IrLoopInfo],
		['base', 'struct', Map]
	];

	## Maps each block label in [fn] to its block index.
	Function of Map of Int is buildLabelMap(IrFunction is fn){
		local Map of Int is m: Map();
		times fn:blocks:length() { (Int is i)
			m:set(key: fn:blocks:get(index: i):label, value: i);
		}
		return m;
	}

	## Returns successor block indices for [blk] using [labelIdx].
	Function of [Int] is blockSuccs(IrBlock is blk, Map of Int is labelIdx){
		local [Int] is out: [];
		local Int is n: blk:insts:length();
		if { n == 0 } then { return out; }
		match blk:insts:get(index: n - 1) when [
			IrInst:Br: local Function(String is target){
				if { labelIdx:has(key: target) } then {
					out:push(item: labelIdx:get(key: target, default: -1));
				}
			},
			IrInst:CondBr: local Function(String is _c, String is thenLabel, String is elseLabel){
				local Int is ti: labelIdx:get(key: thenLabel, default: -1);
				local Int is ei: labelIdx:get(key: elseLabel, default: -1);
				if { ti >= 0 } then { out:push(item: ti); }
				if { ei >= 0 && ei != ti } then { out:push(item: ei); }
			},
			else: {}
		];
		return out;
	}

	## Builds predecessor index lists for every block in [fn].
	Function of [[Int]] is buildPreds(IrFunction is fn, Map of Int is labelIdx){
		local Int is n: fn:blocks:length();
		local [[Int]] is preds: [];
		times n { (Int is _i)
			preds:push(item: []);
		}
		times n { (Int is bi)
			local [Int] is succs: blockSuccs(blk: fn:blocks:get(index: bi), labelIdx: labelIdx);
			times succs:length() { (Int is si)
				local Int is dst: succs:get(index: si);
				if { dst >= 0 && dst < n } then {
					preds:get(index: dst):push(item: bi);
				}
			}
		}
		return preds;
	}

	## Computes reachability from entry block 0.
	Function of [Boolean] is computeReachable(IrFunction is fn, Map of Int is labelIdx){
		local Int is n: fn:blocks:length();
		local [Boolean] is reach: [];
		times n { (Int is _i)
			reach:push(item: false);
		}
		if { n == 0 } then { return reach; }
		reach:set(index: 0, item: true);
		local [Int] is work: [0];
		local Int is head: 0;
		while { head < work:length() } {
			local Int is cur: work:get(index: head);
			head++;
			local [Int] is succs: blockSuccs(blk: fn:blocks:get(index: cur), labelIdx: labelIdx);
			times succs:length() { (Int is si)
				local Int is nxt: succs:get(index: si);
				if { nxt >= 0 && nxt < n && !reach:get(index: nxt) } then {
					reach:set(index: nxt, item: true);
					work:push(item: nxt);
				}
			}
		}
		return reach;
	}

	## Returns true if every reachable predecessor in [bPreds] is dominated by [dj].
	local Function of Boolean is allReachablePredsDom(
		[Int] is bPreds,
		Int is dj,
		[[Boolean]] is dom,
		[Boolean] is reach
	){
		local Boolean is sawPred: false;
		local Int is pi: 0;
		while { pi < bPreds:length() } {
			local Int is p: bPreds:get(index: pi);
			pi++;
			if { reach:get(index: p) } then {
				sawPred: true;
				if { !dom:get(index: p):get(index: dj) } then {
					return false;
				}
			}
		}
		return sawPred;
	}

	## Computes exact dominator matrix [dom] where dom[b][d] is true iff d dominates b.
	## Returns an empty matrix if [fn] has more than 512 blocks.
	Function of [[Boolean]] is computeDominators(IrFunction is fn, [[Int]] is preds, [Boolean] is reach){
		local Int is n: fn:blocks:length();
		local [[Boolean]] is dom: [];
		if { n == 0 || n > 512 } then { return dom; }
		times n { (Int is bi)
			local [Boolean] is row: [];
			local Boolean is isReach: reach:get(index: bi);
			times n { (Int is dj)
				row:push(item: if({ bi == 0 }, { dj == 0 }, { isReach }));
			}
			dom:push(item: row);
		}
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			local Int is bi: 1;
			while { bi < n } {
				if { reach:get(index: bi) } then {
					local [Int] is bPreds: preds:get(index: bi);
					local [Boolean] is row: dom:get(index: bi);
					times n { (Int is dj)
						local Boolean is newVal: dj == bi || allReachablePredsDom(bPreds: bPreds, dj: dj, dom: dom, reach: reach);
						if { row:get(index: dj) != newVal } then {
							row:set(index: dj, item: newVal);
							changed: true;
						}
					}
				}
				bi++;
			}
		}
		return dom;
	}

	## Returns true if [blk] ends with an unconditional `Br` targeting [targetLabel].
	local Function of Boolean is endsWithUncondBr(IrBlock is blk, String is targetLabel){
		local Int is n: blk:insts:length();
		if { n == 0 } then { return false; }
		return match(on: blk:insts:get(index: n - 1), when: [
			IrInst:Br: local Function of Boolean(String is target){
				return target == targetLabel;
			},
			else: { return false; }
		]);
	}

	## Returns true if all reachable predecessors of [bi] are inside [inLoop].
	local Function of Boolean is allPredsInLoop(Int is bi, [[Int]] is preds, [Boolean] is reach, [Boolean] is inLoop){
		local [Int] is bPreds: preds:get(index: bi);
		times bPreds:length() { (Int is pi)
			local Int is p: bPreds:get(index: pi);
			if { reach:get(index: p) && !inLoop:get(index: p) } then {
				return false;
			}
		}
		return true;
	}

	## Builds the natural loop info for header [h] if it is reducible with one unconditional preheader.
	local Function of IrLoopInfo is buildLoopForHeader(
		IrFunction is fn,
		Int is h,
		[[Boolean]] is dom,
		[[Int]] is preds,
		[Boolean] is reach
	){
		local Int is n: fn:blocks:length();
		local [Int] is hPreds: preds:get(index: h);
		local [Int] is latches: [];
		times hPreds:length() { (Int is pi)
			local Int is p: hPreds:get(index: pi);
			if { reach:get(index: p) && dom:get(index: p):get(index: h) } then {
				latches:push(item: p);
			}
		}
		if { latches:length() == 0 } then { return IrLoopInfo(); }

		local [Boolean] is inLoop: [];
		times n { (Int is _i)
			inLoop:push(item: false);
		}
		inLoop:set(index: h, item: true);
		local [Int] is work: [];
		times latches:length() { (Int is li)
			local Int is l: latches:get(index: li);
			if { !inLoop:get(index: l) } then {
				inLoop:set(index: l, item: true);
				work:push(item: l);
			}
		}
		local Int is head: 0;
		while { head < work:length() } {
			local Int is cur: work:get(index: head);
			head++;
			local [Int] is cPreds: preds:get(index: cur);
			times cPreds:length() { (Int is pi)
				local Int is p: cPreds:get(index: pi);
				if { reach:get(index: p) && !inLoop:get(index: p) } then {
					inLoop:set(index: p, item: true);
					work:push(item: p);
				}
			}
		}

		local Int is preheader: -1;
		local Int is outsideCount: 0;
		times hPreds:length() { (Int is pi)
			local Int is p: hPreds:get(index: pi);
			if { reach:get(index: p) && !inLoop:get(index: p) } then {
				preheader: p;
				outsideCount++;
			}
		}
		if { outsideCount != 1 || preheader < 0 } then { return IrLoopInfo(); }
		if { !endsWithUncondBr(blk: fn:blocks:get(index: preheader), targetLabel: fn:blocks:get(index: h):label) } then {
			return IrLoopInfo();
		}

		local [Int] is bodyBlocks: [];
		local Int is bi: 0;
		while { bi < n } {
			if { inLoop:get(index: bi) } then {
				bodyBlocks:push(item: bi);
				if { bi != h && !allPredsInLoop(bi: bi, preds: preds, reach: reach, inLoop: inLoop) } then {
					return IrLoopInfo();
				}
			}
			bi++;
		}
		return IrLoopInfo(
			headerIdx: h,
			preheaderIdx: preheader,
			latches: latches,
			bodyBlocks: bodyBlocks,
			inLoop: inLoop
		);
	}

	## Finds all reducible natural loops with a single unconditional preheader,
	## sorted innermost-first (ascending body block count).
	Function of [IrLoopInfo] is findNaturalLoops(IrFunction is fn, [[Boolean]] is dom, [[Int]] is preds, [Boolean] is reach){
		local [IrLoopInfo] is loops: [];
		local Int is n: fn:blocks:length();
		if { n < 2 || dom:length() != n } then { return loops; }
		local Int is h: 0;
		while { h < n } {
			if { reach:get(index: h) } then {
				local IrLoopInfo is lp: buildLoopForHeader(fn: fn, h: h, dom: dom, preds: preds, reach: reach);
				if { lp:headerIdx >= 0 } then {
					loops:push(item: lp);
				}
			}
			h++;
		}
		local Int is i: 1;
		while { i < loops:length() } {
			local IrLoopInfo is key: loops:get(index: i);
			local Int is j: i - 1;
			while { j >= 0 && loops:get(index: j):bodyBlocks:length() > key:bodyBlocks:length() } {
				loops:set(index: j + 1, item: loops:get(index: j));
				j--;
			}
			loops:set(index: j + 1, item: key);
			i++;
		}
		return loops;
	}

	## Returns the SSA destination register defined by [inst], or empty string if none.
	Function of String is instDst(IrInst is inst){
		return match(on: inst, when: [
			IrInst:ConstInt: local Function of String(String is dst, Int is _v){ return dst; },
			IrInst:ConstIntTy: local Function of String(String is dst, Int is _v, IrType is _t){ return dst; },
			IrInst:ConstFloat: local Function of String(String is dst, String is _t){ return dst; },
			IrInst:ConstFloat32: local Function of String(String is dst, String is _t){ return dst; },
			IrInst:ConstBool: local Function of String(String is dst, Boolean is _v){ return dst; },
			IrInst:ConstString: local Function of String(String is dst, Int is _s){ return dst; },
			IrInst:Alloca: local Function of String(String is slot, IrType is _t){ return slot; },
			IrInst:Load: local Function of String(String is dst, String is _s, IrType is _t){ return dst; },
			IrInst:BinOp: local Function of String(String is dst, String is _op, String is _l, String is _r, IrType is _t){ return dst; },
			IrInst:UnaryOp: local Function of String(String is dst, String is _op, String is _o, IrType is _t){ return dst; },
			IrInst:Cmp: local Function of String(String is dst, String is _op, String is _l, String is _r, IrType is _t){ return dst; },
			IrInst:IrCall: local Function of String(
				String is dst, Boolean is hasDst, IrType is _rt, String is _c, [IrType] is _at, [String] is _a
			){
				return if({ hasDst }, { dst }, { '' });
			},
			IrInst:IrCallVariadic: local Function of String(
				String is dst, Boolean is hasDst, IrType is _rt, String is _c,
				[IrType] is _ft, [IrType] is _at, [String] is _a
			){
				return if({ hasDst }, { dst }, { '' });
			},
			IrInst:IndirectCall: local Function of String(
				String is dst, Boolean is hasDst, IrType is _rt, String is _fp, [IrType] is _at, [String] is _a
			){
				return if({ hasDst }, { dst }, { '' });
			},
			IrInst:IndirectCallVariadic: local Function of String(
				String is dst, Boolean is hasDst, IrType is _rt, String is _fp,
				[IrType] is _ft, [IrType] is _at, [String] is _a
			){
				return if({ hasDst }, { dst }, { '' });
			},
			IrInst:IndirectCallAbi: local Function of String(
				String is dst, Boolean is hasDst, String is _ra, String is _ro,
				String is _fp, [String] is _aa, [String] is _a
			){
				return if({ hasDst }, { dst }, { '' });
			},
			IrInst:GlobalAddr: local Function of String(String is dst, String is _g){ return dst; },
			IrInst:AllocObj: local Function of String(String is dst, String is _s, String is _df){ return dst; },
			IrInst:AllocaStruct: local Function of String(String is slot, String is _s){ return slot; },
			IrInst:InitStackObj: local Function of String(String is dst, String is _s){ return dst; },
			IrInst:FieldPtr: local Function of String(String is dst, String is _o, String is _s, Int is _f){ return dst; },
			IrInst:PtrElem: local Function of String(String is dst, String is _b, Int is _i){ return dst; },
			IrInst:IrCast: local Function of String(String is dst, String is _v, IrType is _ft, IrType is _tt){ return dst; },
			IrInst:IrCastU: local Function of String(String is dst, String is _v, IrType is _ft, IrType is _tt){ return dst; },
			else: { return ''; }
		]);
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

	local Function of Boolean is regListUsesAny([String] is regs, Map of Boolean is regSet){
		times regs:length() { (Int is i)
			if { regSet:has(key: regs:get(index: i)) } then { return true; }
		}
		return false;
	}

	## Returns true if [inst] reads any SSA register in [regSet].
	Function of Boolean is instUsesAny(IrInst is inst, Map of Boolean is regSet){
		return match(on: inst, when: [
			IrInst:Load: local Function of Boolean(String is _d, String is slot, IrType is _t){
				return regSet:has(key: slot);
			},
			IrInst:Store: local Function of Boolean(String is slot, String is val, IrType is _t){
				return regSet:has(key: slot) || regSet:has(key: val);
			},
			IrInst:BinOp: local Function of Boolean(String is _d, String is _o, String is l, String is r, IrType is _t){
				return regSet:has(key: l) || regSet:has(key: r);
			},
			IrInst:UnaryOp: local Function of Boolean(String is _d, String is _o, String is opnd, IrType is _t){
				return regSet:has(key: opnd);
			},
			IrInst:Cmp: local Function of Boolean(String is _d, String is _o, String is l, String is r, IrType is _t){
				return regSet:has(key: l) || regSet:has(key: r);
			},
			IrInst:IrCall: local Function of Boolean(
				String is _d, Boolean is _h, IrType is _rt, String is _c, [IrType] is _at, [String] is args
			){
				return regListUsesAny(regs: args, regSet: regSet);
			},
			IrInst:IrCallVariadic: local Function of Boolean(
				String is _d, Boolean is _h, IrType is _rt, String is _c, [IrType] is _ft, [IrType] is _at, [String] is args
			){
				return regListUsesAny(regs: args, regSet: regSet);
			},
			IrInst:IndirectCall: local Function of Boolean(
				String is _d, Boolean is _h, IrType is _rt, String is fp, [IrType] is _at, [String] is args
			){
				return regSet:has(key: fp) || regListUsesAny(regs: args, regSet: regSet);
			},
			IrInst:IndirectCallVariadic: local Function of Boolean(
				String is _d, Boolean is _h, IrType is _rt, String is fp, [IrType] is _ft, [IrType] is _at, [String] is args
			){
				return regSet:has(key: fp) || regListUsesAny(regs: args, regSet: regSet);
			},
			IrInst:IndirectCallAbi: local Function of Boolean(
				String is _d, Boolean is _h, String is _ra, String is ro, String is fp, [String] is _aa, [String] is args
			){
				return regSet:has(key: ro) || regSet:has(key: fp) || regListUsesAny(regs: args, regSet: regSet);
			},
			IrInst:FieldPtr: local Function of Boolean(String is _d, String is objPtr, String is _s, Int is _f){
				return regSet:has(key: objPtr);
			},
			IrInst:PtrElem: local Function of Boolean(String is _d, String is basePtr, Int is _i){
				return regSet:has(key: basePtr);
			},
			IrInst:IrCast: local Function of Boolean(String is _d, String is val, IrType is _ft, IrType is _tt){
				return regSet:has(key: val);
			},
			IrInst:IrCastU: local Function of Boolean(String is _d, String is val, IrType is _ft, IrType is _tt){
				return regSet:has(key: val);
			},
			IrInst:Retain: local Function of Boolean(String is val){ return regSet:has(key: val); },
			IrInst:Release: local Function of Boolean(String is val){ return regSet:has(key: val); },
			IrInst:Ret: local Function of Boolean(Boolean is hv, String is val, IrType is _t){
				return hv && regSet:has(key: val);
			},
			IrInst:CondBr: local Function of Boolean(String is c, String is _tl, String is _el){
				return regSet:has(key: c);
			},
			else: { return false; }
		]);
	}

	## Scans [fn] for Alloca slots (all or I64-only) and marks slots whose address escapes Load/Store slot use.
	Function is collectAllocasAndEscapes(
		IrFunction is fn,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Boolean is i64Only: false
	){
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Alloca: local Function(String is slot, IrType is ty){
						if { !i64Only || ty == IrType:I64 } then {
							allocTy:set(key: slot, value: ty);
						}
					},
					else: {}
				];
			}
		}
		if { allocTy:length() == 0 } then { return; }
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Load: local Function(String is _d, String is slot, IrType is ty){
						if { allocTy:has(key: slot) && allocTy:get(key: slot, default: IrType:Void) != ty } then {
							escaped:set(key: slot, value: true);
						}
					},
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						markEscaped(reg: val, allocTy: allocTy, escaped: escaped);
						if { allocTy:has(key: slot) && allocTy:get(key: slot, default: IrType:Void) != ty } then {
							escaped:set(key: slot, value: true);
						}
					},
					IrInst:BinOp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
						markEscaped(reg: lhs, allocTy: allocTy, escaped: escaped);
						markEscaped(reg: rhs, allocTy: allocTy, escaped: escaped);
					},
					IrInst:UnaryOp: local Function(String is _d, String is _op, String is opnd, IrType is _ty){
						markEscaped(reg: opnd, allocTy: allocTy, escaped: escaped);
					},
					IrInst:Cmp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
						markEscaped(reg: lhs, allocTy: allocTy, escaped: escaped);
						markEscaped(reg: rhs, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IrCall: local Function(
						String is _d, Boolean is _h, IrType is _rt, String is _c, [IrType] is _at, [String] is args
					){
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IrCallVariadic: local Function(
						String is _d, Boolean is _h, IrType is _rt, String is _c,
						[IrType] is _ft, [IrType] is _at, [String] is args
					){
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IndirectCall: local Function(
						String is _d, Boolean is _h, IrType is _rt, String is fp, [IrType] is _at, [String] is args
					){
						markEscaped(reg: fp, allocTy: allocTy, escaped: escaped);
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IndirectCallVariadic: local Function(
						String is _d, Boolean is _h, IrType is _rt, String is fp,
						[IrType] is _ft, [IrType] is _at, [String] is args
					){
						markEscaped(reg: fp, allocTy: allocTy, escaped: escaped);
						markEscapedList(regs: args, allocTy: allocTy, escaped: escaped);
					},
					IrInst:IndirectCallAbi: local Function(
						String is _d, Boolean is _h, String is _ra, String is rop,
						String is fp, [String] is _aa, [String] is args
					){
						markEscaped(reg: rop, allocTy: allocTy, escaped: escaped);
						markEscaped(reg: fp, allocTy: allocTy, escaped: escaped);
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
					else: {}
				];
			}
		}
	}
}
