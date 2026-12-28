#! Package base:compiler:plugin
#! Registry of statically linked compiler plugins consulted by Parser, Loader, and TypeChecker.

Class is PluginRegistry{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'plugin', [ICompilerPlugin, PluginCheckContext]],
		['base', 'struct', Map]
	];

	local [ICompilerPlugin] is plugins: [];
	local Map of Boolean is declHeaderMap: Map();
	local Map of Boolean is enumHeaderMap: Map();
	local Map of Boolean is valueTypeHeaderMap: Map();
	local String is configuredListType: '';
	local String is configuredTableType: '';

	## Registers [plugin] and indexes its declaration, enum, value-type, and collection shorthand hooks.
	Function is register(ICompilerPlugin is plugin){
		plugins:push(item: plugin);
		local [String] is dhs: plugin:declarationHeaders();
		times dhs:length() { (Int is di)
			declHeaderMap:set(key: dhs:get(index: di), value: true);
		}
		local [String] is ehs: plugin:enumHeaders();
		times ehs:length() { (Int is ei)
			enumHeaderMap:set(key: ehs:get(index: ei), value: true);
		}
		local [String] is vhs: plugin:valueTypeHeaders();
		times vhs:length() { (Int is vi)
			valueTypeHeaderMap:set(key: vhs:get(index: vi), value: true);
		}
		local String is lt: plugin:listType();
		if { lt != '' } then {
			configuredListType: lt;
		}
		local String is tt: plugin:tableType();
		if { tt != '' } then {
			configuredTableType: tt;
		}
	}

	## True when no plugins have been registered yet.
	Function of Boolean is isEmpty(){
		return plugins:length() == 0;
	}

	## Returns the number of registered plugins.
	Function of Int is count(){
		return plugins:length();
	}

	## True when [tok] is a registered class-form declaration header.
	## Falls back to 'Class' when no plugins are registered.
	Function of Boolean is isDeclHeader(String is tok){
		if { plugins:length() == 0 } then {
			return tok == 'Class';
		}
		return declHeaderMap:has(key: tok);
	}

	## True when [tok] is a registered enum-form declaration header.
	## Falls back to 'Enum' when no plugins are registered.
	Function of Boolean is isEnumHeader(String is tok){
		if { plugins:length() == 0 } then {
			return tok == 'Enum';
		}
		return enumHeaderMap:has(key: tok);
	}

	## True when [tok] is a registered value-type declaration header.
	Function of Boolean is isValueTypeHeader(String is tok){
		return valueTypeHeaderMap:has(key: tok);
	}

	## Returns the configured `[T]` list backing type name (defaults to `'List'`).
	Function of String is listType(){
		if { configuredListType != '' } then {
			return configuredListType;
		}
		return 'List';
	}

	## Returns the configured `[K: V]` table backing type name (defaults to `'Table'`).
	Function of String is tableType(){
		if { configuredTableType != '' } then {
			return configuredTableType;
		}
		return 'Table';
	}

	## Runs registered plugins' enum desugaring hooks on [cls].
	Function of ClassInfo is desugarEnum(ClassInfo is cls, String is backingType){
		local ClassInfo is cur: cls;
		times plugins:length() { (Int is pi)
			cur: plugins:get(index: pi):onDesugarEnum(cls: cur, backingType: backingType);
		}
		return cur;
	}

	## Runs every registered plugin's class-level validation hook on [cls].
	Function is checkClass(ClassInfo is cls, PluginCheckContext is ctx){
		times plugins:length() { (Int is pi)
			plugins:get(index: pi):onCheckClass(cls: cls, ctx: ctx);
		}
	}

	## Runs every registered plugin's instantiation validation hook on [cls].
	Function is checkInstantiate(ClassInfo is cls, String is site, PluginCheckContext is ctx){
		times plugins:length() { (Int is pi)
			plugins:get(index: pi):onCheckInstantiate(cls: cls, site: site, ctx: ctx);
		}
	}
}
