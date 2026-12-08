#! Package base:compiler:opt
#! Forwarding-wrapper unwrapping pass over IrModule.
##
## Structurally detects single-block forwarding functions (parameter/constant
## setup + one direct IrCall + Ret) and unwraps direct call sites across the
## module to call the underlying target directly.

Class of SpecOptimizer is WrapperUnwrapPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType]],
		['base', 'struct', Map]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'wrapper-unwrap';
	}

	replace Function of Int is order(){
		return 30;
	}

	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	replace Function is runOnModule(IrModule is mod){
		local Map of String is wrapCallee: Map();
		local Map of IrType is wrapRetType: Map();
		local Map of Boolean is wrapHasDst: Map();
		local Map of [IrType] is wrapArgTypes: Map();
		local Map of [Int] is wrapParamIdx: Map();
		local Map of [String] is wrapConstArg: Map();
		local Map of Int is idParamIdx: Map();

		local Int is fi: 0;
		while { fi < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:name != mod:entryFunction } then {
				tryAnalyzeWrapper(
					fn: fn,
					wrapCallee: wrapCallee,
					wrapRetType: wrapRetType,
					wrapHasDst: wrapHasDst,
					wrapArgTypes: wrapArgTypes,
					wrapParamIdx: wrapParamIdx,
					wrapConstArg: wrapConstArg,
					idParamIdx: idParamIdx
				);
			}
			fi++;
		}

		if { wrapCallee:length() == 0 && idParamIdx:length() == 0 } then { return; }

		# Rewrite direct IrCall sites across all functions (fixed-point for chains).
		local Boolean is changed: true;
		local Int is round: 0;
		while { changed && round < 8 } {
			changed: false;
			fi: 0;
			while { fi < mod:functions:length() } {
				local IrFunction is fn: mod:functions:get(index: fi);
				if { !fn:isExternal } then {
					if { rewriteCallsInFunction(
						fn: fn,
						wrapCallee: wrapCallee,
						wrapRetType: wrapRetType,
						wrapHasDst: wrapHasDst,
						wrapArgTypes: wrapArgTypes,
						wrapParamIdx: wrapParamIdx,
						wrapConstArg: wrapConstArg,
						idParamIdx: idParamIdx
					) } then {
						changed: true;
					}
				}
				fi++;
			}
			round++;
		}
	}

	local Function of Boolean is sameIrType(IrType is a, IrType is b){
		return (a as String) == (b as String);
	}

	local Function is tryAnalyzeWrapper(
		IrFunction is fn,
		Map of String is wrapCallee,
		Map of IrType is wrapRetType,
		Map of Boolean is wrapHasDst,
		Map of [IrType] is wrapArgTypes,
		Map of [Int] is wrapParamIdx,
		Map of [String] is wrapConstArg,
		Map of Int is idParamIdx
	){
		if { fn:blocks:length() != 1 } then { return; }
		local IrBlock is blk: fn:blocks:get(index: 0);
		if { blk:insts:length() < 1 } then { return; }

		# Track which registers hold parameter index i or a constant literal.
		local Map of Int is regParam: Map();
		local Map of String is regConst: Map();
		local Map of Int is slotParam: Map();
		local Map of String is slotConst: Map();
		local Map of Boolean is allocas: Map();

		times fn:params:length() { (Int is pi)
			regParam:set(key: fn:params:get(index: pi):name, value: pi);
		}

		local Boolean is ok: true;
		local Boolean is sawCall: false;
		local Boolean is sawRet: false;
		local Int is retParamIdx: -1;
		local String is callDst: '';
		local Boolean is callHasDst: false;
		local IrType is callRetType: IrType:Void;
		local String is callCallee: '';
		local [IrType] is callArgTypes: [];
		local [String] is callArgs: [];

		local Int is ii: 0;
		while { ii < blk:insts:length() && ok } {
			local IrInst is inst: blk:insts:get(index: ii);
			if { sawRet } then { ok: false; } else {
				match(on: inst, when: [
					IrInst:Alloca: local Function(String is slot, IrType is ty){
						if { sawCall } then { ok: false; } else { allocas:set(key: slot, value: true); }
					},
					IrInst:ConstInt: local Function(String is dst, Int is value){
						if { sawCall } then { ok: false; } else { regConst:set(key: dst, value: (value as String)); }
					},
					IrInst:ConstFloat: local Function(String is dst, String is text){
						if { sawCall } then { ok: false; } else { regConst:set(key: dst, value: text); }
					},
					IrInst:ConstBool: local Function(String is dst, Boolean is value){
						if { sawCall } then { ok: false; } else {
							if { value } then { regConst:set(key: dst, value: '1'); } else { regConst:set(key: dst, value: '0'); }
						}
					},
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						if { sawCall || !allocas:has(key: slot) } then { ok: false; } else {
							if { regParam:has(key: val) } then {
								slotParam:set(key: slot, value: regParam:get(key: val, default: 0));
							} else { if { regConst:has(key: val) } then {
								slotConst:set(key: slot, value: regConst:get(key: val, default: ''));
							} else { ok: false; } }
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						if { sawCall } then { ok: false; } else {
							if { slotParam:has(key: slot) } then {
								regParam:set(key: dst, value: slotParam:get(key: slot, default: 0));
							} else { if { slotConst:has(key: slot) } then {
								regConst:set(key: dst, value: slotConst:get(key: slot, default: ''));
							} else { ok: false; } }
						}
					},
					IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						if { sawCall || callee == fn:name || callee == 'spec_pool_frame' || callee == 'spec_pool_release_to' } then {
							ok: false;
						} else {
							sawCall: true;
							callDst: dst;
							callHasDst: hasDst;
							callRetType: retType;
							callCallee: callee;
							callArgTypes: argTypes;
							callArgs: args;
						}
					},
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
						if { !sawCall } then {
							if { hasVal && sameIrType(a: ty, b: fn:retType) && regParam:has(key: val) } then {
								local Int is pIdx: regParam:get(key: val, default: -1);
								if { pIdx >= 0 && pIdx < fn:params:length() && sameIrType(a: fn:params:get(index: pIdx):ty, b: ty) } then {
									retParamIdx: pIdx;
									sawRet: true;
								} else {
									ok: false;
								}
							} else {
								ok: false;
							}
						} else {
							if { !sameIrType(a: ty, b: fn:retType) || !sameIrType(a: callRetType, b: fn:retType) } then {
								ok: false;
							} else {
								if { hasVal && (!callHasDst || val != callDst) } then { ok: false; }
								if { !hasVal && callHasDst } then { ok: false; }
								sawRet: true;
							}
						}
					},
					else: {
						ok: false;
					}
				]);
			}
			ii++;
		}

		if { !ok || !sawRet } then { return; }

		if { !sawCall && retParamIdx >= 0 } then {
			idParamIdx:set(key: fn:name, value: retParamIdx);
			return;
		}
		if { !sawCall } then { return; }

		# Map each argument of the inner IrCall to a caller param index or constant literal.
		local [Int] is paramIndices: [];
		local [String] is constArgs: [];
		if { !mapWrapperCallArgs(callArgs: callArgs, regParam: regParam, regConst: regConst, paramIndices: paramIndices, constArgs: constArgs) } then {
			return;
		}

		wrapCallee:set(key: fn:name, value: callCallee);
		wrapRetType:set(key: fn:name, value: callRetType);
		wrapHasDst:set(key: fn:name, value: callHasDst);
		wrapArgTypes:set(key: fn:name, value: callArgTypes);
		wrapParamIdx:set(key: fn:name, value: paramIndices);
		wrapConstArg:set(key: fn:name, value: constArgs);
	}

	local Function of Boolean is mapWrapperCallArgs(
		[String] is callArgs,
		Map of Int is regParam,
		Map of String is regConst,
		[Int] is paramIndices,
		[String] is constArgs
	){
		while([Int is ai: 0], { ai < callArgs:length() }, {
			local String is arg: callArgs:get(index: ai, default: '');
			if { regParam:has(key: arg) } then {
				paramIndices:push(item: regParam:get(key: arg, default: 0));
				constArgs:push(item: '');
			} else { if { regConst:has(key: arg) } then {
				paramIndices:push(item: -1);
				constArgs:push(item: regConst:get(key: arg, default: ''));
			} else { if { !arg:startsWith(prefix: '%') && !arg:startsWith(prefix: '@') } then {
				paramIndices:push(item: -1);
				constArgs:push(item: arg);
			} else {
				return false;
			} } }
			ai++;
		});
		return true;
	}

	local Function of Boolean is rewriteCallsInFunction(
		IrFunction is fn,
		Map of String is wrapCallee,
		Map of IrType is wrapRetType,
		Map of Boolean is wrapHasDst,
		Map of [IrType] is wrapArgTypes,
		Map of [Int] is wrapParamIdx,
		Map of [String] is wrapConstArg,
		Map of Int is idParamIdx
	){
		local Boolean is anyChanged: false;
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				local IrInst is nextInst: match(on: inst, when: [
					IrInst:IrCall: local Function of IrInst(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						if { hasDst && idParamIdx:has(key: callee) } then {
							local Int is idIdx: idParamIdx:get(key: callee, default: -1);
							if { idIdx >= 0 && idIdx < args:length() && idIdx < argTypes:length() && sameIrType(a: argTypes:get(index: idIdx), b: retType) } then {
								anyChanged: true;
								return IrInst:IrCast(
									dst: dst,
									val: args:get(index: idIdx, default: ''),
									fromType: retType,
									toType: retType
								);
							}
						}
						if { !wrapCallee:has(key: callee) } then { return inst; }
						local String is target: wrapCallee:get(key: callee, default: '');
						if { target == fn:name } then { return inst; }
						local [Int] is pIdx: wrapParamIdx:get(key: callee, default: []);
						local [String] is cArg: wrapConstArg:get(key: callee, default: []);
						local [IrType] is tTypes: wrapArgTypes:get(key: callee, default: []);
						local [String] is newArgs: [];
						local Int is ai: 0;
						while { ai < pIdx:length() } {
							local Int is idx: pIdx:get(index: ai);
							if { idx >= 0 } then {
								if { idx >= args:length() } then { return inst; }
								newArgs:push(item: args:get(index: idx, default: ''));
							} else {
								newArgs:push(item: cArg:get(index: ai));
							}
							ai++;
						}
						anyChanged: true;
						return IrInst:IrCall(
							dst: dst,
							hasDst: hasDst,
							retType: retType,
							callee: target,
							argTypes: tTypes,
							args: newArgs
						);
					},
					else: { return inst; }
				]);
				blk:insts:set(index: ii, item: nextInst);
				ii++;
			}
			bi++;
		}
		return anyChanged;
	}
}
