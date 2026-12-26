#! specunit: suite
#! Unit tests for AstBinaryCodec round-trip fidelity across statements,
#! expressions, metadata, concrete stdlib classes, and generic templates.

Class of SpecUnitTest is TestAstBinaryCodec{
	replace [String] is namespace: ['testast'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'ast', [
			AstBinaryCodec, ClassInfo, Member, MemberKind, Primitive,
			Type, SemType, Statement, Expression, CallData, NamedArg, ProgramNode
		]],
		['base', 'compiler', 'lexer', [Lexer, Token]],
		['base', 'compiler', 'parser', Parser],
		['base', 'sys', as File()],
		['base', 'iterator']
	];

	replace [Str] is testGroup: ['compiler', 'parser'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of [ClassInfo] is parseFileClasses(String is path){
		local String is src: File:fileReadResult(path: path):unwrapOr(default: '');
		Assert:isTrue(src:length() > 0);
		local Lexer is lx: (source: src);
		local [Token] is toks: lx:tokenize();
		local Parser is p: (tokens: toks);
		local ProgramNode is prog: p:parseProgram();
		Assert:areEqualInt(0, p:getErrors():length());
		return prog:classes;
	}

	Function is testExpressionMetadataAndVariantsRoundTrip(){
		local AstBinaryCodec is codec: ();
		local Expression is recv: Expression:Path(segments: ['obj', 'sub']);
		recv:setLine(line: 14, col: 3, length: 7);
		recv:semType: SemType:Named(path: ['base', 'Foo'], params: [SemType:Prim(kind: Primitive:INT)]);
		recv:pathRootType: 'RootCls';
		recv:parenthesized: true;
		recv:methodRefOwner: 'Foo';
		recv:methodRefName: 'bar';
		recv:methodRefOverload: 2;
		recv:methodRefIsHeld: true;
		recv:methodRefIsCtor: false;
		recv:methodRefBoundArity: 1;

		local CallData is cd: (target: recv, name: 'run', args: [NamedArg(name: 'k', value: Expression:NumberLit(value: -42, text: '-42'))]);
		cd:bareProvider: 'Helper';
		cd:isBareCall: true;
		cd:isInfixCall: true;
		cd:endedWithBlock: true;
		cd:overloadIndex: 3;

		local Expression is callExpr: Expression:Call(call: cd);
		callExpr:setLine(line: 15, col: 5, length: 12);
		callExpr:implicitCtorType: 'Box';
		callExpr:implicitCtorOverload: 1;
		callExpr:implicitCtorInnerSem: SemType:ArrayOf(elem: SemType:Named(path: ['String'], params: []));

		local String is blob: codec:encodeExpression(expr: callExpr);
		local Expression is dec: codec:decodeExpression(data: blob);
		local String is blob2: codec:encodeExpression(expr: dec);
		Assert:areEqualString(blob, blob2);
		Assert:areEqualInt(15, dec:line);
		Assert:areEqualInt(5, dec:col);
		Assert:areEqualInt(12, dec:length);
		Assert:areEqualString('Box', dec:implicitCtorType);
		Assert:areEqualInt(1, dec:implicitCtorOverload);
		Assert:areEqualString(callExpr:implicitCtorInnerSem:toKey(), dec:implicitCtorInnerSem:toKey());

		local Boolean is matched: false;
		match dec when [
			Expression:Call: local Function(CallData is dc){
				matched: true;
				Assert:areEqualString('run', dc:name);
				Assert:areEqualString('Helper', dc:bareProvider);
				Assert:isTrue(dc:isBareCall);
				Assert:isTrue(dc:isInfixCall);
				Assert:isFalse(dc:isImplicitCtor);
				Assert:isTrue(dc:endedWithBlock);
				Assert:areEqualInt(3, dc:overloadIndex);
				Assert:areEqualString('RootCls', dc:target:pathRootType);
				Assert:isTrue(dc:target:parenthesized);
				Assert:areEqualString('Foo', dc:target:methodRefOwner);
				Assert:areEqualString('bar', dc:target:methodRefName);
				Assert:areEqualInt(2, dc:target:methodRefOverload);
				Assert:isTrue(dc:target:methodRefIsHeld);
				Assert:areEqualInt(1, dc:target:methodRefBoundArity);
			},
			else: {}
		];
		Assert:isTrue(matched);
	}

	Function is testAllStatementVariantsRoundTrip(){
		local AstBinaryCodec is codec: ();
		local [Statement] is stmts: [
			Statement:VarDecl(
				modifiers: ['local'],
				varType: Type:readOnly(inner: Type(name: 'String')),
				varName: 'x',
				initExpr: Expression:StringLit(value: 'hi'),
				hasInit: true
			):setLine(line: 10, col: 2),
			Statement:Assign(
				assignTarget: Expression:Ident(name: 'x'),
				assignValue: Expression:Binary(op: '.', left: Expression:Ident(name: 'x'), right: Expression:StringLit(value: '!'))
			):setLine(line: 11, col: 2),
			Statement:Return(returnExpr: Expression:Ident(name: 'x'), hasReturnExpr: true):setLine(line: 12, col: 2),
			Statement:Expr(exprStmt: Expression:BoolLit(value: true)):setLine(line: 13, col: 2),
			Statement:Forward(forwardArgs: [NamedArg(name: 'a', value: Expression:FloatLit(text: '3.5'))]):setLine(line: 14, col: 2)
		];
		each stmts { (Statement is s)
			local String is b1: codec:encodeStatement(stmt: s);
			local Statement is d: codec:decodeStatement(data: b1);
			local String is b2: codec:encodeStatement(stmt: d);
			Assert:areEqualString(b1, b2);
			Assert:areEqualInt(s:line, d:line);
			Assert:areEqualInt(s:col, d:col);
		}
	}

	Function is testRealStdlibConcreteAndGenericRoundTrip(){
		local AstBinaryCodec is codec: ();
		local [ClassInfo] is classes: [];
		each parseFileClasses(path: 'stdlib/src/base/sys/Path.spec') { (ClassInfo is c) classes:push(item: c); }
		each parseFileClasses(path: 'stdlib/src/base/struct/Array.spec') { (ClassInfo is c) classes:push(item: c); }
		Assert:isTrue(classes:length() >= 2);

		local String is blob1: codec:encodeClasses(classes: classes, includeMethodBodies: true);
		local [ClassInfo] is decoded: codec:decodeClasses(data: blob1);
		Assert:areEqualInt(classes:length(), decoded:length());

		local String is blob2: codec:encodeClasses(classes: decoded, includeMethodBodies: true);
		Assert:areEqualString(blob1, blob2);

		range 0 classes:length() { (Int is i)
			local ClassInfo is orig: classes:get(index: i);
			local ClassInfo is dec: decoded:get(index: i);
			Assert:areEqualString(orig:name, dec:name);
			Assert:areEqualString(orig:namespaceJoined(), dec:namespaceJoined());
			Assert:areEqualInt(orig:typeParams:length(), dec:typeParams:length());
			Assert:areEqualInt(orig:members:length(), dec:members:length());
		}
	}

	Function is testOmitConcreteBodiesKeepsGenericBodies(){
		local AstBinaryCodec is codec: ();
		local [ClassInfo] is classes: [];
		each parseFileClasses(path: 'stdlib/src/base/sys/Path.spec') { (ClassInfo is c) classes:push(item: c); }
		each parseFileClasses(path: 'stdlib/src/base/struct/Array.spec') { (ClassInfo is c) classes:push(item: c); }

		local String is fullBlob: codec:encodeClasses(classes: classes, includeMethodBodies: true);
		local String is ifaceBlob: codec:encodeClasses(classes: classes, includeMethodBodies: false);
		Assert:isTrue(ifaceBlob:length() < fullBlob:length());

		local [ClassInfo] is decoded: codec:decodeClasses(data: ifaceBlob);
		Assert:areEqualInt(classes:length(), decoded:length());
		local Boolean is sawConcreteOmitted: false;
		local Boolean is sawGenericKept: false;
		each decoded { (ClassInfo is c)
			if { c:name == 'Path' } then {
				each c:members { (Member is m)
					if { m:kind == MemberKind:METHOD && m:explicitTypeParams:length() == 0 } then {
						Assert:areEqualInt(0, m:body:length());
						sawConcreteOmitted: true;
					}
				}
			}
			if { c:name == 'Array' } then {
				each c:members { (Member is m)
					if { m:kind == MemberKind:METHOD && m:body:length() > 0 } then {
						sawGenericKept: true;
					}
				}
			}
		}
		Assert:isTrue(sawConcreteOmitted);
		Assert:isTrue(sawGenericKept);
	}

	Function is testCorruptAndInvalidHeaderRejected(){
		local AstBinaryCodec is codec: ();
		Assert:areEqualInt(0, codec:decodeClasses(data: ''):length());
		Assert:areEqualInt(0, codec:decodeClasses(data: 'NOPE1234'):length());
		local [ClassInfo] is pathClasses: parseFileClasses(path: 'stdlib/src/base/sys/Path.spec');
		local String is validBlob: codec:encodeClasses(classes: pathClasses, includeMethodBodies: true);
		local String is truncated: validBlob:substring(start: 0, end: validBlob:length() / 2);
		Assert:areEqualInt(0, codec:decodeClasses(data: truncated):length());
		local Expression is badExpr: codec:decodeExpression(data: 'BAD');
		local Boolean is isUnk: match(on: badExpr, when: [Expression:Unknown: { true }, else: { false }]);
		Assert:isTrue(isUnk);
	}
}
