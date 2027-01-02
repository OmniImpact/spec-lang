#! Package base:compiler:opt
#! Whole-module constant-field folding and dead-branch pruning pass over IrModule.
##
## 1. Identifies non-address-taken defined functions whose every direct call site
##    passes the same constant (Int, Bool, Float, Float32, ConstString, or null)
##    for a parameter.
## 2. Tracks stores to every (structName, fieldIndex) across the module (excluding
##    polymorphic structs with base types or subtypes, and fields whose FieldPtr
##    escapes). When every store to a field writes the same constant value, folds
##    all non-constructor Loads of that field to the constant.
## 3. Folds resulting constant comparisons and CondBrs, and prunes unreachable
##    basic blocks so downstream PoolElisionPass and IrInlinePass see the
##    simplified CFG.

Class of SpecOptimizer is ConstFieldPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [SpecOptimizer, ConstVal]],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrParam, IrType]],
		['base', 'struct', Map],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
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
		if { mod:isLibCacheBuild || mod:isOsShardOnly } then { return; }
		local Map of Boolean is addrTaken: collectAddrTakenFns(mod: mod);
		local Map of Boolean is externStructs: collectExternStructs(mod: mod);
		local Map of Boolean is polyStructs: collectPolymorphicStructs(mod: mod, externStructs: externStructs);
		local Map of Boolean is fnCalled1: Map();
		local Map of ConstVal is paramConsts1: Map();
		collectConstCallArgsRange(
			mod: mod, addrTaken: addrTaken,
			seedCalled: Map(), seedParams: Map(),
			fnCalled: fnCalled1, paramConsts: paramConsts1,
			sIdx: 0, eIdx: mod:functions:length()
		);
		local Map of Boolean is fnCalled: Map();
		local Map of ConstVal is paramConsts: Map();
		collectConstCallArgsRange(
			mod: mod, addrTaken: addrTaken,
			seedCalled: fnCalled1, seedParams: paramConsts1,
			fnCalled: fnCalled, paramConsts: paramConsts,
			sIdx: 0, eIdx: mod:functions:length()
		);

		local Map of ConstVal is fieldConsts: scanFieldStoresRange(
			mod: mod, addrTaken: addrTaken, fnCalled: fnCalled, paramConsts: paramConsts,
			sIdx: 0, eIdx: mod:functions:length()
		);
		if { hasCalledReflectiveFieldMutator(mod: mod, fnCalled: fnCalled, addrTaken: addrTaken) } then {
			markReflectedStructsMutable(mod: mod, polyStructs: polyStructs);
		}
		rewriteRange(mod: mod, polyStructs: polyStructs, fieldConsts: fieldConsts, sIdx: 0, eIdx: mod:functions:length());
	}

	## Parallelizes constant call-arg analysis, field-store scanning, and constant-field rewriting.
	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		if { mod:isLibCacheBuild || mod:isOsShardOnly } then { return; }
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			runOnModule(mod: mod);
			return;
		}
		local Map of Boolean is addrTaken: collectAddrTakenFnsScoped(mod: mod, scope: scope, threads: threads);
		local Map of Boolean is externStructs: collectExternStructs(mod: mod);
		local Map of Boolean is polyStructs: collectPolymorphicStructs(mod: mod, externStructs: externStructs);
		Process:mapFreeze(m: addrTaken);

		local Map of Boolean is emptyCalled: Map();
		local Map of ConstVal is emptyParams: Map();
		Process:mapFreeze(m: emptyCalled);
		Process:mapFreeze(m: emptyParams);
		local Map of ConstVal is paramConsts1: collectConstCallArgsScoped(
			mod: mod, addrTaken: addrTaken, seedCalled: emptyCalled, seedParams: emptyParams,
			scope: scope, threads: threads
		);
		local Map of Boolean is fnCalled1: calledFnsFromParamConsts(paramConsts: paramConsts1);
		Process:mapFreeze(m: fnCalled1);
		Process:mapFreeze(m: paramConsts1);

		local Map of ConstVal is paramConsts: collectConstCallArgsScoped(
			mod: mod, addrTaken: addrTaken, seedCalled: fnCalled1, seedParams: paramConsts1,
			scope: scope, threads: threads
		);
		local Map of Boolean is fnCalled: calledFnsFromParamConsts(paramConsts: paramConsts);
		Process:mapFreeze(m: fnCalled);
		Process:mapFreeze(m: paramConsts);

		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of Map of ConstVal] is storeTasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			storeTasks:push(item: spawnFieldStoreWorker(
				scope: scope, mod: mod, addrTaken: addrTaken, fnCalled: fnCalled, paramConsts: paramConsts,
				sIdx: sIdx, eIdx: eIdx
			));
		}
		local Map of ConstVal is fieldConsts: Map();
		times storeTasks:length() { (Int is wi)
			local Map of ConstVal is part: storeTasks:get(index: wi):await();
			each part:keys() { (String is fk)
				mergeConst(m: fieldConsts, key: fk, val: part:get(key: fk, default: ConstVal:Poison));
			}
		}

		if { hasCalledReflectiveFieldMutator(mod: mod, fnCalled: fnCalled, addrTaken: addrTaken) } then {
			markReflectedStructsMutable(mod: mod, polyStructs: polyStructs);
		}
		Process:mapFreeze(m: polyStructs);
		Process:mapFreeze(m: fieldConsts);
		local [Task of Int] is rwTasks: [];
		curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			rwTasks:push(item: spawnRewriteWorker(
				scope: scope, mod: mod, polyStructs: polyStructs, fieldConsts: fieldConsts, sIdx: sIdx, eIdx: eIdx
			));
		}
		times rwTasks:length() { (Int is wi)
			rwTasks:get(index: wi):await();
		}
	}

	local Function of Map of Boolean is calledFnsFromParamConsts(Map of ConstVal is paramConsts){
		local Map of Boolean is called: Map();
		each paramConsts:keys() { (String is k)
			local Int is sep: k:indexOf(search: '#', default: -1);
			if { sep > 0 } then {
				called:set(key: k:substring(start: 0, end: sep), value: true);
			}
		}
		return called;
	}

	local Function of [String] is collectAddrTakenRange(IrModule is mod, Int is sIdx, Int is eIdx){
		local [String] is out: [];
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				times fn:blocks:length() { (Int is bi)
					local IrBlock is blk: fn:blocks:get(index: bi);
					times blk:insts:length() { (Int is ii)
						match blk:insts:get(index: ii) when [
							IrInst:GlobalAddr: local Function(String is _d, String is globalName){
								out:push(item: globalName);
							},
							else: { }
						]
					}
				}
			}
		}
		return out;
	}

	local Function of Task of [String] is spawnAddrTakenWorker(ThreadScope is scope, IrModule is mod, Int is sIdx, Int is eIdx){
		local >>IrModule<< is modQ: ();
		local >>ConstFieldPass<< is passQ: ();
		modQ:push(item: mod);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of [String](){
			local ConstFieldPass is p: passQ:pop(default: ConstFieldPass());
			return p:collectAddrTakenRange(mod: modQ:pop(default: IrModule()), sIdx: sIdx, eIdx: eIdx);
		});
	}

	local Function of Map of Boolean is collectAddrTakenFnsScoped(IrModule is mod, ThreadScope is scope, Int is threads){
		local Map of Boolean is taken: collectStructAddrTaken(mod: mod);
		local Int is nFn: mod:functions:length();
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of [String]] is tasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			tasks:push(item: spawnAddrTakenWorker(scope: scope, mod: mod, sIdx: sIdx, eIdx: eIdx));
		}
		times tasks:length() { (Int is wi)
			local [String] is part: tasks:get(index: wi):await();
			each part { (String is gn)
				taken:set(key: gn, value: true);
			}
		}
		return taken;
	}

	local Function of Map of ConstVal is collectConstCallArgsRangeReturn(
		IrModule is mod, Map of Boolean is addrTaken, Map of Boolean is seedCalled, Map of ConstVal is seedParams,
		Int is sIdx, Int is eIdx
	){
		local Map of Boolean is dummyCalled: Map();
		local Map of ConstVal is out: Map();
		collectConstCallArgsRange(
			mod: mod, addrTaken: addrTaken, seedCalled: seedCalled, seedParams: seedParams,
			fnCalled: dummyCalled, paramConsts: out, sIdx: sIdx, eIdx: eIdx
		);
		return out;
	}

	local Function of Task of Map of ConstVal is spawnConstCallArgsWorker(
		ThreadScope is scope, IrModule is mod, Map of Boolean is addrTaken,
		Map of Boolean is seedCalled, Map of ConstVal is seedParams, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is atQ: ();
		local >>Map of Boolean<< is scQ: ();
		local >>Map of ConstVal<< is spQ: ();
		local >>ConstFieldPass<< is passQ: ();
		modQ:push(item: mod);
		atQ:push(item: addrTaken);
		scQ:push(item: seedCalled);
		spQ:push(item: seedParams);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Map of ConstVal(){
			local ConstFieldPass is p: passQ:pop(default: ConstFieldPass());
			return p:collectConstCallArgsRangeReturn(
				mod: modQ:pop(default: IrModule()),
				addrTaken: atQ:pop(default: Map()),
				seedCalled: scQ:pop(default: Map()),
				seedParams: spQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
		});
	}

	local Function of Map of ConstVal is collectConstCallArgsScoped(
		IrModule is mod, Map of Boolean is addrTaken, Map of Boolean is seedCalled, Map of ConstVal is seedParams,
		ThreadScope is scope, Int is threads
	){
		local Int is nFn: mod:functions:length();
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of Map of ConstVal] is tasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			tasks:push(item: spawnConstCallArgsWorker(
				scope: scope, mod: mod, addrTaken: addrTaken, seedCalled: seedCalled, seedParams: seedParams,
				sIdx: sIdx, eIdx: eIdx
			));
		}
		local Map of ConstVal is merged: Map();
		times tasks:length() { (Int is wi)
			local Map of ConstVal is part: tasks:get(index: wi):await();
			each part:keys() { (String is pk)
				mergeConst(m: merged, key: pk, val: part:get(key: pk, default: ConstVal:Poison));
			}
		}
		return merged;
	}

	local Function of Map of ConstVal is scanFieldStoresRange(
		IrModule is mod, Map of Boolean is addrTaken, Map of Boolean is fnCalled, Map of ConstVal is paramConsts,
		Int is sIdx, Int is eIdx
	){
		local Map of ConstVal is fieldConsts: Map();
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:blocks:length() > 0 } then {
				scanFieldStoresInFn(
					fn: fn,
					addrTaken: addrTaken,
					fnCalled: fnCalled,
					paramConsts: paramConsts,
					fieldConsts: fieldConsts
				);
			}
		}
		return fieldConsts;
	}

	local Function of Task of Map of ConstVal is spawnFieldStoreWorker(
		ThreadScope is scope, IrModule is mod, Map of Boolean is addrTaken,
		Map of Boolean is fnCalled, Map of ConstVal is paramConsts, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is atQ: ();
		local >>Map of Boolean<< is fcQ: ();
		local >>Map of ConstVal<< is pcQ: ();
		local >>ConstFieldPass<< is passQ: ();
		modQ:push(item: mod);
		atQ:push(item: addrTaken);
		fcQ:push(item: fnCalled);
		pcQ:push(item: paramConsts);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Map of ConstVal(){
			local ConstFieldPass is p: passQ:pop(default: ConstFieldPass());
			return p:scanFieldStoresRange(
				mod: modQ:pop(default: IrModule()),
				addrTaken: atQ:pop(default: Map()),
				fnCalled: fcQ:pop(default: Map()),
				paramConsts: pcQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
		});
	}

	local Function is rewriteRange(
		IrModule is mod, Map of Boolean is polyStructs, Map of ConstVal is fieldConsts, Int is sIdx, Int is eIdx
	){
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:blocks:length() > 0 && !isConstructorFn(name: fn:name) } then {
				local Boolean is changed: rewriteConstFieldsInFn(
					fn: fn,
					polyStructs: polyStructs,
					fieldConsts: fieldConsts
				);
				if { changed } then {
					foldAndPruneFn(fn: fn);
				}
			}
		}
	}

	local Function of Task of Int is spawnRewriteWorker(
		ThreadScope is scope, IrModule is mod, Map of Boolean is polyStructs, Map of ConstVal is fieldConsts,
		Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is psQ: ();
		local >>Map of ConstVal<< is fcQ: ();
		local >>ConstFieldPass<< is passQ: ();
		modQ:push(item: mod);
		psQ:push(item: polyStructs);
		fcQ:push(item: fieldConsts);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Int(){
			local ConstFieldPass is p: passQ:pop(default: ConstFieldPass());
			p:rewriteRange(
				mod: modQ:pop(default: IrModule()),
				polyStructs: psQ:pop(default: Map()),
				fieldConsts: fcQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
			return 0;
		});
	}

	local Function of Boolean is isConstructorFn(String is name){
		return name:endsWith(suffix: '_init') || name:contains(needle: '_init_');
	}

	local Function of Boolean is constValEquals(ConstVal is a, ConstVal is b){
		return match(on: a, when: [
			ConstVal:CInt: local Function of Boolean(Int is av){
				return match(on: b, when: [
					ConstVal:CInt: local Function of Boolean(Int is bv){ return av == bv; },
					else: { return false; }
				]);
			},
			ConstVal:CBool: local Function of Boolean(Boolean is av){
				return match(on: b, when: [
					ConstVal:CBool: local Function of Boolean(Boolean is bv){ return av == bv; },
					else: { return false; }
				]);
			},
			ConstVal:CFloat: local Function of Boolean(String is at){
				return match(on: b, when: [
					ConstVal:CFloat: local Function of Boolean(String is bt){ return at == bt; },
					else: { return false; }
				]);
			},
			ConstVal:CFloat32: local Function of Boolean(String is at){
				return match(on: b, when: [
					ConstVal:CFloat32: local Function of Boolean(String is bt){ return at == bt; },
					else: { return false; }
				]);
			},
			ConstVal:CStr: local Function of Boolean(Int is aid){
				return match(on: b, when: [
					ConstVal:CStr: local Function of Boolean(Int is bid){ return aid == bid; },
					else: { return false; }
				]);
			},
			ConstVal:CNull: {
				return match(on: b, when: [
					ConstVal:CNull: { return true; },
					else: { return false; }
				]);
			},
			else: { return false; }
		]);
	}

	local Function of Boolean is isPoison(ConstVal is v){
		return match(on: v, when: [
			ConstVal:Poison: { return true; },
			else: { return false; }
		]);
	}

	local Function is mergeConst(Map of ConstVal is m, String is key, ConstVal is val){
		if { !m:has(key: key) } then {
			m:set(key: key, value: val);
			return;
		}
		local ConstVal is cur: m:get(key: key, default: ConstVal:Poison);
		if { isPoison(v: cur) } then { return; }
		if { isPoison(v: val) || !constValEquals(a: cur, b: val) } then {
			m:set(key: key, value: ConstVal:Poison);
		}
	}

	local Function of ConstVal is resolveRegConst(String is reg, IrType is ty, Map of ConstVal is rConsts){
		if { ty == IrType:Ptr && reg == 'null' } then { return ConstVal:CNull; }
		if { rConsts:has(key: reg) } then {
			local ConstVal is cv: rConsts:get(key: reg, default: ConstVal:Poison);
			if { constMatchesType(cv: cv, ty: ty) } then { return cv; }
		}
		return ConstVal:Poison;
	}

	local Function of Boolean is constMatchesType(ConstVal is cv, IrType is ty){
		return match(on: cv, when: [
			ConstVal:CInt: local Function of Boolean(Int is _v){ return ty == IrType:I64 || ty == IrType:I32 || ty == IrType:I8; },
			ConstVal:CBool: local Function of Boolean(Boolean is _v){ return ty == IrType:I1; },
			ConstVal:CFloat: local Function of Boolean(String is _t){ return ty == IrType:F64; },
			ConstVal:CFloat32: local Function of Boolean(String is _t){ return ty == IrType:F32; },
			ConstVal:CStr: local Function of Boolean(Int is _id){ return ty == IrType:Ptr; },
			ConstVal:CNull: { return ty == IrType:Ptr; },
			else: { return false; }
		]);
	}

	local Function of IrInst is materializeConst(String is dst, IrType is ty, ConstVal is cv, IrInst is fallback){
		return match(on: cv, when: [
			ConstVal:CInt: local Function of IrInst(Int is v){
				if { ty == IrType:I64 } then { return IrInst:ConstInt(dst: dst, value: v); }
				if { ty == IrType:I32 || ty == IrType:I8 } then { return IrInst:ConstIntTy(dst: dst, value: v, ty: ty); }
				return fallback;
			},
			ConstVal:CBool: local Function of IrInst(Boolean is v){
				if { ty == IrType:I1 } then { return IrInst:ConstBool(dst: dst, value: v); }
				return fallback;
			},
			ConstVal:CFloat: local Function of IrInst(String is text){
				if { ty == IrType:F64 } then { return IrInst:ConstFloat(dst: dst, text: text); }
				return fallback;
			},
			ConstVal:CFloat32: local Function of IrInst(String is text){
				if { ty == IrType:F32 } then { return IrInst:ConstFloat32(dst: dst, text: text); }
				return fallback;
			},
			ConstVal:CStr: local Function of IrInst(Int is strId){
				if { ty == IrType:Ptr } then { return IrInst:ConstString(dst: dst, strId: strId); }
				return fallback;
			},
			ConstVal:CNull: {
				if { ty == IrType:Ptr } then {
					return IrInst:IrCast(dst: dst, val: '0', fromType: IrType:I64, toType: IrType:Ptr);
				}
				return fallback;
			},
			else: { return fallback; }
		]);
	}

	local Function of Map of Boolean is collectStructAddrTaken(IrModule is mod){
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
		return taken;
	}

	local Function of Map of Boolean is collectAddrTakenFns(IrModule is mod){
		local Map of Boolean is taken: collectStructAddrTaken(mod: mod);
		local [String] is globals: collectAddrTakenRange(mod: mod, sIdx: 0, eIdx: mod:functions:length());
		each globals { (String is gn)
			taken:set(key: gn, value: true);
		}
		return taken;
	}

	local Function of Map of Boolean is collectExternStructs(IrModule is mod){
		local Map of Boolean is extFns: Map();
		each mod:functions { (IrFunction is ef)
			if { ef:isExternal } then {
				extFns:set(key: ef:name, value: true);
			}
		}
		local Map of Boolean is extStructs: Map();
		if { extFns:length() == 0 } then { return extStructs; }
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local String is pfx: st:name . '_';
			local Boolean is isExt: false;
			if { st:constructFn != '' && st:constructFn != 'null' && extFns:has(key: st:constructFn) } then {
				isExt: true;
			}
			local Int is vi: 0;
			while { !isExt && vi < st:vtableFns:length() } {
				local String is vf: st:vtableFns:get(index: vi);
				if { vf:startsWith(prefix: pfx) && extFns:has(key: vf) } then {
					isExt: true;
				}
				vi++;
			}
			if { !isExt } then {
				each mod:functions { (IrFunction is ef)
					if { !isExt && ef:isExternal && ef:name:startsWith(prefix: pfx) } then {
						isExt: true;
					}
				}
			}
			if { isExt } then {
				extStructs:set(key: st:name, value: true);
				if { st:fullName != '' } then {
					extStructs:set(key: st:fullName, value: true);
				}
			}
		}
		return extStructs;
	}

	local Function of Map of Boolean is collectPolymorphicStructs(IrModule is mod, Map of Boolean is externStructs){
		local Map of Boolean is poly: Map();
		local Map of String is fullToShort: Map();
		local Map of Int is fieldCountByKey: Map();
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local Int is fc: st:fieldNames:length();
			fieldCountByKey:set(key: st:name, value: fc);
			if { st:fullName != '' } then {
				fullToShort:set(key: st:fullName, value: st:name);
				fieldCountByKey:set(key: st:fullName, value: fc);
			}
			if { externStructs:has(key: st:name) } then {
				poly:set(key: st:name, value: true);
				if { st:fullName != '' } then {
					poly:set(key: st:fullName, value: true);
				}
			}
		}
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local Boolean is hasFieldBearingBase: false;
			times st:baseNames:length() { (Int is bi)
				local String is bn: st:baseNames:get(index: bi);
				if { bn != '' } then {
					poly:set(key: bn, value: true);
					if { fullToShort:has(key: bn) } then {
						poly:set(key: fullToShort:get(key: bn, default: ''), value: true);
					}
					if { fieldCountByKey:get(key: bn, default: 3) > 2 } then {
						hasFieldBearingBase: true;
					}
				}
			}
			if { hasFieldBearingBase } then {
				poly:set(key: st:name, value: true);
				if { st:fullName != '' } then {
					poly:set(key: st:fullName, value: true);
				}
			}
		}
		return poly;
	}

	local Function of Boolean is hasCalledReflectiveFieldMutator(
		IrModule is mod,
		Map of Boolean is fnCalled,
		Map of Boolean is addrTaken
	){
		local Boolean is found: false;
		each mod:functions { (IrFunction is fn)
			if { !found && !fn:isExternal && (fnCalled:has(key: fn:name) || addrTaken:has(key: fn:name)) } then {
				local Boolean is readsFieldMeta: false;
				local Boolean is writesRawMem: false;
				each fn:blocks { (IrBlock is blk)
					each blk:insts { (IrInst is inst)
						match inst when [
							IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _rt, String is callee, [IrType] is _at, [String] is _a){
								if { callee:endsWith(suffix: '_findFieldMeta') } then { readsFieldMeta: true; }
								if { callee:startsWith(prefix: '__spec_mem_store_') } then { writesRawMem: true; }
							},
							else: {}
						]
					}
				}
				if { readsFieldMeta && writesRawMem } then {
					found: true;
				}
			}
		}
		return found;
	}

	local Function is markReflectedStructsMutable(IrModule is mod, Map of Boolean is polyStructs){
		each mod:structs { (IrStruct is st)
			if { st:metaFieldNames:length() > 0 } then {
				polyStructs:set(key: st:name, value: true);
				if { st:fullName != '' } then {
					polyStructs:set(key: st:fullName, value: true);
				}
			}
		}
	}

	local Function is seedLocalConsts(IrFunction is fn, Map of ConstVal is rConsts){
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:ConstInt: local Function(String is dst, Int is value){
						rConsts:set(key: dst, value: ConstVal:CInt(v: value));
					},
					IrInst:ConstIntTy: local Function(String is dst, Int is value, IrType is _ty){
						rConsts:set(key: dst, value: ConstVal:CInt(v: value));
					},
					IrInst:ConstBool: local Function(String is dst, Boolean is value){
						rConsts:set(key: dst, value: ConstVal:CBool(v: value));
					},
					IrInst:ConstFloat: local Function(String is dst, String is text){
						rConsts:set(key: dst, value: ConstVal:CFloat(text: text));
					},
					IrInst:ConstFloat32: local Function(String is dst, String is text){
						rConsts:set(key: dst, value: ConstVal:CFloat32(text: text));
					},
					IrInst:ConstString: local Function(String is dst, Int is strId){
						rConsts:set(key: dst, value: ConstVal:CStr(strId: strId));
					},
					IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
						if { fromType == IrType:I64 && toType == IrType:Ptr && val == '0' } then {
							rConsts:set(key: dst, value: ConstVal:CNull);
						}
					},
					else: { }
				]
			}
		}
	}

	local Function is seedParamConsts(
		IrFunction is fn,
		Map of Boolean is addrTaken,
		Map of Boolean is fnCalled,
		Map of ConstVal is paramConsts,
		Map of ConstVal is rConsts
	){
		if { addrTaken:has(key: fn:name) || !fnCalled:has(key: fn:name) } then { return; }
		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			local String is k: "{{fn:name}}#{{pi}}";
			if { paramConsts:has(key: k) } then {
				local ConstVal is cv: paramConsts:get(key: k, default: ConstVal:Poison);
				if { !isPoison(v: cv) && constMatchesType(cv: cv, ty: p:ty) } then {
					rConsts:set(key: p:name, value: cv);
				}
			}
		}
	}

	local Function is collectConstCallArgsRange(
		IrModule is mod,
		Map of Boolean is addrTaken,
		Map of Boolean is seedCalled,
		Map of ConstVal is seedParams,
		Map of Boolean is fnCalled,
		Map of ConstVal is paramConsts,
		Int is sIdx,
		Int is eIdx
	){
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:blocks:length() > 0 } then {
				local Map of ConstVal is rConsts: Map();
				seedLocalConsts(fn: fn, rConsts: rConsts);
				seedParamConsts(fn: fn, addrTaken: addrTaken, fnCalled: seedCalled, paramConsts: seedParams, rConsts: rConsts);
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
										local ConstVal is cv: resolveRegConst(
											reg: args:get(index: ai), ty: argTypes:get(index: ai), rConsts: rConsts
										);
										mergeConst(m: paramConsts, key: "{{callee}}#{{ai}}", val: cv);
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

	local Function is propagateSlotConsts(IrFunction is fn, Map of ConstVal is rConsts){
		local Map of Boolean is localAllocas: Map();
		local Map of ConstVal is slotConsts: Map();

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
						if { localAllocas:has(key: slot) } then {
							local ConstVal is cv: resolveRegConst(reg: val, ty: ty, rConsts: rConsts);
							mergeConst(m: slotConsts, key: slot, val: cv);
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
						if { localAllocas:has(key: slot) && slotConsts:has(key: slot) } then {
							local ConstVal is cv: slotConsts:get(key: slot, default: ConstVal:Poison);
							if { !isPoison(v: cv) && constMatchesType(cv: cv, ty: ty) } then {
								rConsts:set(key: dst, value: cv);
							}
						}
					},
					else: { }
				]
			}
		}
	}

	local Function is poisonIfFieldPtr(String is reg, Map of String is fpKey, Map of ConstVal is fieldConsts){
		if { fpKey:has(key: reg) } then {
			fieldConsts:set(key: fpKey:get(key: reg, default: ''), value: ConstVal:Poison);
		}
	}

	local Function is scanFieldStoresInFn(
		IrFunction is fn,
		Map of Boolean is addrTaken,
		Map of Boolean is fnCalled,
		Map of ConstVal is paramConsts,
		Map of ConstVal is fieldConsts
	){
		local Map of ConstVal is rConsts: Map();
		seedLocalConsts(fn: fn, rConsts: rConsts);
		seedParamConsts(fn: fn, addrTaken: addrTaken, fnCalled: fnCalled, paramConsts: paramConsts, rConsts: rConsts);

		propagateSlotConsts(fn: fn, rConsts: rConsts);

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
						poisonIfFieldPtr(reg: val, fpKey: fpKey, fieldConsts: fieldConsts);
						if { fpKey:has(key: slot) } then {
							local String is fk: fpKey:get(key: slot, default: '');
							local ConstVal is cv: resolveRegConst(reg: val, ty: ty, rConsts: rConsts);
							mergeConst(m: fieldConsts, key: fk, val: cv);
						}
					},
					IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is _c, [IrType] is _at, [String] is args){
						times args:length() { (Int is ai)
							poisonIfFieldPtr(reg: args:get(index: ai), fpKey: fpKey, fieldConsts: fieldConsts);
						}
					},
					IrInst:IrCallVariadic: local Function(
						String is _d, Boolean is _hd, IrType is _rt, String is _c,
						[IrType] is _ft, [IrType] is _at, [String] is args
					){
						times args:length() { (Int is ai)
							poisonIfFieldPtr(reg: args:get(index: ai), fpKey: fpKey, fieldConsts: fieldConsts);
						}
					},
					IrInst:IndirectCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _at, [String] is args){
						poisonIfFieldPtr(reg: fp, fpKey: fpKey, fieldConsts: fieldConsts);
						times args:length() { (Int is ai)
							poisonIfFieldPtr(reg: args:get(index: ai), fpKey: fpKey, fieldConsts: fieldConsts);
						}
					},
					IrInst:IndirectCallVariadic: local Function(
						String is _d, Boolean is _hd, IrType is _rt, String is fp,
						[IrType] is _ft, [IrType] is _at, [String] is args
					){
						poisonIfFieldPtr(reg: fp, fpKey: fpKey, fieldConsts: fieldConsts);
						times args:length() { (Int is ai)
							poisonIfFieldPtr(reg: args:get(index: ai), fpKey: fpKey, fieldConsts: fieldConsts);
						}
					},
					IrInst:IndirectCallAbi: local Function(
						String is _d, Boolean is _hd, String is _ra, String is retOutPtr,
						String is fp, [String] is _aa, [String] is args
					){
						if { retOutPtr != '' } then { poisonIfFieldPtr(reg: retOutPtr, fpKey: fpKey, fieldConsts: fieldConsts); }
						poisonIfFieldPtr(reg: fp, fpKey: fpKey, fieldConsts: fieldConsts);
						times args:length() { (Int is ai)
							poisonIfFieldPtr(reg: args:get(index: ai), fpKey: fpKey, fieldConsts: fieldConsts);
						}
					},
					IrInst:IrCast: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
						poisonIfFieldPtr(reg: val, fpKey: fpKey, fieldConsts: fieldConsts);
					},
					IrInst:IrCastU: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
						poisonIfFieldPtr(reg: val, fpKey: fpKey, fieldConsts: fieldConsts);
					},
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
						if { hasVal } then { poisonIfFieldPtr(reg: val, fpKey: fpKey, fieldConsts: fieldConsts); }
					},
					else: { }
				]
			}
		}
	}

	local Function of Boolean is rewriteConstFieldsInFn(
		IrFunction is fn,
		Map of Boolean is polyStructs,
		Map of ConstVal is fieldConsts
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
							if { !polyStructs:has(key: sn) && fieldConsts:has(key: fk) } then {
								local ConstVal is cv: fieldConsts:get(key: fk, default: ConstVal:Poison);
								if { !isPoison(v: cv) && constMatchesType(cv: cv, ty: ty) } then {
									changed: true;
									return materializeConst(dst: dst, ty: ty, cv: cv, fallback: inst);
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
			local Map of ConstVal is rConsts: Map();
			seedLocalConsts(fn: fn, rConsts: rConsts);
			if { iter > 0 } then {
				propagateSlotConsts(fn: fn, rConsts: rConsts);
			}

			local Int is bi: 0;
			while { bi < fn:blocks:length() } {
				local IrBlock is blk: fn:blocks:get(index: bi);
				local Int is ii: 0;
				while { ii < blk:insts:length() } {
					local IrInst is inst: blk:insts:get(index: ii);
					local IrInst is nextInst: foldSingleInst(inst: inst, rConsts: rConsts);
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

	local Function of IrInst is foldSingleInst(IrInst is inst, Map of ConstVal is rConsts){
		return match(on: inst, when: [
			IrInst:Load: local Function of IrInst(String is dst, String is _slot, IrType is ty){
				if { rConsts:has(key: dst) } then {
					local ConstVal is cv: rConsts:get(key: dst, default: ConstVal:Poison);
					if { !isPoison(v: cv) && constMatchesType(cv: cv, ty: ty) } then {
						return materializeConst(dst: dst, ty: ty, cv: cv, fallback: inst);
					}
				}
				return inst;
			},
			IrInst:Cmp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return foldCmp(inst: inst, dst: dst, op: op, lhs: lhs, rhs: rhs, ty: ty, rConsts: rConsts);
			},
			IrInst:CondBr: local Function of IrInst(String is cond, String is thenLabel, String is elseLabel){
				if { rConsts:has(key: cond) } then {
					return match(on: rConsts:get(key: cond, default: ConstVal:Poison), when: [
						ConstVal:CBool: local Function of IrInst(Boolean is bv){
							return if({ bv }, { IrInst:Br(target: thenLabel) }, { IrInst:Br(target: elseLabel) });
						},
						else: { return inst; }
					]);
				}
				return inst;
			},
			else: { return inst; }
		]);
	}

	local Function of IrInst is foldCmp(
		IrInst is inst, String is dst, String is op, String is lhs, String is rhs, IrType is ty, Map of ConstVal is rConsts
	){
		local ConstVal is lv: resolveRegConst(reg: lhs, ty: ty, rConsts: rConsts);
		local ConstVal is rv: resolveRegConst(reg: rhs, ty: ty, rConsts: rConsts);
		if { isPoison(v: lv) || isPoison(v: rv) } then { return inst; }

		if { ty == IrType:Ptr && (op == '==' || op == '!=') } then {
			local Boolean is eq: constValEquals(a: lv, b: rv);
			local Boolean is res: if({ op == '==' }, { eq }, { !eq });
			rConsts:set(key: dst, value: ConstVal:CBool(v: res));
			return IrInst:ConstBool(dst: dst, value: res);
		}
		if { ty == IrType:I1 && (op == '==' || op == '!=') } then {
			local Boolean is eq2: constValEquals(a: lv, b: rv);
			local Boolean is res2: if({ op == '==' }, { eq2 }, { !eq2 });
			rConsts:set(key: dst, value: ConstVal:CBool(v: res2));
			return IrInst:ConstBool(dst: dst, value: res2);
		}
		return match(on: lv, when: [
			ConstVal:CInt: local Function of IrInst(Int is a){
				return match(on: rv, when: [
					ConstVal:CInt: local Function of IrInst(Int is b){
						local Boolean is ok: true;
						local Boolean is res3: false;
						if { op == '==' } then { res3: a == b; } else {
							if { op == '!=' } then { res3: a != b; } else {
								if { op == '<' } then { res3: a < b; } else {
									if { op == '<=' } then { res3: a <= b; } else {
										if { op == '>' } then { res3: a > b; } else {
											if { op == '>=' } then { res3: a >= b; } else { ok: false; }
										}
									}
								}
							}
						}
						if { ok } then {
							rConsts:set(key: dst, value: ConstVal:CBool(v: res3));
							return IrInst:ConstBool(dst: dst, value: res3);
						}
						return inst;
					},
					else: { return inst; }
				]);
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
