#! Package base:compiler:opt
#! Whole-module constant-field folding and dead-branch pruning pass over IrModule.
##
## 1. Identifies non-address-taken defined functions whose every direct call site
##    passes the same ConstInt/ConstBool literal for a parameter.
## 2. Tracks stores to every (structName, fieldIndex) across the module (excluding
##    structs with subtypes and fields whose FieldPtr escapes). When every store
##    to a field writes the same integer or boolean constant, folds all Loads of
##    that field to the constant.
## 3. Folds resulting constant comparisons and CondBrs, and prunes unreachable
##    basic blocks so downstream PoolElisionPass and IrInlinePass see the
##    simplified CFG.

Class of SpecOptimizer is ConstFieldPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrParam, IrType]],
		['base', 'struct', Map]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'const-field';
	}

	replace Function of Int is order(){
		return 17;
	}

	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	replace Function is runOnModule(IrModule is mod){
		local Map of Boolean is addrTaken: collectAddrTakenFns(mod: mod);
		local Map of Boolean is hasSubtype: collectStructsWithSubtypes(mod: mod);

		local Map of Int is paramIntVal: Map();
		local Map of Boolean is paramHasInt: Map();
		local Map of Boolean is paramBoolVal: Map();
		local Map of Boolean is paramHasBool: Map();
		local Map of Boolean is paramPoison: Map();
		local Map of Boolean is fnCalled: Map();

		collectConstCallArgs(
			mod: mod,
			addrTaken: addrTaken,
			fnCalled: fnCalled,
			paramIntVal: paramIntVal,
			paramHasInt: paramHasInt,
			paramBoolVal: paramBoolVal,
			paramHasBool: paramHasBool,
			paramPoison: paramPoison
		);

		local Map of Int is fieldIntVal: Map();
		local Map of Boolean is fieldHasInt: Map();
		local Map of Boolean is fieldBoolVal: Map();
		local Map of Boolean is fieldHasBool: Map();
		local Map of Boolean is fieldPoison: Map();

		local Int is fi: 0;
		while { fi < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:blocks:length() > 0 } then {
				scanFieldStoresInFn(
					fn: fn,
					addrTaken: addrTaken,
					fnCalled: fnCalled,
					paramIntVal: paramIntVal,
					paramHasInt: paramHasInt,
					paramBoolVal: paramBoolVal,
					paramHasBool: paramHasBool,
					paramPoison: paramPoison,
					fieldIntVal: fieldIntVal,
					fieldHasInt: fieldHasInt,
					fieldBoolVal: fieldBoolVal,
					fieldHasBool: fieldHasBool,
					fieldPoison: fieldPoison
				);
			}
			fi++;
		}

		fi: 0;
		while { fi < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:blocks:length() > 0 } then {
				local Boolean is changed: rewriteConstFieldsInFn(
					fn: fn,
					hasSubtype: hasSubtype,
					fieldIntVal: fieldIntVal,
					fieldHasInt: fieldHasInt,
					fieldBoolVal: fieldBoolVal,
					fieldHasBool: fieldHasBool,
					fieldPoison: fieldPoison
				);
				if { changed } then {
					foldAndPruneFn(fn: fn);
				}
			}
			fi++;
		}
	}

	local Function of Map of Boolean is collectAddrTakenFns(IrModule is mod){
		local Map of Boolean is taken: Map();
		taken:set(key: 'main', value: true);
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			if { st:constructFn != '' && st:constructFn != 'null' } then { taken:set(key: st:constructFn, value: true); }
			if { st:destroyFn != '' && st:destroyFn != 'null' } then { taken:set(key: st:destroyFn, value: true); }
			if { st:visitFn != '' && st:visitFn != 'null' } then { taken:set(key: st:visitFn, value: true); }
			times st:vtableFns:length() { (Int is vi)
				local String is vf: st:vtableFns:get(index: vi);
				if { vf != '' && vf != 'null' } then { taken:set(key: vf, value: true); }
			}
			times st:heldGetters:length() { (Int is hi)
				local String is hg: st:heldGetters:get(index: hi);
				if { hg != '' && hg != 'null' } then { taken:set(key: hg, value: true); }
			}
		}
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				times fn:blocks:length() { (Int is bi)
					local IrBlock is blk: fn:blocks:get(index: bi);
					times blk:insts:length() { (Int is ii)
						match blk:insts:get(index: ii) when [
							IrInst:GlobalAddr: local Function(String is _d, String is globalName){
								taken:set(key: globalName, value: true);
							},
							else: { }
						]
					}
				}
			}
		}
		return taken;
	}

	local Function of Map of Boolean is collectStructsWithSubtypes(IrModule is mod){
		local Map of Boolean is hasSub: Map();
		local Map of String is fullToShort: Map();
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			if { st:fullName != '' } then {
				fullToShort:set(key: st:fullName, value: st:name);
			}
		}
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			times st:baseNames:length() { (Int is bi)
				local String is bn: st:baseNames:get(index: bi);
				if { bn != '' } then {
					hasSub:set(key: bn, value: true);
					if { fullToShort:has(key: bn) } then {
						hasSub:set(key: fullToShort:get(key: bn, default: ''), value: true);
					}
				}
			}
		}
		return hasSub;
	}

	local Function is collectConstCallArgs(
		IrModule is mod,
		Map of Boolean is addrTaken,
		Map of Boolean is fnCalled,
		Map of Int is paramIntVal,
		Map of Boolean is paramHasInt,
		Map of Boolean is paramBoolVal,
		Map of Boolean is paramHasBool,
		Map of Boolean is paramPoison
	){
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:blocks:length() > 0 } then {
				local Map of Int is rInt: Map();
				local Map of Boolean is rHasInt: Map();
				local Map of Boolean is rBool: Map();
				local Map of Boolean is rHasBool: Map();
				seedLocalConsts(fn: fn, rInt: rInt, rHasInt: rHasInt, rBool: rBool, rHasBool: rHasBool);
				times fn:blocks:length() { (Int is bi)
					local IrBlock is blk: fn:blocks:get(index: bi);
					times blk:insts:length() { (Int is ii)
						match blk:insts:get(index: ii) when [
							IrInst:IrCall: local Function(
								String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is argTypes, [String] is args
							){
								if { !addrTaken:has(key: callee) } then {
									fnCalled:set(key: callee, value: true);
									times args:length() { (Int is ai)
										local String is k: "{{callee}}#{{ai}}";
										if { !paramPoison:has(key: k) } then {
											local String is arg: args:get(index: ai);
											local IrType is aty: argTypes:get(index: ai);
											if { aty == IrType:I64 && rHasInt:has(key: arg) } then {
												local Int is iv: rInt:get(key: arg, default: 0);
												if { paramHasInt:has(key: k) } then {
													if { paramIntVal:get(key: k, default: 0) != iv } then {
														paramPoison:set(key: k, value: true);
													}
												} else {
													paramHasInt:set(key: k, value: true);
													paramIntVal:set(key: k, value: iv);
												}
											} else {
												if { aty == IrType:I1 && rHasBool:has(key: arg) } then {
													local Boolean is bv: rBool:get(key: arg, default: false);
													if { paramHasBool:has(key: k) } then {
														if { paramBoolVal:get(key: k, default: false) != bv } then {
															paramPoison:set(key: k, value: true);
														}
													} else {
														paramHasBool:set(key: k, value: true);
														paramBoolVal:set(key: k, value: bv);
													}
												} else {
													paramPoison:set(key: k, value: true);
												}
											}
										}
									}
								}
							},
							else: { }
						]
					}
				}
			}
		}
	}

	local Function is seedLocalConsts(
		IrFunction is fn,
		Map of Int is rInt,
		Map of Boolean is rHasInt,
		Map of Boolean is rBool,
		Map of Boolean is rHasBool
	){
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:ConstInt: local Function(String is dst, Int is value){
						rHasInt:set(key: dst, value: true);
						rInt:set(key: dst, value: value);
					},
					IrInst:ConstBool: local Function(String is dst, Boolean is value){
						rHasBool:set(key: dst, value: true);
						rBool:set(key: dst, value: value);
					},
					else: { }
				]
			}
		}
	}

	local Function is propagateSlotConsts(
		IrFunction is fn,
		Map of Int is rInt,
		Map of Boolean is rHasInt,
		Map of Boolean is rBool,
		Map of Boolean is rHasBool
	){
		local Map of Boolean is localAllocas: Map();
		local Map of Int is slotInt: Map();
		local Map of Boolean is slotHasInt: Map();
		local Map of Boolean is slotBool: Map();
		local Map of Boolean is slotHasBool: Map();
		local Map of Boolean is slotPoison: Map();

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

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						if { localAllocas:has(key: slot) && !slotPoison:has(key: slot) } then {
							if { ty == IrType:I64 && rHasInt:has(key: val) } then {
								local Int is iv: rInt:get(key: val, default: 0);
								if { slotHasInt:has(key: slot) } then {
									if { slotInt:get(key: slot, default: 0) != iv } then { slotPoison:set(key: slot, value: true); }
								} else {
									slotHasInt:set(key: slot, value: true);
									slotInt:set(key: slot, value: iv);
								}
							} else {
								if { ty == IrType:I1 && rHasBool:has(key: val) } then {
									local Boolean is bv: rBool:get(key: val, default: false);
									if { slotHasBool:has(key: slot) } then {
										if { slotBool:get(key: slot, default: false) != bv } then { slotPoison:set(key: slot, value: true); }
									} else {
										slotHasBool:set(key: slot, value: true);
										slotBool:set(key: slot, value: bv);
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
						if { localAllocas:has(key: slot) && !slotPoison:has(key: slot) } then {
							if { ty == IrType:I64 && slotHasInt:has(key: slot) } then {
								rHasInt:set(key: dst, value: true);
								rInt:set(key: dst, value: slotInt:get(key: slot, default: 0));
							} else {
								if { ty == IrType:I1 && slotHasBool:has(key: slot) } then {
									rHasBool:set(key: dst, value: true);
									rBool:set(key: dst, value: slotBool:get(key: slot, default: false));
								}
							}
						}
					},
					else: { }
				]
			}
		}
	}

	local Function is poisonIfFieldPtr(String is reg, Map of String is fpKey, Map of Boolean is fieldPoison){
		if { fpKey:has(key: reg) } then {
			fieldPoison:set(key: fpKey:get(key: reg, default: ''), value: true);
		}
	}

	local Function is scanFieldStoresInFn(
		IrFunction is fn,
		Map of Boolean is addrTaken,
		Map of Boolean is fnCalled,
		Map of Int is paramIntVal,
		Map of Boolean is paramHasInt,
		Map of Boolean is paramBoolVal,
		Map of Boolean is paramHasBool,
		Map of Boolean is paramPoison,
		Map of Int is fieldIntVal,
		Map of Boolean is fieldHasInt,
		Map of Boolean is fieldBoolVal,
		Map of Boolean is fieldHasBool,
		Map of Boolean is fieldPoison
	){
		local Map of Int is rInt: Map();
		local Map of Boolean is rHasInt: Map();
		local Map of Boolean is rBool: Map();
		local Map of Boolean is rHasBool: Map();
		seedLocalConsts(fn: fn, rInt: rInt, rHasInt: rHasInt, rBool: rBool, rHasBool: rHasBool);

		if { !addrTaken:has(key: fn:name) && fnCalled:has(key: fn:name) } then {
			times fn:params:length() { (Int is pi)
				local IrParam is p: fn:params:get(index: pi);
				local String is k: "{{fn:name}}#{{pi}}";
				if { !paramPoison:has(key: k) } then {
					if { p:ty == IrType:I64 && paramHasInt:has(key: k) } then {
						rHasInt:set(key: p:name, value: true);
						rInt:set(key: p:name, value: paramIntVal:get(key: k, default: 0));
					} else {
						if { p:ty == IrType:I1 && paramHasBool:has(key: k) } then {
							rHasBool:set(key: p:name, value: true);
							rBool:set(key: p:name, value: paramBoolVal:get(key: k, default: false));
						}
					}
				}
			}
		}

		propagateSlotConsts(fn: fn, rInt: rInt, rHasInt: rHasInt, rBool: rBool, rHasBool: rHasBool);

		local Map of String is fpKey: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:FieldPtr: local Function(String is dst, String is _obj, String is structName, Int is fieldIndex){
						if { structName != '' && fieldIndex >= 2 } then {
							fpKey:set(key: dst, value: "{{structName}}#{{fieldIndex}}");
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
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						poisonIfFieldPtr(reg: val, fpKey: fpKey, fieldPoison: fieldPoison);
						if { fpKey:has(key: slot) } then {
							local String is fk: fpKey:get(key: slot, default: '');
							if { !fieldPoison:has(key: fk) } then {
								if { ty == IrType:I64 && rHasInt:has(key: val) } then {
									local Int is iv: rInt:get(key: val, default: 0);
									if { fieldHasInt:has(key: fk) } then {
										if { fieldIntVal:get(key: fk, default: 0) != iv } then { fieldPoison:set(key: fk, value: true); }
									} else {
										fieldHasInt:set(key: fk, value: true);
										fieldIntVal:set(key: fk, value: iv);
									}
								} else {
									if { ty == IrType:I1 && rHasBool:has(key: val) } then {
										local Boolean is bv: rBool:get(key: val, default: false);
										if { fieldHasBool:has(key: fk) } then {
											if { fieldBoolVal:get(key: fk, default: false) != bv } then { fieldPoison:set(key: fk, value: true); }
										} else {
											fieldHasBool:set(key: fk, value: true);
											fieldBoolVal:set(key: fk, value: bv);
										}
									} else {
										fieldPoison:set(key: fk, value: true);
									}
								}
							}
						}
					},
					IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is _c, [IrType] is _at, [String] is args){
						times args:length() { (Int is ai)
							poisonIfFieldPtr(reg: args:get(index: ai), fpKey: fpKey, fieldPoison: fieldPoison);
						}
					},
					IrInst:IndirectCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _at, [String] is args){
						poisonIfFieldPtr(reg: fp, fpKey: fpKey, fieldPoison: fieldPoison);
						times args:length() { (Int is ai)
							poisonIfFieldPtr(reg: args:get(index: ai), fpKey: fpKey, fieldPoison: fieldPoison);
						}
					},
					IrInst:IrCast: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
						poisonIfFieldPtr(reg: val, fpKey: fpKey, fieldPoison: fieldPoison);
					},
					IrInst:IrCastU: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
						poisonIfFieldPtr(reg: val, fpKey: fpKey, fieldPoison: fieldPoison);
					},
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
						if { hasVal } then { poisonIfFieldPtr(reg: val, fpKey: fpKey, fieldPoison: fieldPoison); }
					},
					else: { }
				]
			}
		}
	}

	local Function of Boolean is rewriteConstFieldsInFn(
		IrFunction is fn,
		Map of Boolean is hasSubtype,
		Map of Int is fieldIntVal,
		Map of Boolean is fieldHasInt,
		Map of Boolean is fieldBoolVal,
		Map of Boolean is fieldHasBool,
		Map of Boolean is fieldPoison
	){
		local Map of String is fpKey: Map();
		local Map of String is fpStruct: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:FieldPtr: local Function(String is dst, String is _obj, String is structName, Int is fieldIndex){
						if { structName != '' && fieldIndex >= 2 } then {
							fpKey:set(key: dst, value: "{{structName}}#{{fieldIndex}}");
							fpStruct:set(key: dst, value: structName);
						}
					},
					else: { }
				]
			}
		}

		local Boolean is changed: false;
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local IrInst is inst: blk:insts:get(index: ii);
				local IrInst is nextInst: match(on: inst, when: [
					IrInst:Load: local Function of IrInst(String is dst, String is slot, IrType is ty){
						if { fpKey:has(key: slot) } then {
							local String is sn: fpStruct:get(key: slot, default: '');
							local String is fk: fpKey:get(key: slot, default: '');
							if { !hasSubtype:has(key: sn) && !fieldPoison:has(key: fk) } then {
								if { ty == IrType:I64 && fieldHasInt:has(key: fk) } then {
									changed: true;
									return IrInst:ConstInt(dst: dst, value: fieldIntVal:get(key: fk, default: 0));
								}
								if { ty == IrType:I1 && fieldHasBool:has(key: fk) } then {
									changed: true;
									return IrInst:ConstBool(dst: dst, value: fieldBoolVal:get(key: fk, default: false));
								}
							}
						}
						return inst;
					},
					else: { return inst; }
				]);
				blk:insts:set(index: ii, item: nextInst);
				ii++;
			}
			bi++;
		}
		return changed;
	}

	local Function is foldAndPruneFn(IrFunction is fn){
		local Int is iter: 0;
		while { iter < 3 } {
			local Map of Int is rInt: Map();
			local Map of Boolean is rHasInt: Map();
			local Map of Boolean is rBool: Map();
			local Map of Boolean is rHasBool: Map();
			seedLocalConsts(fn: fn, rInt: rInt, rHasInt: rHasInt, rBool: rBool, rHasBool: rHasBool);
			if { iter > 0 } then {
				propagateSlotConsts(fn: fn, rInt: rInt, rHasInt: rHasInt, rBool: rBool, rHasBool: rHasBool);
			}

			local Int is bi: 0;
			while { bi < fn:blocks:length() } {
				local IrBlock is blk: fn:blocks:get(index: bi);
				local Int is ii: 0;
				while { ii < blk:insts:length() } {
					local IrInst is inst: blk:insts:get(index: ii);
					local IrInst is nextInst: foldSingleInst(
						inst: inst, rInt: rInt, rHasInt: rHasInt, rBool: rBool, rHasBool: rHasBool
					);
					blk:insts:set(index: ii, item: nextInst);
					ii++;
				}
				bi++;
			}

			local Int is beforeBlks: fn:blocks:length();
			pruneUnreachableBlocks(fn: fn);
			if { iter > 0 && fn:blocks:length() == beforeBlks } then {
				return;
			}
			iter++;
		}
	}

	local Function of IrInst is foldSingleInst(
		IrInst is inst,
		Map of Int is rInt,
		Map of Boolean is rHasInt,
		Map of Boolean is rBool,
		Map of Boolean is rHasBool
	){
		return match(on: inst, when: [
			IrInst:ConstInt: local Function of IrInst(String is dst, Int is value){
				rHasInt:set(key: dst, value: true);
				rInt:set(key: dst, value: value);
				return inst;
			},
			IrInst:ConstBool: local Function of IrInst(String is dst, Boolean is value){
				rHasBool:set(key: dst, value: true);
				rBool:set(key: dst, value: value);
				return inst;
			},
			IrInst:Load: local Function of IrInst(String is dst, String is _slot, IrType is ty){
				if { ty == IrType:I64 && rHasInt:has(key: dst) } then {
					return IrInst:ConstInt(dst: dst, value: rInt:get(key: dst, default: 0));
				}
				if { ty == IrType:I1 && rHasBool:has(key: dst) } then {
					return IrInst:ConstBool(dst: dst, value: rBool:get(key: dst, default: false));
				}
				return inst;
			},
			IrInst:Cmp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is _ty){
				if { rHasInt:has(key: lhs) && rHasInt:has(key: rhs) } then {
					local Int is a: rInt:get(key: lhs, default: 0);
					local Int is b: rInt:get(key: rhs, default: 0);
					local Boolean is ok: true;
					local Boolean is res: false;
					if { op == '==' } then { res: a == b; } else {
						if { op == '!=' } then { res: a != b; } else {
							if { op == '<' } then { res: a < b; } else {
								if { op == '<=' } then { res: a <= b; } else {
									if { op == '>' } then { res: a > b; } else {
										if { op == '>=' } then { res: a >= b; } else { ok: false; }
									}
								}
							}
						}
					}
					if { ok } then {
						rHasBool:set(key: dst, value: true);
						rBool:set(key: dst, value: res);
						return IrInst:ConstBool(dst: dst, value: res);
					}
				}
				if { rHasBool:has(key: lhs) && rHasBool:has(key: rhs) } then {
					local Boolean is ba: rBool:get(key: lhs, default: false);
					local Boolean is bb: rBool:get(key: rhs, default: false);
					if { op == '==' } then {
						local Boolean is eq: ba == bb;
						rHasBool:set(key: dst, value: true);
						rBool:set(key: dst, value: eq);
						return IrInst:ConstBool(dst: dst, value: eq);
					}
					if { op == '!=' } then {
						local Boolean is ne: ba != bb;
						rHasBool:set(key: dst, value: true);
						rBool:set(key: dst, value: ne);
						return IrInst:ConstBool(dst: dst, value: ne);
					}
				}
				return inst;
			},
			IrInst:CondBr: local Function of IrInst(String is cond, String is thenLabel, String is elseLabel){
				if { rHasBool:has(key: cond) } then {
					if { rBool:get(key: cond, default: false) } then {
						return IrInst:Br(target: thenLabel);
					}
					return IrInst:Br(target: elseLabel);
				}
				return inst;
			},
			else: { return inst; }
		]);
	}

	local Function is pruneUnreachableBlocks(IrFunction is fn){
		if { fn:blocks:length() <= 1 } then { return; }
		local Map of Int is blkIdx: Map();
		times fn:blocks:length() { (Int is bi)
			blkIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
		}
		local Map of Boolean is reachable: Map();
		local [Int] is queue: [0];
		reachable:set(key: '0', value: true);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local Int is bi: queue:get(index: qi);
			qi++;
			local IrBlock is blk: fn:blocks:get(index: bi);
			if { blk:insts:length() > 0 } then {
				match blk:insts:get(index: blk:insts:length() - 1) when [
					IrInst:Br: local Function(String is target){
						local Int is ti: blkIdx:get(key: target, default: -1);
						if { ti >= 0 && !reachable:has(key: "{{ti}}") } then {
							reachable:set(key: "{{ti}}", value: true);
							queue:push(item: ti);
						}
					},
					IrInst:CondBr: local Function(String is _c, String is thenLabel, String is elseLabel){
						local Int is ti: blkIdx:get(key: thenLabel, default: -1);
						if { ti >= 0 && !reachable:has(key: "{{ti}}") } then {
							reachable:set(key: "{{ti}}", value: true);
							queue:push(item: ti);
						}
						local Int is ei: blkIdx:get(key: elseLabel, default: -1);
						if { ei >= 0 && !reachable:has(key: "{{ei}}") } then {
							reachable:set(key: "{{ei}}", value: true);
							queue:push(item: ei);
						}
					},
					else: { }
				]
			}
		}

		if { reachable:length() == fn:blocks:length() } then { return; }
		local [IrBlock] is kept: [];
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			if { reachable:has(key: "{{bi}}") } then {
				kept:push(item: fn:blocks:get(index: bi));
			}
			bi++;
		}
		fn:blocks: kept;
	}
}
