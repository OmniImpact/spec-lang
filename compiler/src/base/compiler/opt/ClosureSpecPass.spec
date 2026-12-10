#! Package base:compiler:opt
#! Constant-closure specialization pass over IrModule.
##
## When a defined function is called with a SpecClosure constructed from a known
## function pointer (GlobalAddr -> spec_rt_closure_new[_arity]), clones a
## specialized copy of the callee where:
##   1. IndirectCalls through the specialized closure parameter become direct
##      IrCalls to the known target function.
##   2. Redundant spec_rt_check_closure_arity calls on that parameter are dropped.
##   3. Recursive self-calls forwarding the same closure parameter retarget the
##      specialized copy.
## This enables downstream PoolElisionPass, IrInlinePass, and LLVM inlining to
## optimize higher-order loops (e.g. quicksort comparators, filter/map/reduce).

Class of SpecOptimizer is ClosureSpecPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrParam, IrType, RuntimeSymbols]],
		['base', 'struct', Map]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'closure-spec';
	}

	replace Function of Int is order(){
		return 18;
	}

	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	replace Function is runOnModule(IrModule is mod){
		local Map of IrFunction is fnMap: Map();
		local Int is origCount: mod:functions:length();
		local Int is fi: 0;
		while { fi < origCount } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				fnMap:set(key: fn:name, value: fn);
			}
			fi++;
		}

		local Map of Boolean is createdSpecs: Map();
		local [IrFunction] is newFns: [];

		fi: 0;
		while { fi < origCount } {
			local IrFunction is caller: mod:functions:get(index: fi);
			if { !caller:isExternal && caller:blocks:length() > 0 } then {
				specializeCallsIn(
					caller: caller,
					fnMap: fnMap,
					createdSpecs: createdSpecs,
					newFns: newFns
				);
			}
			fi++;
		}

		times newFns:length() { (Int is ni)
			mod:addFunction(fn: newFns:get(index: ni));
		}
	}

	local Function is collectKnownClosures(
		IrFunction is fn,
		Map of String is clsFn,
		Map of Int is clsArity
	){
		local Map of String is globAddr: Map();
		local Map of Int is constInts: Map();
		local Map of Boolean is localAllocas: Map();

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Alloca: local Function(String is slot, IrType is _ty){
						localAllocas:set(key: slot, value: true);
					},
					IrInst:GlobalAddr: local Function(String is dst, String is globalName){
						globAddr:set(key: dst, value: globalName);
					},
					IrInst:ConstInt: local Function(String is dst, Int is value){
						constInts:set(key: dst, value: value);
					},
					IrInst:IrCall: local Function(
						String is dst, Boolean is hasDst, IrType is _rt, String is callee, [IrType] is _at, [String] is args
					){
						if { hasDst && callee == 'spec_rt_closure_new_arity' && args:length() == 4 } then {
							local String is fpReg: args:get(index: 0);
							local String is arReg: args:get(index: 3);
							if { globAddr:has(key: fpReg) && constInts:has(key: arReg) } then {
								clsFn:set(key: dst, value: globAddr:get(key: fpReg, default: ''));
								clsArity:set(key: dst, value: constInts:get(key: arReg, default: 0));
							}
						} else {
							if { hasDst && callee == 'spec_rt_closure_new' && args:length() == 3 } then {
								local String is fpReg2: args:get(index: 0);
								if { globAddr:has(key: fpReg2) } then {
									clsFn:set(key: dst, value: globAddr:get(key: fpReg2, default: ''));
									clsArity:set(key: dst, value: 0);
								}
							}
						}
					},
					else: { }
				]
			}
		}

		if { clsFn:length() == 0 } then { return; }

		# Propagate through single-value local alloca slots.
		local Map of String is slotFn: Map();
		local Map of Int is slotArity: Map();
		local Map of Boolean is slotPoison: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						if { ty == IrType:Ptr && localAllocas:has(key: slot) && !slotPoison:has(key: slot) } then {
							if { val != 'null' } then {
								if { clsFn:has(key: val) } then {
									local String is cf: clsFn:get(key: val, default: '');
									local Int is ca: clsArity:get(key: val, default: 0);
									if { slotFn:has(key: slot) } then {
										if { slotFn:get(key: slot, default: '') != cf || slotArity:get(key: slot, default: 0) != ca } then {
											slotPoison:set(key: slot, value: true);
										}
									} else {
										slotFn:set(key: slot, value: cf);
										slotArity:set(key: slot, value: ca);
									}
								} else {
									slotPoison:set(key: slot, value: true);
								}
							}
						}
					},
					else: { }
				]
			}
		}

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						if { ty == IrType:Ptr && slotFn:has(key: slot) && !slotPoison:has(key: slot) } then {
							clsFn:set(key: dst, value: slotFn:get(key: slot, default: ''));
							clsArity:set(key: dst, value: slotArity:get(key: slot, default: 0));
						}
					},
					else: { }
				]
			}
		}
	}

	local Function of Map of Boolean is collectParamClosureRegs(IrFunction is fn, String is paramName){
		local Map of Boolean is regs: Map();
		regs:set(key: paramName, value: true);

		local Map of Boolean is localAllocas: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Alloca: local Function(String is slot, IrType is _ty){
						localAllocas:set(key: slot, value: true);
					},
					else: { }
				]
			}
		}

		local Map of Boolean is slotHas: Map();
		local Map of Boolean is slotPoison: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						if { ty == IrType:Ptr && localAllocas:has(key: slot) } then {
							if { regs:has(key: val) } then {
								slotHas:set(key: slot, value: true);
							} else {
								slotPoison:set(key: slot, value: true);
							}
						}
					},
					else: { }
				]
			}
		}

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						if { ty == IrType:Ptr && slotHas:has(key: slot) && !slotPoison:has(key: slot) } then {
							regs:set(key: dst, value: true);
						}
					},
					else: { }
				]
			}
		}
		return regs;
	}

	local Function of Boolean is fnCallsParamAsClosure(IrFunction is callee, Int is paramIdx){
		if { paramIdx < 0 || paramIdx >= callee:params:length() } then { return false; }
		if { callee:params:get(index: paramIdx):ty != IrType:Ptr } then { return false; }
		local Map of Boolean is clsRegs: collectParamClosureRegs(fn: callee, paramName: callee:params:get(index: paramIdx):name);
		local Int is bi: 0;
		while { bi < callee:blocks:length() } {
			local IrBlock is blk: callee:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Boolean is hit: match(on: blk:insts:get(index: ii), when: [
					IrInst:FieldPtr: local Function of Boolean(String is _d, String is objPtr, String is structName, Int is fieldIndex){
						return structName == 'SpecClosure' && fieldIndex == 0 && clsRegs:has(key: objPtr);
					},
					else: { return false; }
				]);
				if { hit } then { return true; }
				ii++;
			}
			bi++;
		}
		return false;
	}

	local Function is specializeCallsIn(
		IrFunction is caller,
		Map of IrFunction is fnMap,
		Map of Boolean is createdSpecs,
		[IrFunction] is newFns
	){
		local Map of String is clsFn: Map();
		local Map of Int is clsArity: Map();
		collectKnownClosures(fn: caller, clsFn: clsFn, clsArity: clsArity);
		if { clsFn:length() == 0 } then { return; }

		local Int is bi: 0;
		while { bi < caller:blocks:length() } {
			local IrBlock is blk: caller:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				local IrInst is nextInst: match(on: inst, when: [
					IrInst:IrCall: local Function of IrInst(
						String is dst, Boolean is hasDst, IrType is retType, String is calleeName, [IrType] is argTypes, [String] is args
					){
						if { calleeName == caller:name || !fnMap:has(key: calleeName) } then { return inst; }
						local IrFunction is calleeFn: fnMap:get(key: calleeName, default: caller);
						if { calleeFn:blocks:length() == 0 || calleeFn:params:length() != args:length() } then { return inst; }

						local Int is matchIdx: -1;
						local String is targetName: '';
						local Int is reqArity: 0;
						local Int is ai: 0;
						while { ai < args:length() && matchIdx < 0 } {
							local String is a: args:get(index: ai);
							if { clsFn:has(key: a) } then {
								local String is tf: clsFn:get(key: a, default: '');
								if { fnMap:has(key: tf) && fnCallsParamAsClosure(callee: calleeFn, paramIdx: ai) } then {
									matchIdx: ai;
									targetName: tf;
									reqArity: clsArity:get(key: a, default: 0);
								}
							}
							ai++;
						}
						if { matchIdx < 0 } then { return inst; }

						local String is specName: "{{calleeName}}__cspec_{{matchIdx}}_{{targetName}}";
						if { !createdSpecs:has(key: specName) } then {
							createdSpecs:set(key: specName, value: true);
							local IrFunction is targetFn: fnMap:get(key: targetName, default: caller);
							local IrFunction is specFn: buildSpecializedFn(
								calleeFn: calleeFn,
								specName: specName,
								paramIdx: matchIdx,
								targetFn: targetFn,
								reqArity: reqArity
							);
							newFns:push(item: specFn);
						}
						return IrInst:IrCall(
							dst: dst, hasDst: hasDst, retType: retType, callee: specName, argTypes: argTypes, args: args
						);
					},
					else: { return inst; }
				]);
				blk:insts:set(index: ii, item: nextInst);
				ii++;
			}
			bi++;
		}
	}

	local Function of IrFunction is buildSpecializedFn(
		IrFunction is calleeFn,
		String is specName,
		Int is paramIdx,
		IrFunction is targetFn,
		Int is reqArity
	){
		local IrFunction is specFn: (name: specName, retType: calleeFn:retType);
		specFn:sourceFile: calleeFn:sourceFile;
		times calleeFn:params:length() { (Int is pi)
			local IrParam is p: calleeFn:params:get(index: pi);
			specFn:addParam(name: p:name, ty: p:ty);
		}

		local String is pName: calleeFn:params:get(index: paramIdx):name;
		local Map of Boolean is clsRegs: collectParamClosureRegs(fn: calleeFn, paramName: pName);
		local Map of Int is constInts: Map();
		local Map of Boolean is fnPtrSlots: Map();
		local Map of Boolean is fnPtrRegs: Map();

		times calleeFn:blocks:length() { (Int is bi)
			local IrBlock is blk: calleeFn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:ConstInt: local Function(String is dst, Int is value){
						constInts:set(key: dst, value: value);
					},
					IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is structName, Int is fieldIndex){
						if { structName == 'SpecClosure' && fieldIndex == 0 && clsRegs:has(key: objPtr) } then {
							fnPtrSlots:set(key: dst, value: true);
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						if { ty == IrType:Ptr && fnPtrSlots:has(key: slot) } then {
							fnPtrRegs:set(key: dst, value: true);
						}
					},
					else: { }
				]
			}
		}

		times calleeFn:blocks:length() { (Int is bi)
			local IrBlock is srcBlk: calleeFn:blocks:get(index: bi);
			local IrBlock is dstBlk: (label: srcBlk:label);
			times srcBlk:insts:length() { (Int is ii)
				local IrInst is inst: srcBlk:insts:get(index: ii);
				local Int is line: srcBlk:instLines:get(index: ii);
				local Int is col: srcBlk:instCols:get(index: ii);
				local Boolean is drop: false;
				local IrInst is outInst: match(on: inst, when: [
					IrInst:IndirectCall: local Function of IrInst(
						String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args
					){
						if { fnPtrRegs:has(key: fnPtr) && targetFn:params:length() == args:length() && targetFn:retType == retType } then {
							return IrInst:IrCall(
								dst: dst, hasDst: hasDst, retType: retType, callee: targetFn:name, argTypes: argTypes, args: args
							);
						}
						return inst;
					},
					IrInst:IrCall: local Function of IrInst(
						String is dst, Boolean is hasDst, IrType is retType, String is cname, [IrType] is argTypes, [String] is args
					){
						if { cname == RuntimeSymbols:CHECK_CLOSURE_ARITY && args:length() == 2 } then {
							local String is cObj: args:get(index: 0);
							local String is passedReg: args:get(index: 1);
							if { clsRegs:has(key: cObj) && constInts:has(key: passedReg) && constInts:get(key: passedReg, default: -1) >= reqArity } then {
								drop: true;
								return inst;
							}
						}
						if { cname == calleeFn:name && args:length() > paramIdx && clsRegs:has(key: args:get(index: paramIdx)) } then {
							return IrInst:IrCall(
								dst: dst, hasDst: hasDst, retType: retType, callee: specName, argTypes: argTypes, args: args
							);
						}
						return inst;
					},
					else: { return inst; }
				]);
				if { !drop } then {
					dstBlk:appendAt(inst: outInst, line: line, col: col);
				}
			}
			specFn:blocks:push(item: dstBlk);
		}
		return specFn;
	}
}
