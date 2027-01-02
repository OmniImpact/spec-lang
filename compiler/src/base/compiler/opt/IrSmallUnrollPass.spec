#! Package base:compiler:opt
#! Small constant-trip-count loop unrolling pass for Spec IR.
#! Unrolls single-header, single-latch counted loops with compile-time constant
#! trip count 2..8, no inner loops, and small body size (<= 48 instructions),
#! substituting the induction variable with per-iteration constants.

Class of SpecOptimizer is IrSmallUnrollPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [SpecOptimizer, IrLoopInfo]],
		['base', 'compiler', 'opt', as IrLoopAnalysis()],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType]],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope]
	];

	local Int is maxTripCount: 8;
	local Int is maxBodyInsts: 48;
	local Int is maxUnrolledInsts: 256;
	local Int is maxUnrollsPerFn: 8;

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'ir-small-unroll';
	}

	replace Function of Int is order(){
		return 38;
	}

	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		runParallelFunctions(mod: mod, scope: scope, threads: threads);
	}

	local Function of String is mapReg(String is r, Map of Boolean is defInLoop, String is suf){
		if { r != '' && defInLoop:has(key: r) } then {
			return "{{r}}{{suf}}";
		}
		return r;
	}

	local Function of [String] is mapRegList([String] is regs, Map of Boolean is defInLoop, String is suf){
		local [String] is out: [];
		times regs:length() { (Int is i)
			out:push(item: mapReg(r: regs:get(index: i), defInLoop: defInLoop, suf: suf));
		}
		return out;
	}

	local Function of String is mapLabel(
		String is lbl,
		Map of Boolean is bodyLabels,
		String is headerLabel,
		String is nextIterLabel,
		String is suf
	){
		if { lbl == headerLabel } then { return nextIterLabel; }
		if { bodyLabels:has(key: lbl) } then { return "{{lbl}}{{suf}}"; }
		return lbl;
	}

	## Clones [inst] for unrolled iteration [suf], renaming loop-local SSA regs and internal labels.
	local Function of IrInst is cloneInst(
		IrInst is inst,
		Map of Boolean is defInLoop,
		Map of Boolean is bodyLabels,
		String is headerLabel,
		String is nextIterLabel,
		String is suf
	){
		return match(on: inst, when: [
			IrInst:ConstInt: local Function of IrInst(String is dst, Int is val){
				return IrInst:ConstInt(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), value: val);
			},
			IrInst:ConstIntTy: local Function of IrInst(String is dst, Int is val, IrType is ty){
				return IrInst:ConstIntTy(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), value: val, ty: ty);
			},
			IrInst:ConstFloat: local Function of IrInst(String is dst, String is text){
				return IrInst:ConstFloat(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), text: text);
			},
			IrInst:ConstFloat32: local Function of IrInst(String is dst, String is text){
				return IrInst:ConstFloat32(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), text: text);
			},
			IrInst:ConstBool: local Function of IrInst(String is dst, Boolean is val){
				return IrInst:ConstBool(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), value: val);
			},
			IrInst:ConstString: local Function of IrInst(String is dst, Int is strId){
				return IrInst:ConstString(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), strId: strId);
			},
			IrInst:Load: local Function of IrInst(String is dst, String is slot, IrType is ty){
				return IrInst:Load(
					dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf),
					slot: mapReg(r: slot, defInLoop: defInLoop, suf: suf),
					ty: ty
				);
			},
			IrInst:Store: local Function of IrInst(String is slot, String is val, IrType is ty){
				return IrInst:Store(
					slot: mapReg(r: slot, defInLoop: defInLoop, suf: suf),
					val: mapReg(r: val, defInLoop: defInLoop, suf: suf),
					ty: ty
				);
			},
			IrInst:BinOp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return IrInst:BinOp(
					dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf),
					op: op,
					lhs: mapReg(r: lhs, defInLoop: defInLoop, suf: suf),
					rhs: mapReg(r: rhs, defInLoop: defInLoop, suf: suf),
					ty: ty
				);
			},
			IrInst:UnaryOp: local Function of IrInst(String is dst, String is op, String is operand, IrType is ty){
				return IrInst:UnaryOp(
					dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf),
					op: op,
					operand: mapReg(r: operand, defInLoop: defInLoop, suf: suf),
					ty: ty
				);
			},
			IrInst:Cmp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return IrInst:Cmp(
					dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf),
					op: op,
					lhs: mapReg(r: lhs, defInLoop: defInLoop, suf: suf),
					rhs: mapReg(r: rhs, defInLoop: defInLoop, suf: suf),
					ty: ty
				);
			},
			IrInst:IrCall: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args
			){
				return IrInst:IrCall(
					dst: if({ hasDst }, { mapReg(r: dst, defInLoop: defInLoop, suf: suf) }, { '' }),
					hasDst: hasDst, retType: retType, callee: callee, argTypes: argTypes,
					args: mapRegList(regs: args, defInLoop: defInLoop, suf: suf)
				);
			},
			IrInst:IrCallVariadic: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is callee,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				return IrInst:IrCallVariadic(
					dst: if({ hasDst }, { mapReg(r: dst, defInLoop: defInLoop, suf: suf) }, { '' }),
					hasDst: hasDst, retType: retType, callee: callee, fixedTypes: fixedTypes, argTypes: argTypes,
					args: mapRegList(regs: args, defInLoop: defInLoop, suf: suf)
				);
			},
			IrInst:IndirectCall: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args
			){
				return IrInst:IndirectCall(
					dst: if({ hasDst }, { mapReg(r: dst, defInLoop: defInLoop, suf: suf) }, { '' }),
					hasDst: hasDst, retType: retType,
					fnPtr: mapReg(r: fnPtr, defInLoop: defInLoop, suf: suf),
					argTypes: argTypes,
					args: mapRegList(regs: args, defInLoop: defInLoop, suf: suf)
				);
			},
			IrInst:IndirectCallVariadic: local Function of IrInst(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				return IrInst:IndirectCallVariadic(
					dst: if({ hasDst }, { mapReg(r: dst, defInLoop: defInLoop, suf: suf) }, { '' }),
					hasDst: hasDst, retType: retType,
					fnPtr: mapReg(r: fnPtr, defInLoop: defInLoop, suf: suf),
					fixedTypes: fixedTypes, argTypes: argTypes,
					args: mapRegList(regs: args, defInLoop: defInLoop, suf: suf)
				);
			},
			IrInst:IndirectCallAbi: local Function of IrInst(
				String is dst, Boolean is hasDst, String is retAbi, String is retOutPtr,
				String is fnPtr, [String] is argAbis, [String] is args
			){
				return IrInst:IndirectCallAbi(
					dst: if({ hasDst }, { mapReg(r: dst, defInLoop: defInLoop, suf: suf) }, { '' }),
					hasDst: hasDst, retAbi: retAbi,
					retOutPtr: mapReg(r: retOutPtr, defInLoop: defInLoop, suf: suf),
					fnPtr: mapReg(r: fnPtr, defInLoop: defInLoop, suf: suf),
					argAbis: argAbis,
					args: mapRegList(regs: args, defInLoop: defInLoop, suf: suf)
				);
			},
			IrInst:GlobalAddr: local Function of IrInst(String is dst, String is globalName){
				return IrInst:GlobalAddr(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), globalName: globalName);
			},
			IrInst:AllocObj: local Function of IrInst(String is dst, String is structName, String is destroyFn){
				return IrInst:AllocObj(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), structName: structName, destroyFn: destroyFn);
			},
			IrInst:FieldPtr: local Function of IrInst(String is dst, String is objPtr, String is structName, Int is fieldIndex){
				return IrInst:FieldPtr(
					dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf),
					objPtr: mapReg(r: objPtr, defInLoop: defInLoop, suf: suf),
					structName: structName, fieldIndex: fieldIndex
				);
			},
			IrInst:PtrElem: local Function of IrInst(String is dst, String is basePtr, Int is index){
				return IrInst:PtrElem(
					dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf),
					basePtr: mapReg(r: basePtr, defInLoop: defInLoop, suf: suf),
					index: index
				);
			},
			IrInst:IrCast: local Function of IrInst(String is dst, String is val, IrType is fromType, IrType is toType){
				return IrInst:IrCast(
					dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf),
					val: mapReg(r: val, defInLoop: defInLoop, suf: suf),
					fromType: fromType, toType: toType
				);
			},
			IrInst:IrCastU: local Function of IrInst(String is dst, String is val, IrType is fromType, IrType is toType){
				return IrInst:IrCastU(
					dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf),
					val: mapReg(r: val, defInLoop: defInLoop, suf: suf),
					fromType: fromType, toType: toType
				);
			},
			IrInst:Retain: local Function of IrInst(String is val){
				return IrInst:Retain(val: mapReg(r: val, defInLoop: defInLoop, suf: suf));
			},
			IrInst:Release: local Function of IrInst(String is val){
				return IrInst:Release(val: mapReg(r: val, defInLoop: defInLoop, suf: suf));
			},
			IrInst:Ret: local Function of IrInst(Boolean is hasVal, String is val, IrType is ty){
				if { !hasVal } then { return inst; }
				return IrInst:Ret(hasVal: true, val: mapReg(r: val, defInLoop: defInLoop, suf: suf), ty: ty);
			},
			IrInst:Br: local Function of IrInst(String is target){
				return IrInst:Br(target: mapLabel(
					lbl: target, bodyLabels: bodyLabels, headerLabel: headerLabel,
					nextIterLabel: nextIterLabel, suf: suf
				));
			},
			IrInst:CondBr: local Function of IrInst(String is cond, String is thenLabel, String is elseLabel){
				return IrInst:CondBr(
					cond: mapReg(r: cond, defInLoop: defInLoop, suf: suf),
					thenLabel: mapLabel(
						lbl: thenLabel, bodyLabels: bodyLabels, headerLabel: headerLabel,
						nextIterLabel: nextIterLabel, suf: suf
					),
					elseLabel: mapLabel(
						lbl: elseLabel, bodyLabels: bodyLabels, headerLabel: headerLabel,
						nextIterLabel: nextIterLabel, suf: suf
					)
				);
			},
			else: { return inst; }
		]);
	}

	local Function of Boolean is regListUsesAny([String] is regs, Map of Boolean is regSet){
		times regs:length() { (Int is i)
			if { regSet:has(key: regs:get(index: i)) } then { return true; }
		}
		return false;
	}

	local Function of Boolean is instUsesAny(IrInst is inst, Map of Boolean is regSet){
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

	## Returns true if any other loop in [loops] has its header strictly inside [lp].
	local Function of Boolean is hasInnerLoop([IrLoopInfo] is loops, Int is li){
		local IrLoopInfo is lp: loops:get(index: li);
		times loops:length() { (Int is oi)
			if { oi != li && lp:inLoop:get(index: loops:get(index: oi):headerIdx) } then {
				return true;
			}
		}
		return false;
	}

	## Returns true if any body block uses [hdrDefs] or any outside block uses [hdrDefs]/[defInLoop].
	local Function of Boolean is hasEscapingLoopDefs(
		IrFunction is fn,
		IrLoopInfo is lp,
		Map of Boolean is hdrDefs,
		Map of Boolean is defInLoop
	){
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			if { bi != lp:headerIdx } then {
				local Boolean is outside: !lp:inLoop:get(index: bi);
				local IrBlock is blk: fn:blocks:get(index: bi);
				local Int is ii: 0;
				while { ii < blk:insts:length() } {
					local IrInst is inst: blk:insts:get(index: ii);
					if { instUsesAny(inst: inst, regSet: hdrDefs) } then {
						return true;
					}
					if { outside && instUsesAny(inst: inst, regSet: defInLoop) } then {
						return true;
					}
					ii++;
				}
			}
			bi++;
		}
		return false;
	}

	## Computes exact trip count via overflow-checked stepping up to [maxTripCount]; returns 0 if ineligible.
	local Function of Int is computeCheckedTripCount(String is cmpOp, Int is initVal, Int is limitVal, Int is stepVal){
		if { stepVal <= 0 } then { return 0; }
		local Int is maxSafeCur: 9223372036854775807 - stepVal;
		local Int is cur: initVal;
		local Int is trips: 0;
		while { trips <= maxTripCount } {
			local Boolean is cont: if({ cmpOp == '<' }, { cur < limitVal }, { cur <= limitVal });
			if { !cont } then {
				return if({ trips >= 2 }, { trips }, { 0 });
			}
			if { cur > maxSafeCur } then { return 0; }
			cur: cur + stepVal;
			trips++;
		}
		return 0;
	}

	## Emits [tripCount] unrolled iterations of [lp] and replaces [lp] in [fn:blocks].
	local Function is applyUnroll(
		IrFunction is fn,
		IrLoopInfo is lp,
		Int is unrollId,
		String is ivSlot,
		Int is initVal,
		Int is stepVal,
		Int is tripCount,
		String is bodyLabel,
		String is exitLabel,
		Map of Boolean is defInLoop,
		Map of Boolean is bodyLabels
	){
		local IrBlock is hdr: fn:blocks:get(index: lp:headerIdx);
		local IrBlock is pre: fn:blocks:get(index: lp:preheaderIdx);
		local [IrBlock] is unrolled: [];
		times tripCount { (Int is iter)
			local Int is curIv: initVal + (iter * stepVal);
			local String is suf: "_u{{unrollId}}_{{iter}}";
			local Int is nextIter: iter + 1;
			local String is nextIterLabel: if({ nextIter < tripCount }, {
				"{{bodyLabel}}_u{{unrollId}}_{{nextIter}}"
			}, {
				exitLabel
			});
			local Int is k: 0;
			while { k < lp:bodyBlocks:length() } {
				local Int is bi: lp:bodyBlocks:get(index: k);
				k++;
				if { bi != lp:headerIdx } then {
					local IrBlock is srcBlk: fn:blocks:get(index: bi);
					local IrBlock is dstBlk: (label: "{{srcBlk:label}}{{suf}}");
					times srcBlk:insts:length() { (Int is ii)
						local IrInst is inst: srcBlk:insts:get(index: ii);
						local Int is ln: srcBlk:instLines:get(index: ii);
						local Int is cl: srcBlk:instCols:get(index: ii);
						local Boolean is replaced: false;
						match inst when [
							IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
								if { slot == ivSlot && ty == IrType:I64 } then {
									dstBlk:appendAt(
										inst: IrInst:ConstInt(dst: mapReg(r: dst, defInLoop: defInLoop, suf: suf), value: curIv),
										line: ln, col: cl
									);
									replaced: true;
								}
							},
							else: {}
						];
						if { !replaced } then {
							dstBlk:appendAt(
								inst: cloneInst(
									inst: inst, defInLoop: defInLoop, bodyLabels: bodyLabels,
									headerLabel: hdr:label, nextIterLabel: nextIterLabel, suf: suf
								),
								line: ln, col: cl
							);
						}
					}
					unrolled:push(item: dstBlk);
				}
			}
		}

		local Int is preLast: pre:insts:length() - 1;
		pre:insts:set(index: preLast, item: IrInst:Br(target: "{{bodyLabel}}_u{{unrollId}}_0"));

		local [IrBlock] is newBlocks: [];
		times fn:blocks:length() { (Int is bi)
			if { bi == lp:headerIdx } then {
				times unrolled:length() { (Int is ui)
					newBlocks:push(item: unrolled:get(index: ui));
				}
			} else {
				if { !lp:inLoop:get(index: bi) } then {
					newBlocks:push(item: fn:blocks:get(index: bi));
				}
			}
		}
		fn:blocks: newBlocks;
	}

	## Finds the last constant I64 store to [ivSlot] in [pre], or sets [found] to false.
	local Function of [Int] is findPreheaderInit(IrBlock is pre, String is ivSlot, Map of Int is constInts){
		local Int is pi: pre:insts:length() - 1;
		while { pi >= 0 } {
			local Boolean is matched: false;
			local Int is initVal: 0;
			local Boolean is sawSlot: false;
			match pre:insts:get(index: pi) when [
				IrInst:Store: local Function(String is slot, String is val, IrType is ty){
					if { slot == ivSlot && ty == IrType:I64 } then {
						sawSlot: true;
						if { constInts:has(key: val) } then {
							matched: true;
							initVal: constInts:get(key: val, default: 0);
						}
					}
				},
				else: {}
			];
			if { matched } then { return [1, initVal]; }
			if { sawSlot } then { return [0, 0]; }
			pi--;
		}
		return [0, 0];
	}

	## Scans [lp]'s body blocks (excluding header) for size, allocas, defs, and unique latch store to [ivSlot].
	## Returns [ok(1/0), bodyInstCount, ivStoreIdx] and populates [defInLoop], [bodyLabels], and [ivStoreValOut].
	local Function of [Int] is scanLoopBody(
		IrFunction is fn,
		IrLoopInfo is lp,
		Int is latchIdx,
		String is ivSlot,
		Map of Boolean is defInLoop,
		Map of Boolean is bodyLabels,
		[String] is ivStoreValOut
	){
		local Int is bodyInstCount: 0;
		local Int is ivStoreCount: 0;
		local Int is ivStoreIdx: -1;
		local Boolean is bodyOk: true;
		local Int is k: 0;
		while { k < lp:bodyBlocks:length() } {
			local Int is bi: lp:bodyBlocks:get(index: k);
			k++;
			if { bi != lp:headerIdx } then {
				local IrBlock is blk: fn:blocks:get(index: bi);
				bodyLabels:set(key: blk:label, value: true);
				bodyInstCount: bodyInstCount + blk:insts:length();
				if { bodyInstCount > maxBodyInsts } then { return [0, 0, -1]; }
				local Int is ii: 0;
				while { ii < blk:insts:length() } {
					local IrInst is inst: blk:insts:get(index: ii);
					local String is d: instDst(inst: inst);
					if { d != '' } then { defInLoop:set(key: d, value: true); }
					match inst when [
						IrInst:Alloca: local Function(String is _s, IrType is _t){ bodyOk: false; },
						IrInst:AllocaStruct: local Function(String is _s, String is _sn){ bodyOk: false; },
						IrInst:InitStackObj: local Function(String is _d, String is _sn){ bodyOk: false; },
						IrInst:Store: local Function(String is slot, String is val, IrType is _ty){
							if { slot == ivSlot } then {
								ivStoreCount++;
								if { bi == latchIdx } then {
									ivStoreIdx: ii;
									ivStoreValOut:set(index: 0, item: val);
								} else {
									bodyOk: false;
								}
							}
						},
						else: {}
					];
					if { !bodyOk } then { return [0, 0, -1]; }
					ii++;
				}
			}
		}
		if { ivStoreCount != 1 || ivStoreIdx < 0 } then { return [0, 0, -1]; }
		return [1, bodyInstCount, ivStoreIdx];
	}

	## Inspects [lp] and unrolls it if it matches a small constant-trip counted loop.
	local Function of Boolean is tryUnrollLoop(
		IrFunction is fn,
		IrLoopInfo is lp,
		Int is unrollId,
		Map of Int is labelIdx,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Map of Int is constInts
	){
		if { lp:latches:length() != 1 } then { return false; }
		local Int is latchIdx: lp:latches:get(index: 0);
		if { latchIdx == lp:headerIdx } then { return false; }

		local IrBlock is hdr: fn:blocks:get(index: lp:headerIdx);
		local Int is hLen: hdr:insts:length();
		if { hLen < 2 } then { return false; }
		local String is condReg: '';
		local String is bodyLabel: '';
		local String is exitLabel: '';
		match hdr:insts:get(index: hLen - 1) when [
			IrInst:CondBr: local Function(String is c, String is tl, String is el){
				condReg: c;
				bodyLabel: tl;
				exitLabel: el;
			},
			else: {}
		];
		if { condReg == '' } then { return false; }
		local Int is bodyEntryIdx: labelIdx:get(key: bodyLabel, default: -1);
		local Int is exitIdx: labelIdx:get(key: exitLabel, default: -1);
		if { bodyEntryIdx < 0 || exitIdx < 0 } then { return false; }
		if { !lp:inLoop:get(index: bodyEntryIdx) || bodyEntryIdx == lp:headerIdx } then { return false; }
		if { lp:inLoop:get(index: exitIdx) } then { return false; }

		local Boolean is hdrOk: true;
		local Map of String is hdrLoads: Map();
		local String is cmpOp: '';
		local String is cmpLhs: '';
		local String is cmpRhs: '';
		local Map of Boolean is hdrDefs: Map();
		local Int is ii: 0;
		while { ii < hLen - 1 && hdrOk } {
			local IrInst is inst: hdr:insts:get(index: ii);
			local String is d: instDst(inst: inst);
			if { d != '' } then { hdrDefs:set(key: d, value: true); }
			match inst when [
				IrInst:ConstInt: local Function(String is _d, Int is _v){},
				IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
					if { ty == IrType:I64 && allocTy:has(key: slot) && !escaped:has(key: slot) } then {
						hdrLoads:set(key: dst, value: slot);
					} else {
						hdrOk: false;
					}
				},
				IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
					if { dst == condReg && ty == IrType:I64 && (op == '<' || op == '<=') } then {
						cmpOp: op;
						cmpLhs: lhs;
						cmpRhs: rhs;
					} else {
						hdrOk: false;
					}
				},
				else: { hdrOk: false; }
			];
			ii++;
		}
		if { !hdrOk || cmpOp == '' } then { return false; }
		if { !hdrLoads:has(key: cmpLhs) || !constInts:has(key: cmpRhs) } then { return false; }
		local String is ivSlot: hdrLoads:get(key: cmpLhs, default: '');
		local Int is limitVal: constInts:get(key: cmpRhs, default: 0);

		local [Int] is initRes: findPreheaderInit(pre: fn:blocks:get(index: lp:preheaderIdx), ivSlot: ivSlot, constInts: constInts);
		if { initRes:get(index: 0) == 0 } then { return false; }
		local Int is initVal: initRes:get(index: 1);

		local IrBlock is latchBlk: fn:blocks:get(index: latchIdx);
		local Int is lLen: latchBlk:insts:length();
		if { lLen == 0 } then { return false; }
		local Boolean is latchBrHdr: match(on: latchBlk:insts:get(index: lLen - 1), when: [
			IrInst:Br: local Function of Boolean(String is target){ return target == hdr:label; },
			else: { return false; }
		]);
		if { !latchBrHdr } then { return false; }

		local Map of Boolean is defInLoop: Map();
		local Map of Boolean is bodyLabels: Map();
		local [String] is ivStoreValOut: [''];
		local [Int] is bodyRes: scanLoopBody(
			fn: fn, lp: lp, latchIdx: latchIdx, ivSlot: ivSlot,
			defInLoop: defInLoop, bodyLabels: bodyLabels, ivStoreValOut: ivStoreValOut
		);
		if { bodyRes:get(index: 0) == 0 } then { return false; }
		local Int is bodyInstCount: bodyRes:get(index: 1);
		local Int is ivStoreIdx: bodyRes:get(index: 2);
		local Int is stepVal: extractLatchStep(
			latchBlk: latchBlk, ivSlot: ivSlot, ivStoreIdx: ivStoreIdx,
			ivStoreVal: ivStoreValOut:get(index: 0), constInts: constInts
		);
		if { stepVal <= 0 } then { return false; }

		local Int is tripCount: computeCheckedTripCount(
			cmpOp: cmpOp, initVal: initVal, limitVal: limitVal, stepVal: stepVal
		);
		if { tripCount < 2 || tripCount * bodyInstCount > maxUnrolledInsts } then { return false; }
		if { hasEscapingLoopDefs(fn: fn, lp: lp, hdrDefs: hdrDefs, defInLoop: defInLoop) } then { return false; }

		applyUnroll(
			fn: fn, lp: lp, unrollId: unrollId, ivSlot: ivSlot, initVal: initVal, stepVal: stepVal,
			tripCount: tripCount, bodyLabel: bodyLabel, exitLabel: exitLabel,
			defInLoop: defInLoop, bodyLabels: bodyLabels
		);
		return true;
	}

	## Verifies latch increment `ivStoreVal = Load(ivSlot) + step` with no post-store loads; returns step > 0 or 0.
	local Function of Int is extractLatchStep(
		IrBlock is latchBlk,
		String is ivSlot,
		Int is ivStoreIdx,
		String is ivStoreVal,
		Map of Int is constInts
	){
		local Map of Boolean is latchIvLoads: Map();
		local Int is stepVal: 0;
		local Boolean is ok: true;
		times latchBlk:insts:length() { (Int is ii)
			match latchBlk:insts:get(index: ii) when [
				IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
					if { slot == ivSlot && ty == IrType:I64 } then {
						if { ii > ivStoreIdx } then {
							ok: false;
						} else {
							latchIvLoads:set(key: dst, value: true);
						}
					}
				},
				IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
					if { dst == ivStoreVal && op == '+' && ty == IrType:I64 } then {
						if { latchIvLoads:has(key: lhs) && constInts:has(key: rhs) } then {
							stepVal: constInts:get(key: rhs, default: 0);
						} else {
							if { latchIvLoads:has(key: rhs) && constInts:has(key: lhs) } then {
								stepVal: constInts:get(key: lhs, default: 0);
							}
						}
					}
				},
				else: {}
			];
		}
		if { !ok } then { return 0; }
		return stepVal;
	}

	## Attempts to unroll one eligible small counted loop in [fn]. Returns true if modified.
	local Function of Boolean is tryUnrollOne(IrFunction is fn, Int is unrollId){
		local Map of Int is labelIdx: buildLabelMap(fn: fn);
		local [[Int]] is preds: buildPreds(fn: fn, labelIdx: labelIdx);
		local [Boolean] is reach: computeReachable(fn: fn, labelIdx: labelIdx);
		local [[Boolean]] is dom: computeDominators(fn: fn, preds: preds, reach: reach);
		local [IrLoopInfo] is loops: findNaturalLoops(fn: fn, dom: dom, preds: preds, reach: reach);
		if { loops:length() == 0 } then { return false; }

		local Map of IrType is allocTy: Map();
		local Map of Boolean is escaped: Map();
		collectAllocasAndEscapes(fn: fn, allocTy: allocTy, escaped: escaped, i64Only: true);
		if { allocTy:length() == 0 } then { return false; }

		local Map of Int is constInts: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:ConstInt: local Function(String is dst, Int is val){
						constInts:set(key: dst, value: val);
					},
					else: {}
				];
			}
		}

		local Int is li: 0;
		while { li < loops:length() } {
			if { !hasInnerLoop(loops: loops, li: li) } then {
				if { tryUnrollLoop(
					fn: fn, lp: loops:get(index: li), unrollId: unrollId,
					labelIdx: labelIdx, allocTy: allocTy, escaped: escaped, constInts: constInts
				) } then {
					return true;
				}
			}
			li++;
		}
		return false;
	}

	replace Function is runOnFunction(IrFunction is fn){
		if { fn:blocks:length() < 3 } then { return; }
		local Int is unrollId: 0;
		while { unrollId < maxUnrollsPerFn } {
			if { !tryUnrollOne(fn: fn, unrollId: unrollId) } then {
				return;
			}
			unrollId++;
		}
	}
}
