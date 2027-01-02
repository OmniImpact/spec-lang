#! Package tests:compiler:codegen
#! Unit tests for .meta unwind/non-escaping soundness and field-initializer unwind propagation.

Class of SpecUnitTest is TestMetaSoundness{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrType, LibCachePolicy, SpecDepRecord, as IrBinaryCodec()]],
		['base', 'plugin', 'specllvm', LlvmEmitter],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testDecodeMetaFiltersOverriddenNonEscParams(){
		local IrModule is srcMod: ();
		local IrFunction is fFoo: (name: 'BaseLib_foo', retType: IrType:Void);
		fFoo:addParam(name: '%self', ty: IrType:Ptr);
		fFoo:addParam(name: '%cb', ty: IrType:Ptr);
		srcMod:addFunction(fn: fFoo);
		local IrFunction is fBar: (name: 'BaseLib_bar', retType: IrType:Void);
		fBar:addParam(name: '%self', ty: IrType:Ptr);
		fBar:addParam(name: '%cb', ty: IrType:Ptr);
		srcMod:addFunction(fn: fBar);

		local String is blob: IrBinaryCodec:encodeStdlibMeta(
			mod: srcMod, startString: 0, endString: 0, startGlobal: 0, endGlobal: 0,
			startVisit: 0, endVisit: 0, startStruct: 0, endStruct: 0,
			unitVariants: [], anonCounter: 0, fns: [fFoo, fBar], shardCount: 1,
			unwindCallees: ['BaseLib_foo'],
			nonEscParams: ['BaseLib_foo#cb', 'BaseLib_foo@0', 'BaseLib_foo_2#cb', 'BaseLib_bar#cb', 'BaseLib_bar@0'],
			extCallees: ['Other_helper']
		);

		local [String] is peekDeps: [];
		local [String] is peekExt: [];
		local [String] is peekUw: [];
		local Int is sc: IrBinaryCodec:peekStdlibMetaHeader(
			data: blob, specDepsOut: peekDeps, extCalleesOut: peekExt, unwindOut: peekUw
		);
		Assert:areEqualInt(1, sc);
		Assert:areEqualInt(1, peekExt:length());
		Assert:areEqualString('Other_helper', peekExt:get(index: 0));
		Assert:areEqualInt(1, peekUw:length());
		Assert:areEqualString('BaseLib_foo', peekUw:get(index: 0));

		local IrModule is dstMod: ();
		local Map of Boolean is seenFns: Map();
		local [String] is uvs: [];
		local Map of Boolean is uwOut: Map();
		local Map of Boolean is neOut: Map();
		local Map of Boolean is overridden: Map();
		overridden:set(key: 'BaseLib_foo', value: true);
		local Int is res: IrBinaryCodec:decodeStdlibMeta(
			data: blob, targetMod: dstMod, seenFns: seenFns, unitVariantsOut: uvs,
			unwindOut: uwOut, nonEscOut: neOut, overriddenMethods: overridden
		);
		Assert:areEqualInt(0, res);
		Assert:isTrue(uwOut:has(key: 'BaseLib_foo'));
		Assert:isFalse(neOut:has(key: 'BaseLib_foo#cb'));
		Assert:isFalse(neOut:has(key: 'BaseLib_foo@0'));
		Assert:isFalse(neOut:has(key: 'BaseLib_foo_2#cb'));
		Assert:isTrue(neOut:has(key: 'BaseLib_bar#cb'));
		Assert:isTrue(neOut:has(key: 'BaseLib_bar@0'));
	}

	Function is testEncodeMetaIsolatesPerSliceLinkLibs(){
		local IrModule is srcMod: ();
		srcMod:addLinkLib(lib: 'app_only_lib');
		srcMod:addLinkFramework(fw: 'AppOnlyFramework');
		local IrFunction is f0: (name: 'LibA_f', retType: IrType:Void);
		srcMod:addFunction(fn: f0);

		local String is blob: IrBinaryCodec:encodeStdlibMeta(
			mod: srcMod, startString: 0, endString: 0, startGlobal: 0, endGlobal: 0,
			startVisit: 0, endVisit: 0, startStruct: 0, endStruct: 0,
			unitVariants: [], anonCounter: 0, fns: [f0], shardCount: 1,
			linkLibs: ['slice_only_lib'], linkFrameworks: []
		);
		local IrModule is dstMod: ();
		local Map of Boolean is seen: Map();
		local [String] is uvs: [];
		Assert:areEqualInt(0, IrBinaryCodec:decodeStdlibMeta(data: blob, targetMod: dstMod, seenFns: seen, unitVariantsOut: uvs));
		Assert:areEqualInt(1, dstMod:linkLibs:length());
		Assert:areEqualString('slice_only_lib', dstMod:linkLibs:get(index: 0));
		Assert:areEqualInt(0, dstMod:linkFrameworks:length());
	}

	Function is testSharedMethodRefThunkEmittedOncePerSlice(){
		local IrModule is mod: ();
		local IrFunction is thunk: (name: '__bound_def_Foo_bar_0', retType: IrType:Void);
		thunk:isSpecializedGeneric: true;
		local IrBlock is tb: thunk:addBlock(label: 'entry');
		tb:insts:push(item: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		mod:addFunction(fn: thunk);

		local IrFunction is s1: (name: 'Slice1_run', retType: IrType:Void);
		local IrBlock is b1: s1:addBlock(label: 'entry');
		b1:insts:push(item: IrInst:GlobalAddr(dst: '%p1', globalName: '__bound_def_Foo_bar_0'));
		b1:insts:push(item: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		mod:addFunction(fn: s1);

		local IrFunction is s2: (name: 'Slice2_run', retType: IrType:Void);
		local IrBlock is b2: s2:addBlock(label: 'entry');
		b2:insts:push(item: IrInst:GlobalAddr(dst: '%p2', globalName: '__bound_def_Foo_bar_0'));
		b2:insts:push(item: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		mod:addFunction(fn: s2);

		local Map of Boolean is set1: Map();
		set1:set(key: 'Slice1_run', value: true);
		local Map of Boolean is set2: Map();
		set2:set(key: 'Slice2_run', value: true);
		local Map of Boolean is owned: Map();
		owned:set(key: 'Slice1_run', value: true);
		owned:set(key: 'Slice2_run', value: true);

		local [String] is outLls: [];
		ThreadScope:open(block: local Function(ThreadScope is sc){
			local LlvmEmitter is em: ();
			outLls: em:emitSlicesBatchScoped(mod: mod, sliceFnSets: [set1, set2], scope: sc, ownedBySlices: owned);
		});
		Assert:areEqualInt(2, outLls:length());
		local String is ll1: outLls:get(index: 0);
		local String is ll2: outLls:get(index: 1);
		Assert:isTrue(ll1:contains(needle: 'define weak_odr void @__bound_def_Foo_bar_0('));
		Assert:isTrue(ll2:contains(needle: 'define weak_odr void @__bound_def_Foo_bar_0('));
		local Int is firstIdx: ll1:indexOf(search: 'define weak_odr void @__bound_def_Foo_bar_0(', default: -1);
		local Int is secondIdx: ll1:indexOfFrom(search: 'define weak_odr void @__bound_def_Foo_bar_0(', from: firstIdx + 1, default: -1);
		Assert:areEqualInt(-1, secondIdx);
	}

	Function is testDecodeMetaPopulatesFnNamesOutEvenWhenAlreadySeen(){
		local IrModule is srcMod: ();
		local IrFunction is f1: (name: 'SpecSlice_run', retType: IrType:Void);
		srcMod:addFunction(fn: f1);
		local String is blob: IrBinaryCodec:encodeStdlibMeta(
			mod: srcMod, startString: 0, endString: 0, startGlobal: 0, endGlobal: 0,
			startVisit: 0, endVisit: 0, startStruct: 0, endStruct: 0,
			unitVariants: [], anonCounter: 0, fns: [f1], shardCount: 1
		);
		local IrModule is dstMod: ();
		local Map of Boolean is seen: Map();
		seen:set(key: 'SpecSlice_run', value: true);
		local [String] is uvs: [];
		local [String] is fnNames: [];
		Assert:areEqualInt(0, IrBinaryCodec:decodeStdlibMeta(
			data: blob, targetMod: dstMod, seenFns: seen, unitVariantsOut: uvs, fnNamesOut: fnNames
		));
		Assert:areEqualInt(0, dstMod:functions:length());
		Assert:areEqualInt(1, fnNames:length());
		Assert:areEqualString('SpecSlice_run', fnNames:get(index: 0));
	}

	Function is testEmitOsShardDeclaresVtableGlobalsStringsAndDestroy(){
		local IrModule is mod: ();
		local IrStruct is st: (name: 'OsObj');
		st:addField(name: '_type', ty: IrType:Ptr);
		st:addField(name: '_vtable', ty: IrType:Ptr);
		mod:addStruct(s: st);
		mod:addGlobal(name: 'os_global_flag', ty: IrType:I64, initVal: '0');
		local Int is sid: mod:internStringLiteral(value: 'hello-os');

		local IrFunction is dtor: (name: 'OsObj__destroy', retType: IrType:Void);
		dtor:addParam(name: '%self', ty: IrType:Ptr);
		mod:addFunction(fn: dtor);

		local IrFunction is osFn: (name: 'LinuxAbi_make', retType: IrType:Ptr);
		osFn:sysAbiOs: 'linux';
		local IrBlock is blk: osFn:addBlock(label: 'entry');
		blk:insts:push(item: IrInst:ConstString(dst: '%s', strId: sid));
		blk:insts:push(item: IrInst:AllocObj(dst: '%o', structName: 'OsObj', destroyFn: 'OsObj__destroy'));
		blk:insts:push(item: IrInst:Ret(hasVal: true, val: '%o', ty: IrType:Ptr));
		mod:addFunction(fn: osFn);

		local String is ll: LlvmEmitter():emitOsShard(mod: mod);
		Assert:isTrue(ll:contains(needle: '@.vtable.OsObj = external hidden constant i8'));
		Assert:isTrue(ll:contains(needle: '@.typename.OsObj = external hidden constant i8'));
		Assert:isTrue(ll:contains(needle: '@os_global_flag = external hidden global i64'));
		Assert:isTrue(ll:contains(needle: '@.str.0 = private'));
		Assert:isTrue(ll:contains(needle: 'declare void @OsObj__destroy(ptr %self)'));
	}

	Function is testWindowsComdatForWeakOdrHelpers(){
		local IrModule is mod: ();
		local IrFunction is concatFn: (name: '__spec_concat_ppp', retType: IrType:Ptr);
		local IrBlock is blk: concatFn:addBlock(label: 'entry');
		blk:append(inst: IrInst:Ret(hasVal: true, val: 'null', ty: IrType:Ptr));
		mod:addFunction(fn: concatFn);

		local LlvmEmitter is winEm: ();
		winEm:useComdatWeakOdr: true;
		local String is winLl: winEm:emitModule(mod: mod);
		Assert:isTrue(winLl:contains(needle: '$__spec_concat_ppp = comdat any'));
		Assert:isTrue(winLl:contains(needle: 'define weak_odr ptr @__spec_concat_ppp() comdat {'));

		mod:splitOsShards: true;
		local String is bootLl: winEm:emitModule(mod: mod);
		Assert:isFalse(bootLl:contains(needle: 'comdat'));
	}

	Function is testLibCachePolicyAndSpecDepRecord(){
		local [String] is pfxs: LibCachePolicy:normalizeDirPrefixes(libDirs: ['utilities/specunit/src/', './compiler/src']);
		Assert:areEqualInt(2, pfxs:length());
		Assert:areEqualString('utilities/specunit/src/', pfxs:get(index: 0));
		Assert:areEqualString('compiler/src/', pfxs:get(index: 1));
		Assert:areEqualInt(0, LibCachePolicy:pathTierIndex(rawPath: './stdlib/src/base/String.spec', libDirPrefixes: pfxs));
		Assert:areEqualInt(1, LibCachePolicy:pathTierIndex(rawPath: 'utilities/specunit/src/Assert.spec', libDirPrefixes: pfxs));
		Assert:areEqualInt(2, LibCachePolicy:pathTierIndex(rawPath: './compiler/src/base/compiler/ir/IrModule.spec', libDirPrefixes: pfxs));
		Assert:areEqualInt(-1, LibCachePolicy:pathTierIndex(rawPath: 'examples/helloworld/src/Main.spec', libDirPrefixes: pfxs));
		Assert:areEqualString('base_compiler_ir_IrModule', LibCachePolicy:sanitizeKey(raw: 'base:compiler:ir:IrModule'));
		Assert:areEqualString(
			'opt=-Og|lto=false|dbg=false|noopt=false|cpu=false|os=linux',
			LibCachePolicy:formatLibFlagsKey(optFlag: '-Og', useThinLto: false, debugMode: false, noOpt: false, nativeCpu: false, targetOs: 'linux')
		);
		Assert:areEqualString(
			'opt=-O0|lto=false|dbg=false|noopt=false|cpu=false|os=linux|cache=ir',
			LibCachePolicy:formatLibFlagsKey(optFlag: '-O0', useThinLto: false, debugMode: false, noOpt: false, nativeCpu: false, targetOs: 'linux', cacheMode: 'ir')
		);
		Assert:areEqualString('/tmp/ir/pkg_abc.specir', LibCachePolicy:irSlicePath(irDir: '/tmp/ir', sliceName: 'pkg', cacheKey: 'abc'));

		local SpecDepRecord is rec: (depName: 'cls_spec_List__Int', depKey: 'abcd', tplPath: 'stdlib/src/base/struct/List.spec', tplSha: '1234');
		local SpecDepRecord is dec: SpecDepRecord:decode(raw: rec:encode());
		Assert:isTrue(dec:valid);
		Assert:areEqualString('cls_spec_List__Int', dec:depName);
		Assert:areEqualString('abcd', dec:depKey);
		Assert:areEqualString('stdlib/src/base/struct/List.spec', dec:tplPath);
		Assert:areEqualString('1234', dec:tplSha);
		Assert:areEqualString('cls_spec_List__Int_abcd', dec:depId());
		Assert:isFalse(SpecDepRecord:decode(raw: 'malformed'):valid);
	}
}
