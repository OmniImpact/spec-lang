#! Two-pass parser tests: Pass 1 header/signature parsing, deferred body token
#! capture (including braces inside strings/templates), Pass 2 serial & parallel
#! body parsing, and InfixRegistry lookup.

Class of SpecUnitTest is TestTwoPassParser{
	replace [String] is namespace: ['test'];

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', [Parser, InfixRegistry, InfixSignature]],
		['base', 'compiler', 'loader', [Loader, Pass2BodyParser]],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind]],
		['base', 'sys', as File()],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace [Str] is testGroup: ['compiler', 'parser'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testPass1DefersBodiesAndHandlesStringBraces(){
		local String is src: '''Class is Sample{
	replace [String] is namespace: ['demo'];
	Int is count: 42;
	Function of String is greet(String is who){
		local String is raw: '{ not a brace }';
		local String is tpl: "hello {{who}} { ok }";
		if({ count > 0 }, {
			return tpl;
		});
		return raw;
	}
	Class is Inner{
		Function of Int is one(){
			return 1;
		}
	}
}''';
		local Lexer is lex: (source: src);
		local Parser is p: (tokens: []);
		p:setLexer(lexer: lex);
		local ProgramNode is prog: p:parseProgramHeaders();

		Assert:isFalse(p:hasErrors());
		Assert:areEqualInt(1, prog:classes:length());

		local ClassInfo is cls: prog:classes:get(index: 0);
		Assert:areEqualString('Sample', cls:name);

		local Boolean is sawGreet: false;
		local Boolean is sawInnerOne: false;
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == 'greet' } then {
				sawGreet: true;
				Assert:isTrue(m:hasDeferredBody);
				Assert:areEqualInt(0, m:body:length());
				Assert:isTrue(m:deferredBodyTokens:length() > 0);
			}
			if { m:kind == MemberKind:CLASS && m:name == 'Inner' } then {
				local ClassInfo is inner: m:nestedClass;
				times inner:members:length() { (Int is imi)
					local Member is im: inner:members:get(index: imi);
					if { im:kind == MemberKind:METHOD && im:name == 'one' } then {
						sawInnerOne: true;
						Assert:isTrue(im:hasDeferredBody);
						Assert:areEqualInt(0, im:body:length());
					}
				}
			}
		}
		Assert:isTrue(sawGreet);
		Assert:isTrue(sawInnerOne);

		local [String] is errs: Pass2BodyParser():parseBodiesSerial(classes: prog:classes, registry: InfixRegistry());
		Assert:areEqualInt(0, errs:length());

		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == 'greet' } then {
				Assert:isFalse(m:hasDeferredBody);
				Assert:areEqualInt(0, m:deferredBodyTokens:length());
				Assert:areEqualInt(4, m:body:length());
			}
			if { m:kind == MemberKind:CLASS && m:name == 'Inner' } then {
				local ClassInfo is inner: m:nestedClass;
				times inner:members:length() { (Int is imi)
					local Member is im: inner:members:get(index: imi);
					if { im:kind == MemberKind:METHOD && im:name == 'one' } then {
						Assert:isFalse(im:hasDeferredBody);
						Assert:areEqualInt(1, im:body:length());
					}
				}
			}
		}
	}

	Function is testParallelPass2ScopedLoad(){
		local String is tmpPath: 'compiler/tests/compiler/parser/.twopass_tmp.spec';
		local String is src: "Class is Alpha{
	Function of Int is a(){ return 1; }
}
Class is Beta{
	Function of Int is b(){ return 2; }
}
Class is Gamma{
	Function of Int is c(){ return 3; }
}
Class is Delta{
	Function of Int is d(){ return 4; }
}";
		fileWrite(path: tmpPath, content: src);

		local Int is errCount: -1;
		local Int is foundBodies: 0;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			local PluginRegistry is plugins: ();
			plugins:register(plugin: SpecObjPlugin());
			plugins:register(plugin: SpecStructPlugin());
			local Loader is loader: ();
			loader:setPlugins(plugins: plugins);
			local ProgramNode is prog: loader:loadProgramScoped(rootPath: tmpPath, scope: scope, threads: 4);
			errCount: loader:getParseErrors():length();
			times prog:classes:length() { (Int is ci)
				local ClassInfo is c: prog:classes:get(index: ci);
				if { c:name == 'Alpha' || c:name == 'Beta' || c:name == 'Gamma' || c:name == 'Delta' } then {
					times c:members:length() { (Int is mi)
						local Member is m: c:members:get(index: mi);
						if { m:kind == MemberKind:METHOD } then {
							Assert:isFalse(m:hasDeferredBody);
							if { m:body:length() == 1 } then {
								foundBodies: foundBodies + 1;
							}
						}
					}
				}
			}
		});

		fileRemove(path: tmpPath);
		Assert:areEqualInt(0, errCount);
		Assert:areEqualInt(4, foundBodies);
	}

	Function is testInfixRegistryLookupAndFreeze(){
		local InfixRegistry is reg: ();
		Assert:isTrue(reg:isEmpty());

		local InfixSignature is sig2: (
			name: 'if',
			minArity: 2,
			maxArity: 2,
			paramNames: ['check', 'then'],
			paramIsFunction: [true, true]
		);
		local InfixSignature is sig3: (
			name: 'if',
			minArity: 3,
			maxArity: 3,
			paramNames: ['check', 'then', 'else'],
			paramIsFunction: [true, true, true]
		);
		reg:addProviderSignature(providerKey: 'base:sys:Conditional', sig: sig2);
		reg:addProviderSignature(providerKey: 'base:sys:Conditional', sig: sig3);
		reg:setClassProviders(classKey: 'demo:App', providers: ['demo:App', 'base:sys:Conditional']);
		reg:freeze();

		Assert:isFalse(reg:isEmpty());
		Assert:isTrue(reg:hasInfix(classKey: 'demo:App', name: 'if'));
		Assert:isFalse(reg:hasInfix(classKey: 'demo:App', name: 'while'));
		Assert:areEqualInt(2, reg:lookupInfix(classKey: 'demo:App', name: 'if'):length());
		Assert:areEqualInt(0, reg:lookupInfix(classKey: 'demo:Other', name: 'if'):length());
	}
}
