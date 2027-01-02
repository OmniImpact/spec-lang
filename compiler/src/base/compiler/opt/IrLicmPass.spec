#! Package base:compiler:opt
#! Conservative Loop-Invariant Code Motion (LICM) pass for Spec IR.
#! Hoists pure non-trapping loop-invariant operations, unmodified non-escaping
#! Alloca loads, and unmodified provably non-null FieldPtr loads into single-entry
#! loop preheaders.

Class of SpecOptimizer is IrLicmPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [SpecOptimizer, IrLoopInfo, PanicAnalysis]],
		['base', 'compiler', 'opt', as IrLoopAnalysis()],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrParam, IrStruct, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', Map],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', ThreadScope]
	];

	local Map of Boolean is noReturnFns: Map();
	local Boolean is noReturnComputed: false;
	local Map of String is fieldAliasKey: Map();

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'ir-licm';
	}

	replace Function of Int is order(){
		return 40;
	}

	local Function is seedNoReturnFromMod(IrModule is mod){
		noReturnFns: Map();
		noReturnComputed: false;
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { fn:isNoReturn } then {
				noReturnFns:set(key: fn:name, value: true);
				noReturnComputed: true;
			}
		}
	}

	## Builds a frozen map from "Struct#fieldIndex" -> "DeclaringBase#fieldIndex"
	## so subclass and superclass accesses to the same inherited field alias cleanly,
	## while unrelated structs (e.g. List__Body vs Body) remain disjoint.
	local Function is buildFieldAliasMap(IrModule is mod){
		fieldAliasKey: Map();
		local Map of IrStruct is byName: Map();
		times mod:structs:length() { (Int is si)
			local IrStruct is s: mod:structs:get(index: si);
			byName:set(key: s:name, value: s);
		}
		times mod:structs:length() { (Int is si)
			local IrStruct is s: mod:structs:get(index: si);
			local Int is nf: s:fieldNames:length();
			local Int is fi: 2;
			while { fi < nf } {
				local String is owner: s:name;
				local Int is ownerLen: nf + 1;
				local Int is ownerDepth: s:baseNames:length() + 1;
				times s:baseNames:length() { (Int is bi)
					local String is bn: s:baseNames:get(index: bi);
					if { byName:has(key: bn) } then {
						local IrStruct is bs: byName:get(key: bn, default: s);
						local Int is bnf: bs:fieldNames:length();
						local Int is bDepth: bs:baseNames:length();
						if { bnf > fi && (bnf < ownerLen || (bnf == ownerLen && bDepth < ownerDepth)) } then {
							owner: bn;
							ownerLen: bnf;
							ownerDepth: bDepth;
						}
					}
				}
				fieldAliasKey:set(key: "{{s:name}}#{{fi}}", value: "{{owner}}#{{fi}}");
				fi++;
			}
		}
		Process:mapFreeze(m: fieldAliasKey);
	}

	replace Function is runOnModule(IrModule is mod){
		if { mod:noReturnComputed } then {
			noReturnFns: mod:noReturnFns;
			noReturnComputed: true;
		} else {
			noReturnFns: PanicAnalysis:markNoReturn(mod: mod);
			noReturnComputed: true;
			Process:mapFreeze(m: noReturnFns);
		}
		buildFieldAliasMap(mod: mod);
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then { :runOnFunction(fn: fn); }
		}
	}

	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		if { mod:noReturnComputed } then {
			noReturnFns: mod:noReturnFns;
			noReturnComputed: true;
		} else {
			seedNoReturnFromMod(mod: mod);
			if { !noReturnComputed } then {
				noReturnFns: PanicAnalysis:markNoReturnScoped(mod: mod, scope: scope, threads: threads);
				noReturnComputed: true;
			}
			Process:mapFreeze(m: noReturnFns);
		}
		buildFieldAliasMap(mod: mod);
		runParallelFunctions(mod: mod, scope: scope, threads: threads);
	}

	## Returns true if [callee] is a known pure/read-only intrinsic or noreturn panic trap
	## that cannot return to mutate heap fields.
	local Function of Boolean is isReadOnlyCallee(String is callee){
		local String is bare: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
		if { RuntimeSymbols:isPanic(callee: bare) || noReturnFns:has(key: bare) } then { return true; }
		return bare == 'sqrt'
			|| bare == 'fabs'
			|| bare == 'fmin'
			|| bare == 'fmax'
			|| bare == '__spec_mem_check_ptr'
			|| bare == '__spec_mem_check_ptr_nz'
			|| bare == '__spec_mem_addr_to_obj'
			|| bare == '__spec_mem_obj_to_addr'
			|| bare == '__spec_mem_load_byte'
			|| bare == '__spec_mem_load_i8'
			|| bare == '__spec_mem_load_u8'
			|| bare == '__spec_mem_load_i32'
			|| bare == '__spec_mem_load_u32'
			|| bare == '__spec_mem_load_i64'
			|| bare == '__spec_mem_load_f32'
			|| bare == '__spec_mem_load_f64'
			|| bare == '__spec_mem_load_ptr';
	}

	## True when [blk] unconditionally calls a noreturn panic/trap function
	## and therefore cannot return to subsequent loop iterations.
	local Function of Boolean is isTrapBlock(IrBlock is blk){
		local Boolean is trap: false;
		times blk:insts:length() { (Int is ii)
			if { !trap } then {
				match blk:insts:get(index: ii) when [
					IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _rt, String is callee, [IrType] is _at, [String] is _a){
						local String is bare: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
						if { RuntimeSymbols:isPanic(callee: bare) || noReturnFns:has(key: bare) } then { trap: true; }
					},
					else: {}
				]
			}
		}
		return trap;
	}

	local Function of Boolean is isColdOrTrapBlock(IrBlock is blk){
		if { blk:isCold } then { return true; }
		return isTrapBlock(blk: blk);
	}

	## Returns true if [reg] is defined outside [inLoop] (or is a function parameter).
	local Function of Boolean is isOutside(String is reg, Map of Int is defBlock, [Boolean] is inLoop){
		if { reg == '' } then { return true; }
		if { !defBlock:has(key: reg) } then { return true; }
		local Int is bi: defBlock:get(key: reg, default: -1);
		if { bi < 0 || bi >= inLoop:length() } then { return true; }
		return !inLoop:get(index: bi);
	}

	## Inserts [inst] into [pre] immediately before its terminator instruction.
	local Function is insertBeforeTerminator(IrBlock is pre, IrInst is inst, Int is line, Int is col){
		local Int is n: pre:insts:length();
		if { n == 0 } then {
			pre:appendAt(inst: inst, line: line, col: col);
			return;
		}
		local IrInst is term: pre:insts:get(index: n - 1);
		local Int is tLine: pre:instLines:get(index: n - 1);
		local Int is tCol: pre:instCols:get(index: n - 1);
		pre:insts:set(index: n - 1, item: inst);
		pre:instLines:set(index: n - 1, item: line);
		pre:instCols:set(index: n - 1, item: col);
		pre:appendAt(inst: term, line: tLine, col: tCol);
	}

	## Scans [fn] once for defBlock, allocas, escaped allocas, and FieldPtr metadata.
	local Function is analyzeFunction(
		IrFunction is fn,
		Map of Int is defBlock,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Map of String is fieldPtrKey,
		Map of String is fieldPtrBase
	){
		times fn:params:length() { (Int is pi)
			defBlock:set(key: fn:params:get(index: pi):name, value: -1);
		}
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				local IrInst is inst: blk:insts:get(index: ii);
				local String is d: instDst(inst: inst);
				if { d != '' } then { defBlock:set(key: d, value: bi); }
				match inst when [
					IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is structName, Int is fieldIndex){
						local String is rawKey: "{{structName}}#{{fieldIndex}}";
						local String is aliasKey: if({ fieldAliasKey:has(key: rawKey) }, {
							fieldAliasKey:get(key: rawKey, default: "{{fieldIndex}}")
						}, {
							"{{fieldIndex}}"
						});
						fieldPtrKey:set(key: dst, value: aliasKey);
						fieldPtrBase:set(key: dst, value: objPtr);
					},
					else: {}
				];
			}
		}
		collectAllocasAndEscapes(fn: fn, allocTy: allocTy, escaped: escaped, i64Only: false);
	}

	## Collects SSA pointers provably non-null before [preIdx] using dominator matrix [dom].
	local Function of Map of Boolean is collectNonNullBefore(
		IrFunction is fn,
		Int is preIdx,
		[[Boolean]] is dom,
		Map of String is fieldPtrBase
	){
		local Map of Boolean is nn: Map();
		if { !fn:isCAbi && !fn:isExternal } then {
			# Collect registers compared to 'null' and used in a live CondBr so we never
			# assume non-null for any pointer that is explicitly null-checked in [fn].
			local Map of String is nullCmpPtr: Map();
			local Map of Boolean is nullTestedPtr: Map();
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is _ty){
							if { op == '==' || op == '!=' } then {
								if { rhs == 'null' } then { nullCmpPtr:set(key: dst, value: lhs); }
								if { lhs == 'null' } then { nullCmpPtr:set(key: dst, value: rhs); }
							}
						},
						IrInst:CondBr: local Function(String is cond, String is _t, String is _e){
							if { nullCmpPtr:has(key: cond) } then {
								nullTestedPtr:set(key: nullCmpPtr:get(key: cond, default: ''), value: true);
							}
						},
						else: {}
					];
				}
			}
			times fn:params:length() { (Int is pi)
				local IrParam is p: fn:params:get(index: pi);
				if { p:ty == IrType:Ptr && (p:name == '%self' || p:name:startsWith(prefix: '%p_')) && !nullTestedPtr:has(key: p:name) } then {
					nn:set(key: p:name, value: true);
				}
			}
		} else {
			if { fn:params:length() > 0 && fn:params:get(index: 0):name == '%self' } then {
				nn:set(key: '%self', value: true);
			}
		}
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			if { dom:get(index: preIdx):get(index: bi) } then {
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:AllocObj: local Function(String is dst, String is _s, String is _d){ nn:set(key: dst, value: true); },
						IrInst:InitStackObj: local Function(String is dst, String is _s){ nn:set(key: dst, value: true); },
						IrInst:Alloca: local Function(String is slot, IrType is _t){ nn:set(key: slot, value: true); },
						IrInst:AllocaStruct: local Function(String is slot, String is _s){ nn:set(key: slot, value: true); },
						IrInst:Load: local Function(String is _d, String is slot, IrType is _t){
							if { fieldPtrBase:has(key: slot) } then {
								nn:set(key: fieldPtrBase:get(key: slot, default: ''), value: true);
							}
						},
						IrInst:Store: local Function(String is slot, String is _v, IrType is _t){
							if { fieldPtrBase:has(key: slot) } then {
								nn:set(key: fieldPtrBase:get(key: slot, default: ''), value: true);
							}
						},
						else: {}
					];
				}
			}
			bi++;
		}
		return nn;
	}

	## Returns true if [inst] in block [bi] of loop [lp] is safe to hoist to [lp:preheaderIdx].
	local Function of Boolean is canHoistInst(
		IrInst is inst,
		Int is bi,
		IrLoopInfo is lp,
		Map of Int is defBlock,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Map of Boolean is writtenAllocas,
		Map of Boolean is writtenFields,
		Map of String is fieldPtrKey,
		Map of String is fieldPtrBase,
		Map of Boolean is nonNullBeforeP,
		Boolean is canHoistFields
	){
		return match(on: inst, when: [
			IrInst:ConstInt: local Function of Boolean(String is _d, Int is _v){ return true; },
			IrInst:ConstIntTy: local Function of Boolean(String is _d, Int is _v, IrType is _t){ return true; },
			IrInst:ConstFloat: local Function of Boolean(String is _d, String is _t){ return true; },
			IrInst:ConstFloat32: local Function of Boolean(String is _d, String is _t){ return true; },
			IrInst:ConstBool: local Function of Boolean(String is _d, Boolean is _v){ return true; },
			IrInst:ConstString: local Function of Boolean(String is _d, Int is _s){ return true; },
			IrInst:GlobalAddr: local Function of Boolean(String is _d, String is _g){ return true; },
			IrInst:FieldPtr: local Function of Boolean(String is _d, String is objPtr, String is _s, Int is _f){
				return isOutside(reg: objPtr, defBlock: defBlock, inLoop: lp:inLoop);
			},
			IrInst:PtrElem: local Function of Boolean(String is _d, String is basePtr, Int is _i){
				return isOutside(reg: basePtr, defBlock: defBlock, inLoop: lp:inLoop);
			},
			IrInst:BinOp: local Function of Boolean(String is _d, String is op, String is lhs, String is rhs, IrType is _ty){
				if { op == '/' || op == '%' || op == 'u/' || op == 'u%' } then { return false; }
				return isOutside(reg: lhs, defBlock: defBlock, inLoop: lp:inLoop)
					&& isOutside(reg: rhs, defBlock: defBlock, inLoop: lp:inLoop);
			},
			IrInst:UnaryOp: local Function of Boolean(String is _d, String is _op, String is operand, IrType is _ty){
				return isOutside(reg: operand, defBlock: defBlock, inLoop: lp:inLoop);
			},
			IrInst:Cmp: local Function of Boolean(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
				return isOutside(reg: lhs, defBlock: defBlock, inLoop: lp:inLoop)
					&& isOutside(reg: rhs, defBlock: defBlock, inLoop: lp:inLoop);
			},
			IrInst:IrCast: local Function of Boolean(String is _d, String is val, IrType is _ft, IrType is _tt){
				return isOutside(reg: val, defBlock: defBlock, inLoop: lp:inLoop);
			},
			IrInst:IrCastU: local Function of Boolean(String is _d, String is val, IrType is _ft, IrType is _tt){
				return isOutside(reg: val, defBlock: defBlock, inLoop: lp:inLoop);
			},
			IrInst:Load: local Function of Boolean(String is _d, String is slot, IrType is _ty){
				if { allocTy:has(key: slot) && !escaped:has(key: slot) && !writtenAllocas:has(key: slot) } then {
					return isOutside(reg: slot, defBlock: defBlock, inLoop: lp:inLoop);
				}
				if { canHoistFields && fieldPtrKey:has(key: slot) && isOutside(reg: slot, defBlock: defBlock, inLoop: lp:inLoop) } then {
					local String is fk: fieldPtrKey:get(key: slot, default: '');
					if { writtenFields:has(key: fk) } then { return false; }
					local String is baseObj: fieldPtrBase:get(key: slot, default: '');
					return bi == lp:headerIdx || nonNullBeforeP:has(key: baseObj);
				}
				return false;
			},
			else: { return false; }
		]);
	}

	## Hoists eligible instructions from a single block [bi] of [lp] into [pre]. Returns true if any hoisted.
	local Function of Boolean is hoistBlock(
		IrFunction is fn,
		Int is bi,
		IrLoopInfo is lp,
		IrBlock is pre,
		Map of Int is defBlock,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Map of Boolean is writtenAllocas,
		Map of Boolean is writtenFields,
		Map of String is fieldPtrKey,
		Map of String is fieldPtrBase,
		Map of Boolean is nonNullBeforeP,
		Boolean is canHoistFields
	){
		local IrBlock is blk: fn:blocks:get(index: bi);
		if { isColdOrTrapBlock(blk: blk) } then { return false; }
		local [IrInst] is keptInsts: [];
		local [Int] is keptLines: [];
		local [Int] is keptCols: [];
		local Boolean is blkChanged: false;
		times blk:insts:length() { (Int is ii)
			local IrInst is inst: blk:insts:get(index: ii);
			local Int is ln: blk:instLines:get(index: ii);
			local Int is cl: blk:instCols:get(index: ii);
			if { canHoistInst(
				inst: inst, bi: bi, lp: lp, defBlock: defBlock,
				allocTy: allocTy, escaped: escaped, writtenAllocas: writtenAllocas,
				writtenFields: writtenFields, fieldPtrKey: fieldPtrKey,
				fieldPtrBase: fieldPtrBase, nonNullBeforeP: nonNullBeforeP,
				canHoistFields: canHoistFields
			) } then {
				insertBeforeTerminator(pre: pre, inst: inst, line: ln, col: cl);
				local String is d: instDst(inst: inst);
				if { d != '' } then { defBlock:set(key: d, value: lp:preheaderIdx); }
				blkChanged: true;
			} else {
				keptInsts:push(item: inst);
				keptLines:push(item: ln);
				keptCols:push(item: cl);
			}
		}
		if { blkChanged } then {
			blk:insts: keptInsts;
			blk:instLines: keptLines;
			blk:instCols: keptCols;
		}
		return blkChanged;
	}

	## Scans [lp] for memory writes and opaque calls, then hoists loop-invariant instructions to preheader.
	local Function is hoistLoop(
		IrFunction is fn,
		IrLoopInfo is lp,
		[[Boolean]] is dom,
		Map of Int is defBlock,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Map of String is fieldPtrKey,
		Map of String is fieldPtrBase
	){
		local Map of Boolean is writtenAllocas: Map();
		local Map of Boolean is writtenFields: Map();
		local Boolean is hasOpaqueMemWrite: false;
		local Boolean is hasOpaqueCall: false;

		times lp:bodyBlocks:length() { (Int is k)
			local IrBlock is blk: fn:blocks:get(index: lp:bodyBlocks:get(index: k));
			if { !isTrapBlock(blk: blk) } then {
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:Store: local Function(String is slot, String is _v, IrType is _t){
							if { allocTy:has(key: slot) && !escaped:has(key: slot) } then {
								writtenAllocas:set(key: slot, value: true);
							} else {
								if { fieldPtrKey:has(key: slot) } then {
									writtenFields:set(key: fieldPtrKey:get(key: slot, default: ''), value: true);
								} else {
									hasOpaqueMemWrite: true;
								}
							}
						},
						IrInst:IrCall: local Function(
							String is _d, Boolean is _h, IrType is _rt, String is callee, [IrType] is _at, [String] is _a
						){
							if { !isReadOnlyCallee(callee: callee) } then { hasOpaqueCall: true; }
						},
						IrInst:IrCallVariadic: local Function(
							String is _d, Boolean is _h, IrType is _rt, String is _c, [IrType] is _ft, [IrType] is _at, [String] is _a
						){
							hasOpaqueCall: true;
						},
						IrInst:IndirectCall: local Function(
							String is _d, Boolean is _h, IrType is _rt, String is _fp, [IrType] is _at, [String] is _a
						){
							hasOpaqueCall: true;
						},
						IrInst:IndirectCallVariadic: local Function(
							String is _d, Boolean is _h, IrType is _rt, String is _fp, [IrType] is _ft, [IrType] is _at, [String] is _a
						){
							hasOpaqueCall: true;
						},
						IrInst:IndirectCallAbi: local Function(
							String is _d, Boolean is _h, String is _ra, String is _ro, String is _fp, [String] is _aa, [String] is _a
						){
							hasOpaqueCall: true;
						},
						IrInst:Release: local Function(String is _v){
							hasOpaqueCall: true;
						},
						else: {}
					];
				}
			}
		}

		local Boolean is canHoistFields: !hasOpaqueMemWrite && !hasOpaqueCall;
		local Map of Boolean is nonNullBeforeP: if({ canHoistFields }, {
			collectNonNullBefore(fn: fn, preIdx: lp:preheaderIdx, dom: dom, fieldPtrBase: fieldPtrBase)
		}, {
			Map()
		});
		local IrBlock is pre: fn:blocks:get(index: lp:preheaderIdx);

		local Boolean is hoistedAny: true;
		local Int is iters: 0;
		while { hoistedAny && iters < 8 } {
			hoistedAny: false;
			iters++;
			times lp:bodyBlocks:length() { (Int is k)
				if { hoistBlock(
					fn: fn, bi: lp:bodyBlocks:get(index: k), lp: lp, pre: pre,
					defBlock: defBlock, allocTy: allocTy, escaped: escaped,
					writtenAllocas: writtenAllocas, writtenFields: writtenFields,
					fieldPtrKey: fieldPtrKey, fieldPtrBase: fieldPtrBase,
					nonNullBeforeP: nonNullBeforeP, canHoistFields: canHoistFields
				) } then {
					hoistedAny: true;
				}
			}
		}
	}

	replace Function is runOnFunction(IrFunction is fn){
		if { fn:blocks:length() < 2 } then { return; }
		local Map of Int is labelIdx: buildLabelMap(fn: fn);
		local [[Int]] is preds: buildPreds(fn: fn, labelIdx: labelIdx);
		local [Boolean] is reach: computeReachable(fn: fn, labelIdx: labelIdx);
		local [[Boolean]] is dom: computeDominators(fn: fn, preds: preds, reach: reach);
		local [IrLoopInfo] is loops: findNaturalLoops(fn: fn, dom: dom, preds: preds, reach: reach);
		if { loops:length() == 0 } then { return; }

		local Map of Int is defBlock: Map();
		local Map of IrType is allocTy: Map();
		local Map of Boolean is escaped: Map();
		local Map of String is fieldPtrKey: Map();
		local Map of String is fieldPtrBase: Map();
		analyzeFunction(
			fn: fn, defBlock: defBlock, allocTy: allocTy, escaped: escaped,
			fieldPtrKey: fieldPtrKey, fieldPtrBase: fieldPtrBase
		);

		times loops:length() { (Int is li)
			hoistLoop(
				fn: fn, lp: loops:get(index: li), dom: dom, defBlock: defBlock,
				allocTy: allocTy, escaped: escaped, fieldPtrKey: fieldPtrKey, fieldPtrBase: fieldPtrBase
			);
		}
	}
}
