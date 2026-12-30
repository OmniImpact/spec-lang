#! priorityPosition: -100
#! SpecUnit sweep (from phase6_codegen_test.spec): the pure-Spec code
#! generator pipeline — parse the target program, load it through the
#! resolver cascade, typecheck, emit LLVM IR, compile it with clang,
#! and execute the produced binary.

Class of SpecUnitTest is TestPhase6Codegen{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'iterator'],
		['base', 'compiler', 'lexer', Token],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'checker', TypeChecker],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'compiler', 'driver', Driver],
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'lower', IrBuilder],
		['base', 'plugin', 'specllvm', LlvmEmitter],
		['base', 'sys', as File()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'checker', TypeError]
	];

	replace [Str] is testGroup: ['compiler', 'codegen'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	## The target program: one HelloCodegen class printing a message,
	## spelled in the current language (as-Output import, replace
	## Function init, class-prefixed Output:line call).
	Function of String is fixtureSource(){
		return "Class is HelloCodegen{\n\treplace [[String]] is using: [\n\t\t['base', 'sys', as Output()]\n\t];\n\treplace Function is init(Map of String is args){\n\t\tlocal String is msg: \"Hello from Pure Spec Code Generator!\";\n\t\tOutput:line(msg);\n\t}\n}";
	}

	# Step 1: lexing & parsing the target program.
	Function is testParseFixtureProgram(){
		local Lexer is lexer: (source: :fixtureSource());
		local [Token] is tokens: lexer:tokenize();
		local Parser is parser: (tokens: tokens);
		local ProgramNode is prog: parser:parseProgram();
		Assert:areEqualInt(1, prog:classes:length());
	}

	# Step 2: the loaded program passes static type checking.
	Function is testLoadedProgramTypechecks(){
		fileWrite(path: '/tmp/pure_spec_fixture.spec', content: :fixtureSource());
		local PluginRegistry is plugins: ();
		plugins:register(plugin: SpecObjPlugin());
		plugins:register(plugin: SpecStructPlugin());
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		local ProgramNode is prog: loader:loadProgram(rootPath: '/tmp/pure_spec_fixture.spec');
		Assert:isTrue(prog:classes:length() >= 1);
		local TypeChecker is tc: ();
		tc:setPlugins(plugins: plugins);
		local [TypeError] is errors: tc:checkProgram(program: prog);
		Assert:areEqualInt(0, errors:length());
	}

	# Steps 3-4: generate the LLVM IR module and write it out.
	Function is testCodegenEmitsAndWritesLlvm(){
		fileWrite(path: '/tmp/pure_spec_fixture.spec', content: :fixtureSource());
		local PluginRegistry is plugins: ();
		plugins:register(plugin: SpecObjPlugin());
		plugins:register(plugin: SpecStructPlugin());
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		local ProgramNode is prog: loader:loadProgram(rootPath: '/tmp/pure_spec_fixture.spec');
		local TypeChecker is tc: ();
		tc:setPlugins(plugins: plugins);
		local [TypeError] is errors: tc:checkProgram(program: prog);
		Assert:areEqualInt(0, errors:length());
		local IrBuilder is irb: ();
		irb:entryInitOwner: 'HelloCodegen';
		irb:entryInitOverloadIndex: 0;
		irb:entryInitTakesMap: true;
		local IrModule is irMod: irb:buildProgram(program: prog, entryClass: 'HelloCodegen');
		local LlvmEmitter is emitter: ();
		local String is llText: emitter:emitModule(mod: irMod);
		fileWrite(path: '/tmp/pure_spec_hello.ll', content: llText);
		Assert:isTrue(llText:length() > 0);
	}

	# Steps 5-6: compile via Driver and execute the binary.
	Function is testGeneratedBinaryCompilesAndRuns(){
		fileWrite(path: '/tmp/pure_spec_fixture.spec', content: :fixtureSource());
		local String is binPath: match(on: Process:osName(), when: [
			'windows': { '/tmp/pure_spec_hello.exe' },
			else: { '/tmp/pure_spec_hello' }
		]);
		local Map of String is cli: Map();
		cli:set(key: 'i', value: '/tmp/pure_spec_fixture.spec');
		cli:set(key: 'o', value: binPath);
		cli:set(key: 'plugin', value: 'specobj,specstruct');
		cli:set(key: 'quiet', value: 'true');
		Driver(args: cli);
		local Int is runCode: Process:execute(command: binPath, args: Array());
		Assert:areEqualInt(0, runCode);
		if { fileExists(path: binPath) } then {
			fileRemove(path: binPath);
		}
		if { fileExists(path: '/tmp/pure_spec_hello.ll') } then {
			fileRemove(path: '/tmp/pure_spec_hello.ll');
		}
		if { fileExists(path: '/tmp/pure_spec_fixture.spec') } then {
			fileRemove(path: '/tmp/pure_spec_fixture.spec');
		}
	}
}
