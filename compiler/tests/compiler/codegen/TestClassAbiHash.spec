#! Package tests:compiler:codegen
#! Unit tests for ClassAbiHash invalidation completeness and PackageCacheKey fingerprinting.

Class of SpecUnitTest is TestClassAbiHash{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'lexer', [Lexer, Token]],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'ast', [ClassInfo, ProgramNode]],
		['base', 'compiler', 'ir', [ClassAbiHash, as PackageCacheKey()]],
		['base', 'sys', [as File(), as Uri()]]
	];

	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of String is hashSource(String is src, String is targetName){
		local Lexer is lx: (source: src);
		local [Token] is toks: lx:tokenize();
		local Parser is ps: (tokens: toks);
		local ProgramNode is prog: ps:parseProgram();
		local ClassAbiHash is h: ();
		h:prepare(classes: prog:classes);
		local [ClassInfo] is grp: [];
		each prog:classes { (ClassInfo is cls)
			if { cls:name == targetName } then { grp:push(item: cls); }
		}
		return h:hashClassGroup(clsName: "cls_{{targetName}}", clsGroup: grp);
	}

	Function is testMethodAndFieldModifiersInvalidateHash(){
		local String is baseSrc: "Class is A {\n\tFunction of Int is f(){ return 1; }\n}\n";
		local String is localSrc: "Class is A {\n\tlocal Function of Int is f(){ return 1; }\n}\n";
		local String is replaceSrc: "Class is A {\n\treplace Function of Int is f(){ return 1; }\n}\n";
		local String is asSrc: "Class is A {\n\tas Function of Int is f(){ return 1; }\n}\n";

		local String is hBase: hashSource(src: baseSrc, targetName: 'A');
		local String is hLocal: hashSource(src: localSrc, targetName: 'A');
		local String is hReplace: hashSource(src: replaceSrc, targetName: 'A');
		local String is hAs: hashSource(src: asSrc, targetName: 'A');

		Assert:isTrue(hBase != hLocal);
		Assert:isTrue(hBase != hReplace);
		Assert:isTrue(hBase != hAs);
		Assert:isTrue(hLocal != hReplace);

		local String is f1: "Class is B {\n\tInt is x: 1;\n}\n";
		local String is f2: "Class is B {\n\tInt is x: 2;\n}\n";
		local String is f3: "Class is B {\n\tmerge Int is x: 1;\n}\n";
		Assert:isTrue(hashSource(src: f1, targetName: 'B') != hashSource(src: f2, targetName: 'B'));
		Assert:isTrue(hashSource(src: f1, targetName: 'B') != hashSource(src: f3, targetName: 'B'));
	}

	Function is testGenericBaseTypeNodesAndDefaultsInvalidateHash(){
		local String is g1: "Class is Box of T: Int { T is v; }\nClass of Box of Int is Child {}\n";
		local String is g2: "Class is Box of T: String { T is v; }\nClass of Box of Int is Child {}\n";
		local String is g3: "Class is Box of T: Int { T is v; }\nClass of Box of String is Child {}\n";

		Assert:isTrue(hashSource(src: g1, targetName: 'Box') != hashSource(src: g2, targetName: 'Box'));
		Assert:isTrue(hashSource(src: g1, targetName: 'Child') != hashSource(src: g3, targetName: 'Child'));
	}

	Function is testCastableAndUsingAliasInvalidateHash(){
		local String is c1: "Class is Tgt1 { Int is a: 1; }\nClass is Tgt2 { Int is b: 2; }\nClass is Src {\n\t[String] is castable: ['Tgt1'];\n}\n";
		local String is c2: "Class is Tgt1 { Int is a: 1; }\nClass is Tgt2 { Int is b: 2; }\nClass is Src {\n\t[String] is castable: ['Tgt2'];\n}\n";
		Assert:isTrue(hashSource(src: c1, targetName: 'Src') != hashSource(src: c2, targetName: 'Src'));

		local String is a1: "Class is Orig {\n\treplace [String] is namespace: ['p'];\n\tInt is x: 1;\n}\nClass is User {\n\tmerge [[String]] is using: [['p', Orig as Aliased]];\n\tAliased is ref;\n}\n";
		local String is a2: "Class is Orig {\n\treplace [String] is namespace: ['p'];\n\tString is x: '';\n}\nClass is User {\n\tmerge [[String]] is using: [['p', Orig as Aliased]];\n\tAliased is ref;\n}\n";
		Assert:isTrue(hashSource(src: a1, targetName: 'User') != hashSource(src: a2, targetName: 'User'));
	}

	Function is testCompilerFingerprintDetectsMidBinaryByteFlip(){
		local String is tmpDir: Uri:systemTempDir();
		local String is pBin: "{{tmpDir}}/spec_fp_test_bin.dat";
		local String is pad: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
		local Array of String is padParts: Array();
		times 2048 { (Int is _i) padParts:add(item: pad); }
		local String is bigPad: padParts:join(separator: '');
		File:fileWrite(path: pBin, content: "{{bigPad}}X{{bigPad}}Y{{bigPad}}");
		local String is fp1: PackageCacheKey:compilerFingerprint(exePath: pBin);
		File:fileWrite(path: pBin, content: "{{bigPad}}Z{{bigPad}}Y{{bigPad}}");
		local String is fp2: PackageCacheKey:compilerFingerprint(exePath: pBin);
		File:fileRemove(path: pBin);
		Assert:areEqualInt(64, fp1:length());
		Assert:isTrue(fp1 != fp2);
		Assert:areEqualString('', PackageCacheKey:fileSha256(path: "{{tmpDir}}/spec_nonexistent_file_xyz_999.spec"));
	}

	Function is testLazyInitNormalizedAndBodyInvariant(){
		local String is l1: "Class is L {\n\tInt is v: lazy({ return 1; });\n}\n";
		local String is l2: "Class is L {\n\tInt is v: lazy({ local Int is a: 2; return a; });\n}\n";
		local String is l3: "Class is L {\n\tInt is v: 1;\n}\n";
		Assert:areEqualString(hashSource(src: l1, targetName: 'L'), hashSource(src: l2, targetName: 'L'));
		Assert:isTrue(hashSource(src: l1, targetName: 'L') != hashSource(src: l3, targetName: 'L'));

		local String is k1: PackageCacheKey:computePackageKey(
			compilerId: 'c1', flagsKey: 'f1', pkgName: 'cls_p',
			sourcePaths: ['stdlib/src/base/struct/List.spec'], layoutHash: 'h1'
		);
		local String is k2: PackageCacheKey:computePackageKey(
			compilerId: 'c1', flagsKey: 'f1', pkgName: 'cls_p',
			sourcePaths: ['./stdlib/src/base/struct/List.spec'], layoutHash: 'h1'
		);
		Assert:areEqualString(k1, k2);
	}
}
