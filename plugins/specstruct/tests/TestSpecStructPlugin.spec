#! specunit: suite
#! Tests SpecStructPlugin: [T] -> List and [K: V] -> Table shorthand configuration.

Class of SpecUnitTest is TestSpecStructPlugin{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specstruct', SpecStructPlugin]
	];

	replace [Str] is testGroup: ['plugins', 'specstruct'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testPluginMetadata(){
		local SpecStructPlugin is p: ();
		Assert:areEqualString('specstruct', p:pluginName());
		Assert:areEqualString('List', p:listType());
		Assert:areEqualString('Table', p:tableType());
		Assert:areEqualInt(0, p:declarationHeaders():length());
		Assert:areEqualInt(0, p:enumHeaders():length());
		Assert:areEqualInt(0, p:valueTypeHeaders():length());
	}

	Function is testRegistryConfiguresCollectionShorthand(){
		local PluginRegistry is reg: ();
		reg:register(plugin: SpecStructPlugin());
		Assert:areEqualString('List', reg:listType());
		Assert:areEqualString('Table', reg:tableType());
	}

	Function is testListAndTableShorthandWork(){
		local [Int] is xs: [10, 20, 30];
		Assert:areEqualInt(3, xs:length());
		Assert:areEqualInt(20, xs:get(index: 1, default: 0));

		local [String: Int] is tbl: ['a': 1, 'b': 2];
		Assert:areEqualInt(2, tbl:length());
		Assert:areEqualInt(1, tbl:get(key: 'a', default: 0));
	}
}
