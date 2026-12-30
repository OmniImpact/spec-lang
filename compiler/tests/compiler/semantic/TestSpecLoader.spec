#! Loader port check: multi-file loading, package resolution, the root
#! lattice preloads and implicit-Any parenting.

Class of SpecUnitTest is TestSpecLoader{
	replace [String] is namespace: ['test'];

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'sys', as File()]
	];

	replace [Str] is testGroup: ['compiler', 'semantic'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function of String is sampleAppSource(){
		return "Class is Greeter{
	local String is greeting;
	Function is init(String is g){
		:greeting: g;
	}
	replace Function of String is toString(){
		return 'Greeter(' . :greeting . ')';
	}
}
Class of Greeter is LoudGreeter{

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as File()],
		['base', 'sys', as Output()]
	];
	replace Function of String is toString(){
		return 'LOUD ' . :greeting;
	}
}
Class is LoaderE2E{
	replace Function is init(Map of String is args){
		local Greeter is g: LoudGreeter:init(g: 'hi');
		Output:line(text: g:toString());
	}
	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as File()],
		['base', 'sys', as Output()]
	];
}";
	}

	Function is testMultiFileLoadWithZeroErrors(){
		fileWrite(path: 'compiler/tests/compiler/semantic/.loader_app_tmp.spec', content: :sampleAppSource());

		local PluginRegistry is plugins: ();
		plugins:register(plugin: SpecObjPlugin());
		plugins:register(plugin: SpecStructPlugin());
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		loader:loadProgram(rootPath: 'compiler/tests/compiler/semantic/.loader_app_tmp.spec');

		Assert:isTrue(loader:loadedFileCount() >= 6);
		Assert:areEqualInt(0, loader:getParseErrors():length());

		fileRemove(path: 'compiler/tests/compiler/semantic/.loader_app_tmp.spec');
	}

	Function is testRootLatticeAndImplicitAny(){
		fileWrite(path: 'compiler/tests/compiler/semantic/.loader_app_tmp.spec', content: :sampleAppSource());

		local PluginRegistry is plugins: ();
		plugins:register(plugin: SpecObjPlugin());
		plugins:register(plugin: SpecStructPlugin());
		local Loader is probe: ();
		probe:setPlugins(plugins: plugins);
		local ProgramNode is classes: probe:loadProgram(rootPath: 'compiler/tests/compiler/semantic/.loader_app_tmp.spec');
		local LoaderE2EHelper is h: ();

		Assert:isTrue(h:hasClass(classes: classes, name: 'String'));
		Assert:isTrue(h:hasClass(classes: classes, name: 'Any'));
		Assert:isTrue(h:hasClass(classes: classes, name: 'Class'));
		Assert:areEqualString('Greeter', h:baseOf(classes: classes, name: 'LoudGreeter'));
		Assert:areEqualString('Class', h:baseOf(classes: classes, name: 'Greeter'));
		Assert:areEqualString('Loadable', h:baseOf(classes: classes, name: 'Class'));
		Assert:areEqualString('Any', h:baseOf(classes: classes, name: 'Stringable'));
		Assert:isTrue(h:baseOf(classes: classes, name: 'Loadable') == 'Any' || h:baseOf(classes: classes, name: 'Loadable') == 'base:sysinternal:Loadable');

		fileRemove(path: 'compiler/tests/compiler/semantic/.loader_app_tmp.spec');
	}

	Function is testUnresolvableImportReported(){
		fileWrite(path: 'compiler/tests/compiler/semantic/.loader_bad_tmp.spec', content: "Class is BadImporter{
	replace Function is init(Map of String is args){
	}
	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['no', 'such', 'Package'],
		['base', 'sys', as File()],
		['base', 'sys', as Output()]
	];
}");
		local PluginRegistry is plugins: ();
		plugins:register(plugin: SpecObjPlugin());
		plugins:register(plugin: SpecStructPlugin());
		local Loader is bloader: ();
		bloader:setPlugins(plugins: plugins);
		bloader:loadProgram(rootPath: 'compiler/tests/compiler/semantic/.loader_bad_tmp.spec');

		Assert:isTrue(bloader:getParseErrors():length() > 0);

		fileRemove(path: 'compiler/tests/compiler/semantic/.loader_bad_tmp.spec');
	}
}

## Test helper: class lookups over a loaded program.
Class is LoaderE2EHelper{
	replace [String] is namespace: ['test'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'iterator'],
		['base', 'sys', as File()],
		['base', 'sys', as Output()]
	];

	Function of Boolean is hasClass(ProgramNode is classes, String is name){
		local Boolean is res: false;
		local Int is ci: 0;
		while { !res && ci < classes:classes:length() } {
			if { classes:classes:get(index: ci):name == name } then {
				res: true;
			}
			ci++;
		}
		return res;
	}

	Function of String is baseOf(ProgramNode is classes, String is name){
		local String is res: '';
		local Int is ci: 0;
		while { ci < classes:classes:length() } {
			local ClassInfo is c: classes:classes:get(index: ci);
			if { c:name == name } then {
				res: c:baseClass;
			}
			ci++;
		}
		return res;
	}

	Function of Int is memberCount(ProgramNode is classes, String is name){
		local Int is res: 0;
		local Int is ci: 0;
		while { ci < classes:classes:length() } {
			local ClassInfo is c: classes:classes:get(index: ci);
			if { c:name == name } then {
				res: c:members:length();
			}
			ci++;
		}
		return res;
	}
}
