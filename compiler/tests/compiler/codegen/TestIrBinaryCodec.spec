#! specunit: suite
#! Unit tests for IrBinaryCodec and PackageCacheKey.

Class of SpecUnitTest is TestIrBinaryCodec{
	replace [String] is namespace: ['testir'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrType, as IrBinaryCodec(), as PackageCacheKey()]],
		['base', 'struct', Map],
		['base', 'sys', as File()],
		['base', 'sys', as Uri()]
	];

	replace [Str] is testGroup: ['compiler', 'codegen'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testTruncatedMetaDoesNotMutateTarget(){
		local IrModule is srcMod: ();
		srcMod:internStringLiteral(value: 'std_s0');
		srcMod:addGlobal(name: 'std_g0', ty: IrType:Ptr, initVal: 'null');
		local IrFunction is fn: (name: 'Trunc_fn', retType: IrType:Void);
		srcMod:addFunction(fn: fn);

		local String is fullMeta: IrBinaryCodec:encodeStdlibMeta(
			mod: srcMod, startString: 0, endString: 1, startGlobal: 0, endGlobal: 1,
			startVisit: 0, endVisit: 0, startStruct: 0, endStruct: 0,
			unitVariants: ['UV_A'], anonCounter: 3, fns: [fn], unwindCallees: ['Trunc_fn']
		);
		local String is truncated: fullMeta:substring(start: 0, end: fullMeta:length() - 6);
		local IrModule is dstMod: ();
		local Map of Boolean is seen: Map();
		local [String] is uvs: [];
		local Map of Boolean is uws: Map();
		local Int is rc: IrBinaryCodec:decodeStdlibMeta(
			data: truncated, targetMod: dstMod, seenFns: seen, unitVariantsOut: uvs, unwindOut: uws
		);
		Assert:areEqualInt(-1, rc);
		Assert:areEqualInt(0, dstMod:functions:length());
		Assert:areEqualInt(0, dstMod:stringLiterals:length());
		Assert:areEqualInt(0, dstMod:globalNames:length());
		Assert:areEqualInt(0, uvs:length());
		Assert:areEqualInt(0, uws:keys():length());
		Assert:areEqualInt(0, seen:keys():length());
	}

	Function is testPackageCacheKeyDeterminismAndInvalidation(){
		local String is tmpDir: Uri:systemTempDir();
		local String is pA: "{{tmpDir}}/spec_pkg_key_test_a.spec";
		File:fileWrite(path: pA, content: 'Class is A { Int is x: 1; }');
		local String is k1: PackageCacheKey:computePackageKey(
			compilerId: 'spec-0.1', flagsKey: 'opt', pkgName: 'test:pkg', sourcePaths: [pA], layoutHash: 'abi-v1'
		);
		local String is k1b: PackageCacheKey:computePackageKey(
			compilerId: 'spec-0.1', flagsKey: 'opt', pkgName: 'test:pkg', sourcePaths: [pA], layoutHash: 'abi-v1'
		);
		Assert:areEqualInt(64, k1:length());
		Assert:areEqualString(k1, k1b);

		local String is kLayout: PackageCacheKey:computePackageKey(
			compilerId: 'spec-0.1', flagsKey: 'opt', pkgName: 'test:pkg', sourcePaths: [pA], layoutHash: 'abi-v2'
		);
		Assert:isTrue(k1 != kLayout);

		File:fileWrite(path: pA, content: 'Class is A { Int is x: 2; }');
		local String is k2: PackageCacheKey:computePackageKey(
			compilerId: 'spec-0.1', flagsKey: 'opt', pkgName: 'test:pkg', sourcePaths: [pA], layoutHash: 'abi-v1'
		);
		Assert:isTrue(k1 != k2);
		File:fileRemove(path: pA);
	}

	Function is testStdlibMetaRoundTripAndValidation(){
		local IrModule is srcMod: ();
		srcMod:internStringLiteral(value: 'std_s0');
		srcMod:addGlobal(name: 'std_g0', ty: IrType:Ptr, initVal: 'null');
		srcMod:addVisitEntry(destroyFn: 'Std_destroy', visitFn: 'Std_visit');
		local IrStruct is envSt: (name: '__env_1');
		envSt:isAnonymous: true;
		envSt:destroyFn: '__env_1_destroy';
		envSt:addFieldArc(name: 'cap0', ty: IrType:Ptr, isArc: true);
		srcMod:addStruct(s: envSt);
		local IrFunction is fn: (name: 'Std_helper', retType: IrType:I64);
		fn:addParam(name: 'x', ty: IrType:I64);
		srcMod:addFunction(fn: fn);

		local String is meta: IrBinaryCodec:encodeStdlibMeta(
			mod: srcMod, startString: 0, endString: 1, startGlobal: 0, endGlobal: 1,
			startVisit: 0, endVisit: 1, startStruct: 0, endStruct: 1,
			unitVariants: ['UnitA'], anonCounter: 7, fns: [fn]
		);

		local IrModule is dstMod: ();
		local Map of Boolean is seenFns: Map();
		local [String] is uvs: [];
		local Int is anonOut: IrBinaryCodec:decodeStdlibMeta(
			data: meta, targetMod: dstMod, seenFns: seenFns, unitVariantsOut: uvs
		);
		Assert:areEqualInt(7, anonOut);
		Assert:areEqualInt(1, uvs:length());
		Assert:areEqualString('UnitA', uvs:get(index: 0));
		Assert:areEqualInt(1, dstMod:structs:length());
		Assert:isTrue(dstMod:structs:get(index: 0):isAnonymous);
		Assert:areEqualInt(1, dstMod:functions:length());
		Assert:isTrue(dstMod:functions:get(index: 0):isExternal);

		# String literals are private per object, so a non-zero base offset decodes cleanly.
		local IrModule is offsetMod: ();
		offsetMod:internStringLiteral(value: 'extra');
		local Map of Boolean is seen2: Map();
		local [String] is uvs2: [];
		Assert:areEqualInt(7, IrBinaryCodec:decodeStdlibMeta(
			data: meta, targetMod: offsetMod, seenFns: seen2, unitVariantsOut: uvs2
		));
		Assert:areEqualInt(-1, IrBinaryCodec:decodeStdlibMeta(
			data: 'BAD!', targetMod: IrModule(), seenFns: Map(), unitVariantsOut: []
		));
	}
}
