#! Package base:plugin:specstruct
#! Collection shorthand compiler plugin for Spec: binds `[T]` to `List` and `[K: V]` to `Table`.

Class of ICompilerPlugin is SpecStructPlugin{
	replace [String] is namespace: ['base', 'plugin', 'specstruct'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'plugin', [ICompilerPlugin, PluginCheckContext]]
	];

	replace Function of String is pluginName(){
		return 'specstruct';
	}

	replace Function of [String] is declarationHeaders(){
		return [];
	}

	replace Function of [String] is enumHeaders(){
		return [];
	}

	replace Function of [String] is valueTypeHeaders(){
		return [];
	}

	replace Function of String is listType(){
		return 'List';
	}

	replace Function of String is tableType(){
		return 'Table';
	}

	replace Function of ClassInfo is onDesugarEnum(ClassInfo is cls, String is backingType){
		return cls;
	}

	replace Function is onCheckClass(ClassInfo is cls, PluginCheckContext is ctx){
		return;
	}

	replace Function of String is implicitParentFor(ClassInfo is cls){
		return '';
	}

	replace Function of [String] is implicitRootClasses(){
		return [];
	}

	replace Function is onCheckInstantiate(ClassInfo is cls, String is site, PluginCheckContext is ctx){
		return;
	}
}
