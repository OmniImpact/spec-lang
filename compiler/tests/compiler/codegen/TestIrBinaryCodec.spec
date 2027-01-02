#! specunit: suite
#! Unit tests for IrBinaryCodec and PackageCacheKey.

Class of SpecUnitTest is TestIrBinaryCodec{
	replace [String] is namespace: ['testir'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'ir', [IrBlock, IrModule, IrStruct, IrFunction, IrInst, IrType, as IrBinaryCodec(), as PackageCacheKey()]],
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

	Function is testIrSliceRoundTripAndStringRemap(){
		local IrModule is srcMod: ();
		srcMod:internStringLiteral(value: 'unused_s0');
		local Int is sidA: srcMod:internStringLiteral(value: 'hello_slice');
		local Int is sidB: srcMod:internStringLiteral(value: 'world_slice');

		local IrFunction is fn: (name: 'Slice_compute', retType: IrType:I64);
		fn:isLeaf: true;
		fn:alwaysInline: true;
		fn:sourceFile: 'stdlib/src/base/Demo.spec';
		fn:line: 42;
		fn:addParam(name: 'a', ty: IrType:I64);
		local IrBlock is blk: fn:addBlock(label: 'entry');
		blk:loopDepth: 1;
		blk:isCold: false;
		blk:appendAt(inst: IrInst:ConstString(dst: '%s0', strId: sidA), line: 43, col: 2);
		blk:appendAt(inst: IrInst:ConstString(dst: '%s1', strId: sidB), line: 44, col: 3);
		blk:appendAt(inst: IrInst:GlobalAddr(dst: '%g0', globalName: ".str.{{sidB}}"), line: 44, col: 4);
		blk:appendAt(inst: IrInst:ConstInt(dst: '%c1', value: 7), line: 45, col: 1);
		blk:appendAt(inst: IrInst:BinOp(dst: '%sum', op: '+', lhs: '%a', rhs: '%c1', ty: IrType:I64), line: 46, col: 1);
		blk:appendAt(inst: IrInst:Ret(hasVal: true, val: '%sum', ty: IrType:I64), line: 47, col: 1);

		local String is blob: IrBinaryCodec:encodeIrSlice(fns: [fn], strings: srcMod:stringLiterals);
		Assert:isTrue(blob:length() > 16);

		# Decode into a module that already has different strings so IDs must be remapped.
		local IrModule is dstMod: ();
		dstMod:internStringLiteral(value: 'pre0');
		dstMod:internStringLiteral(value: 'pre1');
		local [IrFunction] is decFns: IrBinaryCodec:decodeIrSlice(data: blob, targetMod: dstMod);
		Assert:areEqualInt(1, decFns:length());
		local IrFunction is dFn: decFns:get(index: 0);
		Assert:areEqualString('Slice_compute', dFn:name);
		Assert:isTrue(dFn:isPreOptimized);
		Assert:isTrue(dFn:isLeaf);
		Assert:isTrue(dFn:alwaysInline);
		Assert:areEqualInt(42, dFn:line);
		Assert:areEqualInt(1, dFn:params:length());
		Assert:areEqualInt(1, dFn:blocks:length());
		local IrBlock is dBlk: dFn:blocks:get(index: 0);
		Assert:areEqualInt(1, dBlk:loopDepth);
		Assert:areEqualInt(6, dBlk:insts:length());
		Assert:areEqualInt(43, dBlk:instLines:get(index: 0));
		Assert:areEqualInt(2, dBlk:instCols:get(index: 0));
		Assert:areEqualInt(4, dstMod:stringLiterals:length());

		local Int is mappedA: -1;
		local Int is mappedB: -1;
		match dBlk:insts:get(index: 0) when [
			IrInst:ConstString: local Function(String is _d, Int is sid){ mappedA: sid; },
			else: {}
		]
		match dBlk:insts:get(index: 1) when [
			IrInst:ConstString: local Function(String is _d, Int is sid){ mappedB: sid; },
			else: {}
		]
		local String is mappedGlob: '';
		match dBlk:insts:get(index: 2) when [
			IrInst:GlobalAddr: local Function(String is _d, String is gn){ mappedGlob: gn; },
			else: {}
		]
		Assert:areEqualInt(2, mappedA);
		Assert:areEqualInt(3, mappedB);
		Assert:areEqualString('.str.3', mappedGlob);
		Assert:areEqualString('hello_slice', dstMod:stringLiterals:get(index: mappedA));
		Assert:areEqualString('world_slice', dstMod:stringLiterals:get(index: mappedB));

		# Truncated payload must return empty without mutating targetMod.
		local IrModule is truncMod: ();
		local [IrFunction] is badFns: IrBinaryCodec:decodeIrSlice(
			data: blob:substring(start: 0, end: blob:length() - 5), targetMod: truncMod
		);
		Assert:areEqualInt(0, badFns:length());
		Assert:areEqualInt(0, truncMod:stringLiterals:length());
	}
}
