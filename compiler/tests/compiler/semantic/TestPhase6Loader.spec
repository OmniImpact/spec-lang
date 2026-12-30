#! SpecUnit sweep (from phase6_loader_test.spec): the module loader —
#! root-file load with package resolution through the resolver cascade
#! (spec/lib stdlib first), and clean parse error reporting.

Class of SpecUnitTest is TestPhase6Loader{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'iterator'],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'sys', as Output()],
		['base', 'compiler', 'ast', ProgramNode]
	];

	replace [Str] is testGroup: ['compiler', 'semantic'];
	replace TestScope is testScope: TestScope:SURFACE;

	# 1. Single file / hello world: the load itself exercises package
	# resolution — the hello program's array-form using pulled the io
	# package through the resolver cascade (spec/lib stdlib first).
	Function is testLoadHelloWorldProgram(){
		local PluginRegistry is plugins: ();
		plugins:register(plugin: SpecObjPlugin());
		plugins:register(plugin: SpecStructPlugin());
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		local ProgramNode is helloProg: loader:loadProgram(rootPath: 'examples/helloworld/src/HelloWorld.spec');
		Assert:isTrue(helloProg:classes:length() >= 1);
		Assert:isTrue(loader:loadedFileCount() >= 1);
		Assert:areEqualInt(0, loader:getParseErrors():length());
	}
}
