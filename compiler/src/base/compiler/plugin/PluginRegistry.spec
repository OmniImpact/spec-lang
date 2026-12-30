#! Package base:compiler:plugin
#! Registry of statically linked compiler plugins consulted by Parser, Loader, and TypeChecker.

Class is PluginRegistry{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'plugin', [ICompilerPlugin, PluginCheckContext]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()]
	];

	local [ICompilerPlugin] is plugins: [];
	local [String] is pluginNames: [];
	local Map of Boolean is declHeaderMap: Map();
	local Map of Boolean is enumHeaderMap: Map();
	local Map of Boolean is valueTypeHeaderMap: Map();
	local Map of Boolean is implicitRootMap: Map();
	local String is configuredListType: '';
	local String is configuredTableType: '';
	Boolean is explicitEmpty: false;

	## Creates an explicitly empty core-only [PluginRegistry] (no fallback headers or shorthand).
	held Function of PluginRegistry is coreOnly(){
		local PluginRegistry is r: ();
		r:explicitEmpty: true;
		return r;
	}

	## Registers [plugin] and indexes its declaration, enum, value-type, and collection shorthand hooks.
	Function is register(ICompilerPlugin is plugin){
		explicitEmpty: false;
		plugins:push(item: plugin);
		local String is pn: plugin:pluginName();
		if { pn != '' } then {
			pluginNames:push(item: pn);
		}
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
		local [String] is irs: plugin:implicitRootClasses();
		times irs:length() { (Int is ii)
			implicitRootMap:set(key: irs:get(index: ii), value: true);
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

	## Freezes internal lookup maps for safe concurrent reads across worker threads.
	Function is freeze(){
		Process:mapFreeze(m: declHeaderMap);
		Process:mapFreeze(m: enumHeaderMap);
		Process:mapFreeze(m: valueTypeHeaderMap);
		Process:mapFreeze(m: implicitRootMap);
	}

	## True when no plugins have been registered yet.
	Function of Boolean is isEmpty(){
		return plugins:length() == 0;
	}

	## Returns the number of registered plugins.
	Function of Int is count(){
		return plugins:length();
	}

	## Returns a canonical comma-separated plugin signature for cache keys.
	Function of String is pluginSignature(){
		if { pluginNames:length() == 0 } then {
			if { explicitEmpty } then { return 'core'; }
			return '';
		}
		local [String] is sorted: [];
		times pluginNames:length() { (Int is i)
			sorted:push(item: pluginNames:get(index: i));
		}
		local Int is i: 1;
		while { i < sorted:length() } {
			local String is key: sorted:get(index: i);
			local Int is j: i - 1;
			while { j >= 0 && sorted:get(index: j) > key } {
				sorted:set(index: j + 1, item: sorted:get(index: j));
				j--;
			}
			sorted:set(index: j + 1, item: key);
			i++;
		}
		local Array of String is parts: Array();
		times sorted:length() { (Int is si)
			parts:add(item: sorted:get(index: si));
		}
		return parts:join(separator: ',');
	}

	## True when [tok] is a registered class-form declaration header.
	## Always allows core `'Any'`; in explicitly empty core-only mode no other headers match.
	Function of Boolean is isDeclHeader(String is tok){
		if { tok == 'Any' } then { return true; }
		if { plugins:length() == 0 } then {
			if { explicitEmpty } then { return false; }
			return tok == 'Class';
		}
		return declHeaderMap:has(key: tok);
	}

	## True when [tok] is a registered enum-form declaration header.
	Function of Boolean is isEnumHeader(String is tok){
		if { plugins:length() == 0 } then {
			if { explicitEmpty } then { return false; }
			return tok == 'Enum';
		}
		return enumHeaderMap:has(key: tok);
	}

	## True when [tok] is a registered value-type declaration header.
	Function of Boolean is isValueTypeHeader(String is tok){
		return valueTypeHeaderMap:has(key: tok);
	}

	## True when [name] is an implicit root class contributed by a registered plugin.
	Function of Boolean is isPluginImplicitRoot(String is name){
		return implicitRootMap:has(key: name);
	}

	## Returns the configured `[T]` list backing type name, or `''` when disabled.
	Function of String is listType(){
		if { configuredListType != '' } then {
			return configuredListType;
		}
		if { plugins:length() == 0 && !explicitEmpty } then {
			return 'List';
		}
		return '';
	}

	## Returns the configured `[K: V]` table backing type name, or `''` when disabled.
	Function of String is tableType(){
		if { configuredTableType != '' } then {
			return configuredTableType;
		}
		if { plugins:length() == 0 && !explicitEmpty } then {
			return 'Table';
		}
		return '';
	}

	## Returns the implicit parent class name for [cls] from registered plugins, or `''`.
	Function of String is implicitParentFor(ClassInfo is cls){
		times plugins:length() { (Int is pi)
			local String is p: plugins:get(index: pi):implicitParentFor(cls: cls);
			if { p != '' } then { return p; }
		}
		return '';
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
