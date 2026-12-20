#! specunit: suite
#! Unit tests for IrBinaryCodec and PackageCacheKey.

Class of SpecUnitTest is TestIrBinaryCodec{
	replace [String] is namespace: ['testir'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrType, as IrBinaryCodec(), as PackageCacheKey()]],
		['base', 'compiler', 'llvm', LlvmEmitter],
		['base', 'struct', Map],
		['base', 'sys', as File()],
		['base', 'sys', as Uri()]
	];

	replace [Str] is testGroup: ['compiler', 'codegen'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testEncodeDecodeRoundTripAndStringRemap(){
		local IrModule is srcMod: ();
		local Int is sid0: srcMod:internStringLiteral(value: 'unused_first');
		local Int is sid1: srcMod:internStringLiteral(value: 'hello_ir');
		local Int is sid2: srcMod:internStringLiteral(value: 'world_ir');
		Assert:areEqualInt(0, sid0);

		local IrFunction is fn: (name: 'Sample_greet', retType: IrType:Ptr);
		fn:sourceFile: 'Sample.spec';
		fn:line: 12;
		fn:alwaysInline: true;
		fn:addParam(name: 'self', ty: IrType:Ptr);
		fn:addParam(name: 'flag', ty: IrType:I1);
		fn:addDebugVar(name: 'self', slot: '%self.addr', irType: IrType:Ptr, specType: 'Sample', argIndex: 1, line: 12);

		local IrBlock is entry: fn:addBlock(label: 'entry');
		entry:appendAt(inst: IrInst:Alloca(slot: '%self.addr', ty: IrType:Ptr), line: 12, col: 2);
		entry:appendAt(inst: IrInst:ConstInt(dst: '%c1', value: 42), line: 13, col: 3);
		entry:appendAt(inst: IrInst:ConstString(dst: '%s1', strId: sid1), line: 14, col: 3);
		entry:appendAt(inst: IrInst:GlobalAddr(dst: '%s2', globalName: ".str.{{sid2}}"), line: 15, col: 3);
		entry:appendAt(inst: IrInst:IrCall(
			dst: '%res', hasDst: true, retType: IrType:Ptr,
			callee: 'Str_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%s1', '%s2']
		), line: 16, col: 3);
		entry:appendAt(inst: IrInst:Ret(hasVal: true, val: '%res', ty: IrType:Ptr), line: 17, col: 3);
		srcMod:addFunction(fn: fn);

		local String is blob: IrBinaryCodec:encodeFunctions(fns: [fn], modStrings: srcMod:stringLiterals);
		Assert:isTrue(blob:startsWith(prefix: 'SPIR'));

		# Target module already has a different string at index 0, forcing remap.
		local IrModule is dstMod: ();
		dstMod:internStringLiteral(value: 'preexisting_0');
		dstMod:internStringLiteral(value: 'preexisting_1');
		local [IrFunction] is decoded: IrBinaryCodec:decodeFunctions(data: blob, targetMod: dstMod);
		Assert:areEqualInt(1, decoded:length());

		local IrFunction is dfn: decoded:get(index: 0);
		Assert:areEqualString('Sample_greet', dfn:name);
		Assert:areEqualString('Sample.spec', dfn:sourceFile);
		Assert:areEqualInt(12, dfn:line);
		Assert:isTrue(dfn:alwaysInline);
		Assert:areEqualInt(2, dfn:params:length());
		Assert:areEqualInt(1, dfn:debugVars:length());
		Assert:areEqualInt(1, dfn:blocks:length());

		# 'unused_first' was not referenced, so only 'hello_ir' (id 2) and 'world_ir' (id 3) were interned.
		Assert:areEqualInt(4, dstMod:stringLiterals:length());
		Assert:areEqualString('hello_ir', dstMod:stringLiterals:get(index: 2));
		Assert:areEqualString('world_ir', dstMod:stringLiterals:get(index: 3));

		dstMod:addFunction(fn: dfn);
		local String is llDst: LlvmEmitter():emitModule(mod: dstMod);
		Assert:isTrue(llDst:contains(needle: '@Sample_greet'));
		Assert:isTrue(llDst:contains(needle: '@.str.2'));
		Assert:isTrue(llDst:contains(needle: '@.str.3'));
		Assert:isTrue(llDst:contains(needle: 'alwaysinline'));
	}

	Function is testPackageCacheKeyDeterminismAndInvalidation(){
		local IrModule is m1: ();
		local IrStruct is s1: (name: 'Foo');
		s1:addField(name: 'x', ty: IrType:I64);
		s1:vtableFns:push(item: 'Foo_bar');
		m1:addStruct(s: s1);
		m1:addGlobal(name: 'g1', ty: IrType:I64, initVal: '0');

		local String is fp1: PackageCacheKey:layoutFingerprint(mod: m1);
		local String is fp1b: PackageCacheKey:layoutFingerprint(mod: m1);
		Assert:areEqualInt(64, fp1:length());
		Assert:areEqualString(fp1, fp1b);

		local IrModule is m2: ();
		local IrStruct is s2: (name: 'Foo');
		s2:addField(name: 'x', ty: IrType:I64);
		s2:vtableFns:push(item: 'Foo_baz');
		m2:addStruct(s: s2);
		m2:addGlobal(name: 'g1', ty: IrType:I64, initVal: '0');
		local String is fp2: PackageCacheKey:layoutFingerprint(mod: m2);
		Assert:isTrue(fp1 != fp2);

		local String is tmpDir: Uri:systemTempDir();
		local String is pA: "{{tmpDir}}/spec_pkg_key_test_a.spec";
		File:fileWrite(path: pA, content: 'Class is A { Int is x: 1; }');
		local String is k1: PackageCacheKey:computePackageKey(
			compilerId: 'spec-0.1', flagsKey: 'opt', pkgName: 'test:pkg', sourcePaths: [pA], layoutHash: fp1
		);
		local String is k1b: PackageCacheKey:computePackageKey(
			compilerId: 'spec-0.1', flagsKey: 'opt', pkgName: 'test:pkg', sourcePaths: [pA], layoutHash: fp1
		);
		Assert:areEqualInt(64, k1:length());
		Assert:areEqualString(k1, k1b);

		File:fileWrite(path: pA, content: 'Class is A { Int is x: 2; }');
		local String is k2: PackageCacheKey:computePackageKey(
			compilerId: 'spec-0.1', flagsKey: 'opt', pkgName: 'test:pkg', sourcePaths: [pA], layoutHash: fp1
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
