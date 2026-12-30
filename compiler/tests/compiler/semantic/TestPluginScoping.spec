#! specunit: suite
#! Tests per-source-root PluginScopeMap: core-only Any parsing, long-hand List(...)
#! metadata normalization, specobj/specstruct gating, and mixed-scope interop.

Class of SpecUnitTest is TestPluginScoping{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'ast', [ClassInfo, ProgramNode]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'plugin', [PluginRegistry, PluginScopeMap]],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin]
	];

	replace [Str] is testGroup: ['compiler', 'semantic'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testLongestPrefixScopeResolution(){
		local PluginRegistry is core: PluginRegistry:coreOnly();
		local PluginRegistry is full: ();
		full:register(plugin: SpecObjPlugin());
		full:register(plugin: SpecStructPlugin());

		local PluginScopeMap is scopes: ();
		scopes:setDefault(reg: core);
		scopes:addRoot(dir: '/repo/stdlib/src', reg: full);
		scopes:addRoot(dir: '/repo/stdlib/src/core_sub', reg: core);

		Assert:isTrue(scopes:forFile(filePath: '/repo/app/src/Main.spec'):explicitEmpty);
		Assert:areEqualString('specobj,specstruct', scopes:forFile(filePath: '/repo/stdlib/src/base/sys/Output.spec'):pluginSignature());
		Assert:areEqualString('core', scopes:forFile(filePath: '/repo/stdlib/src/core_sub/Bare.spec'):pluginSignature());
	}

	Function is testCoreOnlyParsesAnyAndLongHandListMetadata(){
		local String is src: '''
Any is Greeter{
	Function of String is greet();
}
Any of Greeter is CoreApp{
	List of String is namespace: List('demo', 'core');
	List of List of String is using: List(List('base', 'sys', as Output()));
	replace Function of String is greet(){ return 'hi'; }
	Function is init(){
		local String is s: greet();
	}
}
''';
		local Lexer is lx: (source: src);
		local Parser is p: (tokens: lx:tokenize());
		p:setPlugins(plugins: PluginRegistry:coreOnly());
		local ProgramNode is prog: p:parseProgram();
		Assert:isFalse(p:hasErrors());
		Assert:areEqualInt(2, prog:classes:length());
		local ClassInfo is app: prog:classes:get(index: 1);
		Assert:areEqualString('demo:core', app:namespaceJoined());
	}

	Function is testCoreOnlyRejectsSpecObjAndSpecStructSyntax(){
		local String is badObj: "Interface is IFoo{ Function is ping(); }\n";
		local Lexer is lx1: (source: badObj);
		local Parser is p1: (tokens: lx1:tokenize());
		p1:setPlugins(plugins: PluginRegistry:coreOnly());
		p1:parseProgram();
		Assert:isTrue(p1:hasErrors());

		local String is badStruct: "Any is BadList{\n\t[String] is items: [];\n}\n";
		local Lexer is lx2: (source: badStruct);
		local Parser is p2: (tokens: lx2:tokenize());
		p2:setPlugins(plugins: PluginRegistry:coreOnly());
		p2:parseProgram();
		Assert:isTrue(p2:hasErrors());
	}
}
