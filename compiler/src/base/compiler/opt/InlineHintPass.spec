#! Package base:compiler:opt
#! Marks small acyclic non-recursive functions (<= 40 IR instructions) and
#! hot allocator fast-paths for inlining on IrFunction.

Class of SpecOptimizer is InlineHintPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ast', ContractMethod],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrType]],
		['base', 'struct', Map],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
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

	local Function of Map of Boolean is buildModelFnSet(IrModule is mod){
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
		return modelFnSet;
	}

	local Function of Map of Int is countCallSitesRange(IrModule is mod, Int is sIdx, Int is eIdx){
		local Map of Int is counts: Map();
		range sIdx eIdx { (Int is cfi)
			local IrFunction is cfn: mod:functions:get(index: cfi);
			if { !cfn:isExternal } then {
				times cfn:blocks:length() { (Int is cbi)
					local IrBlock is cblk: cfn:blocks:get(index: cbi);
					times cblk:insts:length() { (Int is cii)
						match cblk:insts:get(index: cii) when [
							IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _a){
								counts:set(key: callee, value: counts:get(key: callee, default: 0) + 1);
							},
							else: {}
						]
					}
				}
			}
		}
		return counts;
	}

	local Function is markHintsRange(
		IrModule is mod, Map of Boolean is modelFnSet, Map of Int is callSiteCount, Int is sIdx, Int is eIdx
	){
		range sIdx eIdx { (Int is fi)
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

	local Function of Task of Map of Int is spawnCallCountWorker(ThreadScope is scope, IrModule is mod, Int is sIdx, Int is eIdx){
		local >>IrModule<< is modQ: ();
		local >>InlineHintPass<< is passQ: ();
		modQ:push(item: mod);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Map of Int(){
			local InlineHintPass is p: passQ:pop(default: InlineHintPass());
			return p:countCallSitesRange(mod: modQ:pop(default: IrModule()), sIdx: sIdx, eIdx: eIdx);
		});
	}

	local Function of Task of Int is spawnMarkHintsWorker(
		ThreadScope is scope, IrModule is mod, Map of Boolean is modelFnSet, Map of Int is callSiteCount, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is mfQ: ();
		local >>Map of Int<< is ccQ: ();
		local >>InlineHintPass<< is passQ: ();
		modQ:push(item: mod);
		mfQ:push(item: modelFnSet);
		ccQ:push(item: callSiteCount);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Int(){
			local InlineHintPass is p: passQ:pop(default: InlineHintPass());
			p:markHintsRange(
				mod: modQ:pop(default: IrModule()),
				modelFnSet: mfQ:pop(default: Map()),
				callSiteCount: ccQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
			return 0;
		});
	}

	replace Function is runOnModule(IrModule is mod){
		local Map of Boolean is modelFnSet: buildModelFnSet(mod: mod);
		local Map of Int is callSiteCount: countCallSitesRange(mod: mod, sIdx: 0, eIdx: mod:functions:length());
		markHintsRange(mod: mod, modelFnSet: modelFnSet, callSiteCount: callSiteCount, sIdx: 0, eIdx: mod:functions:length());
	}

	## Parallelizes call-site counting and alwaysInline classification across [threads] workers.
	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			runOnModule(mod: mod);
			return;
		}
		local Map of Boolean is modelFnSet: buildModelFnSet(mod: mod);
		Process:mapFreeze(m: modelFnSet);

		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of Map of Int] is countTasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			countTasks:push(item: spawnCallCountWorker(scope: scope, mod: mod, sIdx: sIdx, eIdx: eIdx));
		}
		local Map of Int is callSiteCount: Map();
		times countTasks:length() { (Int is wi)
			local Map of Int is part: countTasks:get(index: wi):await();
			each part:keys() { (String is k)
				callSiteCount:set(key: k, value: callSiteCount:get(key: k, default: 0) + part:get(key: k, default: 0));
			}
		}
		Process:mapFreeze(m: callSiteCount);

		local [Task of Int] is markTasks: [];
		curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			markTasks:push(item: spawnMarkHintsWorker(
				scope: scope, mod: mod, modelFnSet: modelFnSet, callSiteCount: callSiteCount, sIdx: sIdx, eIdx: eIdx
			));
		}
		times markTasks:length() { (Int is wi)
			markTasks:get(index: wi):await();
		}
	}
}
