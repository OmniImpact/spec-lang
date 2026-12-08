#! SpecUnit sweep (from stdlib_reflection_test.spec): the standard
#! library refactoring surface — SourceLocation & StackFrame, the meta
#! AST Type/Parameter/Member/ClassInfo records, and the meta AST
#! Expression/Statement kinds.

Class of SpecUnitTest is TestStdlibReflection{

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'sys', SourceLocation],
		['base', 'sys', StackFrame],
		['base', 'compiler', 'ast', [Type, Parameter, Member, MemberKind, ClassInfo, Statement, Expression]]
	];

	replace [Str] is testGroup: ['compiler', 'parser'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## 1. SourceLocation & StackFrame: the frame carries its class and
	## method identity.
	Function is testStackFrameIdentity(){
		local SourceLocation is loc: (file: 'Player.spec', line: 42, col: 15);
		local StackFrame is frame: (location: loc, className: 'Player', methodName: 'takeDamage');
		Assert:areEqualString('Player', frame:getClassName());
		Assert:areEqualString('takeDamage', frame:getMethodName());
	}

	## 2. Type reflection: genericity flags on simple and parameterized
	## types.
	Function is testTypeReflection(){
		local Type is intType: (name: 'Int');
		local [Type] is arrParams: [];
		arrParams:push(item: Type(name: 'String'));
		local Type is arrType: (name: 'Array');
		arrType:params: arrParams;
		Assert:isTrue(arrType:isGeneric());
		Assert:isFalse(intType:isGeneric());
	}

	## 2b. The parameterized type renderings the old run printed.
	Function is testTypeRendering(){
		local Type is intType: (name: 'Int');
		local [Type] is arrParams: [];
		arrParams:push(item: Type(name: 'String'));
		local Type is arrType: (name: 'Array');
		arrType:params: arrParams;
		local [Type] is mapParams: [];
		mapParams:push(item: Type(name: 'String'));
		mapParams:push(item: Type(name: 'Int'));
		local Type is mapType: (name: 'Map');
		mapType:params: mapParams;
		Assert:areEqualString('Int', intType:toString());
		Assert:areEqualString('Array of String', arrType:toString());
		Assert:areEqualString('Map[String, Int]', mapType:toString());
	}

	## 3. ClassInfo & Member reflection: the record fields hold what was
	## constructed into them.
	Function is testClassInfoAndMember(){
		local Type is intType: (name: 'Int');
		local Parameter is param1: (name: 'amount', paramType: intType);
		local [Parameter] is params: [];
		params:push(item: param1);

		local [Statement] is body: [];
		local Member is methodMem: (kind: MemberKind:METHOD);
		methodMem:modifiers: ['replace', 'local'];
		methodMem:memberType: intType;
		methodMem:name: 'heal';
		methodMem:params: params;
		methodMem:body: body;

		local [Member] is members: [];
		members:push(item: methodMem);

		local ClassInfo is cls: (name: 'Healer', baseClass: 'Entity', members: members);
		Assert:areEqualString('Healer', cls:name);
		Assert:areEqualString('Entity', cls:baseClass);
		Assert:areEqualInt(1, cls:members:length());
		Assert:areEqualString('heal', methodMem:name);
		Assert:areEqualInt(1, methodMem:params:length());
	}

	## 4. Meta AST Expression & Statement: the assign statement wires its
	## target and value, and the variant/kind reads back.
	Function is testMetaAstKinds(){
		local Expression is numExpr: Expression:NumberLit(value: 100, text: '100');
		local Expression is identExpr: Expression:Ident(name: 'health');

		local Statement is assignStmt: Statement:Assign(assignTarget: identExpr, assignValue: numExpr);
		Assert:areEqualString('Assign', assignStmt:name());
		Assert:areEqualString('NumberLit', numExpr:name());
	}
}
