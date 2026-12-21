#! Package base:compiler:opt
#! Marks small acyclic non-recursive functions (<= 40 IR instructions) and
#! hot allocator fast-paths for inlining on IrFunction.

Class of SpecOptimizer is InlineHintPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ast', ContractMethod],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrType]],
		['base', 'struct', Map]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'inline-hint';
	}

	replace Function of Int is order(){
		return 35;
	}

	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	local Function of Boolean is blockCallsFn(IrBlock is blk, String is fnName){
		local Int is ii: 0;
		while { ii < blk:insts:length() } {
			local Boolean is hit: match(on: blk:insts:get(index: ii), when: [
				IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
					return callee == fnName;
				},
				else: { return false; }
			]);
			if { hit } then { return true; }
			ii++;
		}
		return false;
	}

	local Function of Boolean is isAcyclicNonRecursive(IrFunction is fn){
		local Map of Int is blkIdx: Map();
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			blkIdx:set(key: blk:label, value: bi);
			if { blockCallsFn(blk: blk, fnName: fn:name) } then { return false; }
			bi++;
		}
		bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is n: blk:insts:length();
			if { n > 0 } then {
				local Boolean is backedge: match(on: blk:insts:get(index: n - 1), when: [
					IrInst:Br: local Function of Boolean(String is target){
						return blkIdx:get(key: target, default: 0) <= bi;
					},
					IrInst:CondBr: local Function of Boolean(String is cond, String is thenLabel, String is elseLabel){
						return blkIdx:get(key: thenLabel, default: 0) <= bi || blkIdx:get(key: elseLabel, default: 0) <= bi;
					},
					else: { return false; }
				]);
				if { backedge } then { return false; }
			}
			bi++;
		}
		return true;
	}

	local Function of Boolean is isIntrinsicLeaf(IrFunction is fn){
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Boolean is ok: match(on: blk:insts:get(index: ii), when: [
					IrInst:AllocObj: local Function of Boolean(String is dst, String is structName, String is destroyFn){
						return false;
					},
					IrInst:IndirectCall: local Function of Boolean(
						String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args
					){
						return false;
					},
					IrInst:IndirectCallVariadic: local Function of Boolean(
						String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
						[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
					){
						return false;
					},
					IrInst:IndirectCallAbi: local Function of Boolean(
						String is _d, Boolean is _hd, String is _ra, String is _ro,
						String is _fp, [String] is _aa, [String] is _a
					){
						return false;
					},
					IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						return callee:startsWith(prefix: '__spec_') || callee:startsWith(prefix: 'spec_');
					},
					else: { return true; }
				]);
				if { !ok } then { return false; }
				ii++;
			}
			bi++;
		}
		return true;
	}

	local Function of Boolean is hasNoAllocOrIndirect(IrFunction is fn){
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Boolean is ok: match(on: blk:insts:get(index: ii), when: [
					IrInst:AllocObj: local Function of Boolean(String is _d, String is _s, String is _df){
						return false;
					},
					IrInst:IndirectCall: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is _fp, [IrType] is _at, [String] is _a
					){
						return false;
					},
					IrInst:IndirectCallVariadic: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is _fp,
						[IrType] is _ft, [IrType] is _at, [String] is _a
					){
						return false;
					},
					IrInst:IndirectCallAbi: local Function of Boolean(
						String is _d, Boolean is _hd, String is _ra, String is _ro,
						String is _fp, [String] is _aa, [String] is _a
					){
						return false;
					},
					else: { return true; }
				]);
				if { !ok } then { return false; }
				ii++;
			}
			bi++;
		}
		return true;
	}

	local Function of Int is countInsts(IrFunction is fn){
		local Int is total: 0;
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			total: total + fn:blocks:get(index: bi):insts:length();
			bi++;
		}
		return total;
	}

	local Function of Boolean is isContractMethodName(String is nm){
		local Boolean is hit: false;
		each ContractMethod:values() { (ContractMethod is cm)
			if { cm:value() == nm } then { hit: true; }
		}
		return hit;
	}

	replace Function is runOnModule(IrModule is mod){
		local Map of Boolean is modelFnSet: Map();
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local Int is userFields: st:fieldNames:length() - 2;
			if { userFields < 0 } then { userFields: 0; }
			local Int is userMethods: 0;
			each st:metaMethodNames { (String is umName)
				if { !isContractMethodName(nm: umName) } then {
					userMethods++;
				}
			}
			if { userFields > 0 && userFields >= userMethods } then {
				each st:metaMethodFns { (String is mf)
					if { mf != '' && mf != 'null' } then { modelFnSet:set(key: mf, value: true); }
				}
				each st:vtableFns { (String is vf)
					if { vf != '' && vf != 'null' } then { modelFnSet:set(key: vf, value: true); }
				}
			}
		}

		local Map of Int is callSiteCount: Map();
		times mod:functions:length() { (Int is cfi)
			local IrFunction is cfn: mod:functions:get(index: cfi);
			if { !cfn:isExternal } then {
				times cfn:blocks:length() { (Int is cbi)
					local IrBlock is cblk: cfn:blocks:get(index: cbi);
					times cblk:insts:length() { (Int is cii)
						match cblk:insts:get(index: cii) when [
							IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _a){
								callSiteCount:set(key: callee, value: callSiteCount:get(key: callee, default: 0) + 1);
							},
							else: {}
						]
					}
				}
			}
		}

		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:blocks:length() > 0 && fn:name != 'main' && fn:name != 'Arc_destroyObj' && fn:name != 'Arc_release' && fn:name != 'spec_is_subclass_of' } then {
				local Int is instCount: countInsts(fn: fn);
				local Boolean is acyclic: isAcyclicNonRecursive(fn: fn);
				if { acyclic } then {
					local Boolean is isSingleBlock: fn:blocks:length() == 1;
					local Boolean is isModelFn: modelFnSet:has(key: fn:name);
					local Boolean is isLeaf: isIntrinsicLeaf(fn: fn);
					local Int is callers: callSiteCount:get(key: fn:name, default: 0);
					local Boolean is smallHot: instCount <= 40 && (isSingleBlock || isModelFn || isLeaf);
					local Boolean is pureLookup: instCount <= 80 && isLeaf;
					local Boolean is fewCallerFast: instCount <= 160 && callers >= 1 && callers <= 2 && hasNoAllocOrIndirect(fn: fn);
					if { smallHot || pureLookup || fewCallerFast } then {
						fn:alwaysInline: true;
					}
				}
			}
		}
	}
}
