#! specunit: suite
#! Verifies that HelloWorldCore compiles and runs with zero specobj/specstruct
#! plugins while interoperating with stdlib, and that specobj/specstruct syntax
#! is rejected in core-only mode.

Class of SpecUnitTest is TestHelloWorldCore{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'sys', as File()]
	];

	replace [Str] is testGroup: ['examples', 'helloworld-core'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testCoreSourceParsesWithEmptyPluginRegistry(){
		local String is src: File:fileRead(path: 'examples/helloworld-core/src/HelloWorldCore.spec', default: '');
		Assert:isTrue(src:length() > 0);
		local Lexer is lx: (source: src);
		local Parser is p: (tokens: lx:tokenize());
		p:setPlugins(plugins: PluginRegistry:coreOnly());
		p:parseProgram();
		Assert:isFalse(p:hasErrors());
	}

	Function is testCoreModeRejectsClassAndShorthand(){
		local Lexer is lx1: (source: "Class is NotAllowed{ Function is init(){} }\n");
		local Parser is p1: (tokens: lx1:tokenize());
		p1:setPlugins(plugins: PluginRegistry:coreOnly());
		p1:parseProgram();
		Assert:isTrue(p1:hasErrors());

		local Lexer is lx2: (source: "Any is Bad{\n\t[Int] is nums: [1, 2];\n}\n");
		local Parser is p2: (tokens: lx2:tokenize());
		p2:setPlugins(plugins: PluginRegistry:coreOnly());
		p2:parseProgram();
		Assert:isTrue(p2:hasErrors());
	}
}
