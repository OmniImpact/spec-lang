#! Package tests:compiler:codegen
#! Unit tests for NamespaceMerkleHasher determinism, cross-namespace
#! invalidation, unrelated-namespace isolation, and cycle safety.

Class of SpecUnitTest is TestNamespaceMerkleHasher{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'ast', [AstBinaryCodec, ClassInfo, Expression, Member, MemberKind, Parameter, Statement, Type]],
		['base', 'compiler', 'ir', [LibCachePolicy, NamespaceMerkleHasher, as PackageCacheKey()]],
		['base', 'sys', [as Dir(), as File(), as Process(), as Uri()]]
	];

	replace [Str] is testGroup: ['compiler', 'codegen'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of String is makeTempRoot(String is tag){
		local String is root: "{{Uri:systemTempDir()}}/spec_merkle_test_{{tag}}_{{Process:getPid()}}_{{Process:clockMs()}}";
		Dir:makeDirAll(path: "{{root}}/core");
		Dir:makeDirAll(path: "{{root}}/sys");
		Dir:makeDirAll(path: "{{root}}/net");
		return root;
	}

	Function is testDeterminismAndScopedInvalidation(){
		local String is root: makeTempRoot(tag: 'inv');
		File:fileWrite(path: "{{root}}/core/CoreA.spec", content: "Class is CoreA{\n\treplace [String] is namespace: ['demo', 'core'];\n\tFunction of Int is val(){ return 1; }\n}\n");
		File:fileWrite(path: "{{root}}/sys/SysB.spec", content: "Class is SysB{\n\treplace [String] is namespace: ['demo', 'sys'];\n\tmerge [[String]] is using: [['demo', 'core', CoreA]];\n\tFunction of Int is run(){ return CoreA():val(); }\n}\n");
		File:fileWrite(path: "{{root}}/net/NetC.spec", content: "Class is NetC{\n\treplace [String] is namespace: ['demo', 'net'];\n\tFunction of Int is ping(){ return 42; }\n}\n");

		local NamespaceMerkleHasher is h1: ();
		h1:prepare(roots: [root]);
		local String is core1: h1:hashForNamespace(ns: 'demo:core');
		local String is sys1: h1:hashForNamespace(ns: 'demo:sys');
		local String is net1: h1:hashForNamespace(ns: 'demo:net');
		Assert:isTrue(core1 != '');
		Assert:isTrue(sys1 != '');
		Assert:isTrue(net1 != '');

		# Determinism across fresh prepare calls.
		local NamespaceMerkleHasher is h2: ();
		h2:prepare(roots: [root]);
		Assert:areEqualString(core1, h2:hashForNamespace(ns: 'demo:core'));
		Assert:areEqualString(sys1, h2:hashForNamespace(ns: 'demo:sys'));
		Assert:areEqualString(net1, h2:hashForNamespace(ns: 'demo:net'));

		# Editing demo:core invalidates demo:core AND dependent demo:sys, but NOT unrelated demo:net.
		File:fileWrite(path: "{{root}}/core/CoreA.spec", content: "Class is CoreA{\n\treplace [String] is namespace: ['demo', 'core'];\n\tFunction of Int is val(){ return 99; }\n}\n");
		local NamespaceMerkleHasher is h3: ();
		h3:prepare(roots: [root]);
		Assert:isTrue(h3:hashForNamespace(ns: 'demo:core') != core1);
		Assert:isTrue(h3:hashForNamespace(ns: 'demo:sys') != sys1);
		Assert:areEqualString(net1, h3:hashForNamespace(ns: 'demo:net'));

		File:fileRemove(path: "{{root}}/core/CoreA.spec");
		File:fileRemove(path: "{{root}}/sys/SysB.spec");
		File:fileRemove(path: "{{root}}/net/NetC.spec");
	}

	Function is testLocationIndependentNamespaceHash(){
		local String is rootA: makeTempRoot(tag: 'locA');
		local String is rootB: makeTempRoot(tag: 'locB');
		local String is srcA: "Class is CoreA{\n\treplace [String] is namespace: ['loc', 'pkg'];\n\tFunction of Int is val(){ return 7; }\n}\n";
		File:fileWrite(path: "{{rootA}}/core/CoreA.spec", content: srcA);
		File:fileWrite(path: "{{rootB}}/net/CoreA.spec", content: srcA);

		local NamespaceMerkleHasher is hA: ();
		hA:prepare(roots: [rootA]);
		local NamespaceMerkleHasher is hB: ();
		hB:prepare(roots: [rootB]);
		Assert:areEqualString(hA:hashForNamespace(ns: 'loc:pkg'), hB:hashForNamespace(ns: 'loc:pkg'));

		File:fileRemove(path: "{{rootA}}/core/CoreA.spec");
		File:fileRemove(path: "{{rootB}}/net/CoreA.spec");
	}

	Function is testCyclicNamespacesTerminateDeterministically(){
		local String is root: makeTempRoot(tag: 'cyc');
		File:fileWrite(path: "{{root}}/core/A.spec", content: "Class is A{\n\treplace [String] is namespace: ['cyc', 'a'];\n\tmerge [[String]] is using: [['cyc', 'b', B]];\n}\n");
		File:fileWrite(path: "{{root}}/sys/B.spec", content: "Class is B{\n\treplace [String] is namespace: ['cyc', 'b'];\n\tmerge [[String]] is using: [['cyc', 'a', A]];\n}\n");

		local NamespaceMerkleHasher is h1: ();
		h1:prepare(roots: [root]);
		local String is ha1: h1:hashForNamespace(ns: 'cyc:a');
		local String is hb1: h1:hashForNamespace(ns: 'cyc:b');
		Assert:isTrue(ha1 != '');
		Assert:isTrue(hb1 != '');
		Assert:isTrue(ha1 != hb1);

		local NamespaceMerkleHasher is h2: ();
		h2:prepare(roots: [root]);
		Assert:areEqualString(ha1, h2:hashForNamespace(ns: 'cyc:a'));
		Assert:areEqualString(hb1, h2:hashForNamespace(ns: 'cyc:b'));

		File:fileRemove(path: "{{root}}/core/A.spec");
		File:fileRemove(path: "{{root}}/sys/B.spec");
	}

	Function is testImplicitBaseCoreAndScannerEdgeCases(){
		local String is root: makeTempRoot(tag: 'edge');
		Dir:makeDirAll(path: "{{root}}/core");
		Dir:makeDirAll(path: "{{root}}/cfg");
		Dir:makeDirAll(path: "{{root}}/app");

		File:fileWrite(path: "{{root}}/core/Core.spec", content: "Class is Core{\n\treplace [String] is namespace: ['base', 'core'];\n\tInt is x: 1;\n}\n");
		File:fileWrite(path: "{{root}}/cfg/Cfg.spec", content: "Class is Cfg{\n\treplace [String] is namespace: ['demo', 'cfg'];\n\tInt is y: 2;\n}\n");
		File:fileWrite(path: "{{root}}/app/App.spec", content: "Class is App{\n\treplace [String] is namespace: ['demo', 'app'];\n\tmerge [[String]] is using: [['demo', 'cfg', as Cfg('arg')]];\n\tString is doc: '''namespace: ['fake', 'ns']''';\n}\n");

		local NamespaceMerkleHasher is h1: ();
		h1:prepare(roots: [root]);
		Assert:areEqualString('', h1:hashForNamespace(ns: 'fake:ns'));
		local String is appH1: h1:hashForNamespace(ns: 'demo:app');
		Assert:isTrue(appH1 != '');

		# Editing demo:cfg must propagate through `as Cfg('arg')` to demo:app.
		File:fileWrite(path: "{{root}}/cfg/Cfg.spec", content: "Class is Cfg{\n\treplace [String] is namespace: ['demo', 'cfg'];\n\tInt is y: 3;\n}\n");
		local NamespaceMerkleHasher is h2: ();
		h2:prepare(roots: [root]);
		local String is appH2: h2:hashForNamespace(ns: 'demo:app');
		Assert:isTrue(appH1 != appH2);

		# Editing base:core must implicitly invalidate demo:app even without explicit using.
		File:fileWrite(path: "{{root}}/core/Core.spec", content: "Class is Core{\n\treplace [String] is namespace: ['base', 'core'];\n\tInt is x: 2;\n}\n");
		local NamespaceMerkleHasher is h3: ();
		h3:prepare(roots: [root]);
		local String is appH3: h3:hashForNamespace(ns: 'demo:app');
		Assert:isTrue(appH2 != appH3);

		File:fileRemove(path: "{{root}}/core/Core.spec");
		File:fileRemove(path: "{{root}}/cfg/Cfg.spec");
		File:fileRemove(path: "{{root}}/app/App.spec");
	}

	Function is testSpecMerkleLayoutMatchesForPrimitiveWrappersAndLibraryTypes(){
		local ClassInfo is byteWrapper: (name: 'Byte', baseClass: 'Object', members: []);
		byteWrapper:setOuterNamespace(ns: 'base:core');
		byteWrapper:setSourceFile(file: 'stdlib/src/base/core/Byte.spec');
		local ClassInfo is objWrapper: (name: 'Object', baseClass: '', members: []);
		objWrapper:setOuterNamespace(ns: 'base:core');
		objWrapper:setSourceFile(file: 'stdlib/src/base/core/Object.spec');
		local ClassInfo is strCls: (name: 'String', baseClass: 'Object', members: []);
		strCls:setOuterNamespace(ns: 'base:core');
		strCls:setSourceFile(file: 'stdlib/src/base/core/String.spec');
		local ClassInfo is userCls: (name: 'UserBox', baseClass: 'Class', members: []);
		userCls:setOuterNamespace(ns: 'app');
		userCls:setSourceFile(file: 'app/UserBox.spec');

		local Function of String(String) is fakeHash: local Function of String(String is ns){
			if { ns == 'base:struct' } then { return 'H_STRUCT'; }
			if { ns == 'base:core' } then { return 'H_CORE'; }
			return '';
		};
		local Function of ClassInfo(String) is proberResolve: local Function of ClassInfo(String is nm){
			if { nm == 'Byte' } then { return byteWrapper; }
			if { nm == 'Object' } then { return objWrapper; }
			if { nm == 'String' } then { return strCls; }
			if { nm == 'UserBox' } then { return userCls; }
			return ClassInfo:EMPTY;
		};
		local Function of ClassInfo(String) is writerResolve: local Function of ClassInfo(String is nm){
			if { nm == 'String' } then { return strCls; }
			if { nm == 'UserBox' } then { return userCls; }
			return ClassInfo:EMPTY;
		};

		local String is byteProbe: LibCachePolicy:specMerkleLayoutHash(
			sName: 'cls_spec_base_struct_List__Byte', tplNs: 'base:struct', tArgs: [Type(name: 'Byte')],
			libDirPrefixes: [], hashNs: fakeHash, resolveArgClass: proberResolve
		);
		local String is byteWrite: LibCachePolicy:specMerkleLayoutHash(
			sName: 'cls_spec_base_struct_List__Byte', tplNs: 'base:struct', tArgs: [Type(name: 'Byte')],
			libDirPrefixes: [], hashNs: fakeHash, resolveArgClass: writerResolve
		);
		Assert:areEqualString(byteWrite, byteProbe);
		Assert:isTrue(byteProbe:contains(needle: 'prim:Byte:0:0'));

		local String is objProbe: LibCachePolicy:specMerkleLayoutHash(
			sName: 'cls_spec_base_struct_List__Object', tplNs: 'base:struct', tArgs: [Type(name: 'Object')],
			libDirPrefixes: [], hashNs: fakeHash, resolveArgClass: proberResolve
		);
		local String is objWrite: LibCachePolicy:specMerkleLayoutHash(
			sName: 'cls_spec_base_struct_List__Object', tplNs: 'base:struct', tArgs: [Type(name: 'Object')],
			libDirPrefixes: [], hashNs: fakeHash, resolveArgClass: writerResolve
		);
		Assert:areEqualString(objWrite, objProbe);
		Assert:isTrue(objProbe:contains(needle: 'prim:Object:0:0'));

		local String is strProbe: LibCachePolicy:specMerkleLayoutHash(
			sName: 'cls_spec_base_struct_List__String', tplNs: 'base:struct', tArgs: [Type(name: 'String')],
			libDirPrefixes: [], hashNs: fakeHash, resolveArgClass: proberResolve
		);
		Assert:isTrue(strProbe:contains(needle: 'String@base:core=H_CORE'));

		local String is userProbe: LibCachePolicy:specMerkleLayoutHash(
			sName: 'cls_spec_base_struct_List__UserBox', tplNs: 'base:struct', tArgs: [Type(name: 'UserBox')],
			libDirPrefixes: [], hashNs: fakeHash, resolveArgClass: proberResolve
		);
		Assert:areEqualString('', userProbe);
		Assert:isTrue(LibCachePolicy:isNoEmitBuiltin(cls: byteWrapper));
		Assert:isTrue(LibCachePolicy:isNoEmitBuiltin(cls: objWrapper));
		Assert:isFalse(LibCachePolicy:isNoEmitBuiltin(cls: strCls));
	}

	Function is testGenericMethodBodiesPreservedInOmittedSpeci(){
		local Member is plainM: (kind: MemberKind:METHOD, name: 'ping', memberType: Type(name: 'Int'));
		plainM:body: [Statement:Return(returnExpr: Expression:NumberLit(value: 1, text: '1'), hasReturnExpr: true)];

		local Member is genM: (kind: MemberKind:METHOD, name: 'wrap', memberType: Type(name: 'R'));
		genM:params: [Parameter(name: 'val', paramType: Type(name: 'R'))];
		genM:body: [Statement:Return(returnExpr: Expression:Ident(name: 'val'), hasReturnExpr: true)];

		local ClassInfo is cls: (name: 'ScopeLike', baseClass: 'Class', members: [plainM, genM]);
		cls:setOuterNamespace(ns: 'base:sys');
		Assert:isTrue(LibCachePolicy:hasGenericMethod(cls: cls));
		Assert:isFalse(plainM:isGenericTemplate());
		Assert:isTrue(genM:isGenericTemplate());

		local String is blob: AstBinaryCodec():encodeClasses(classes: [cls], includeMethodBodies: false);
		local [ClassInfo] is decoded: AstBinaryCodec():decodeClasses(data: blob);
		Assert:areEqualInt(1, decoded:length());
		local ClassInfo is outCls: decoded:get(index: 0);
		Assert:isTrue(outCls:bodiesOmitted);
		Assert:areEqualInt(2, outCls:members:length());
		Assert:areEqualInt(0, outCls:members:get(index: 0):body:length());
		Assert:areEqualInt(1, outCls:members:get(index: 1):body:length());
	}

	Function is testCompilerFingerprintStatMemoAndInvalidation(){
		local String is tmpBin: "{{Uri:systemTempDir()}}/spec_fp_test_{{Process:getPid()}}_{{Process:clockMs()}}.bin";
		File:fileWrite(path: tmpBin, content: 'fake-compiler-binary-v1');
		local String is fp1: PackageCacheKey:compilerFingerprint(exePath: tmpBin);
		local String is fp2: PackageCacheKey:compilerFingerprint(exePath: tmpBin);
		Assert:isTrue(fp1 != '');
		Assert:areEqualString(fp1, fp2);

		File:fileWrite(path: tmpBin, content: 'fake-compiler-binary-v2-changed-size');
		local String is fp3: PackageCacheKey:compilerFingerprint(exePath: tmpBin);
		Assert:isTrue(fp3 != '');
		Assert:isTrue(fp3 != fp1);

		File:fileRemove(path: tmpBin);
	}
}
