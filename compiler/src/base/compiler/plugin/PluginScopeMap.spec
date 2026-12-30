#! Package base:compiler:plugin
#! Maps normalized source root directories to per-package [PluginRegistry] instances
#! so different packages in one compilation can use distinct compiler plugin sets.

Class is PluginScopeMap{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'sys', as Path()]
	];

	PluginRegistry is defaultPlugins: ();
	local [String] is rootPrefixes: [];
	local [PluginRegistry] is rootRegistries: [];

	local Function of String is normalizePath(String is raw){
		if { raw == '' } then { return ''; }
		local String is p: Path:normalize(path: raw):replaceAll(search: '\\', replacement: '/');
		while { p:length() > 1 && p:endsWith(suffix: '/') } {
			p: p:substring(start: 0, end: p:length() - 1);
		}
		return p;
	}

	## Sets the fallback [PluginRegistry] used for files outside any registered root.
	Function is setDefault(PluginRegistry is reg){
		defaultPlugins: reg;
	}

	## Associates all source files under [dir] with [reg].
	## Longer matching directory prefixes take precedence over shorter ones.
	Function is addRoot(String is dir, PluginRegistry is reg){
		local String is norm: normalizePath(raw: dir);
		if { norm == '' } then { return; }
		local String is prefix: if({ norm == '/' }, { '/' }, { norm . '/' });
		times rootPrefixes:length() { (Int is i)
			if { rootPrefixes:get(index: i) == prefix } then {
				rootRegistries:set(index: i, item: reg);
				return;
			}
		}
		rootPrefixes:push(item: prefix);
		rootRegistries:push(item: reg);
	}

	## True when at least one directory-scoped plugin mapping has been registered.
	Function of Boolean is hasScopedRoots(){
		return rootPrefixes:length() > 0;
	}

	## Returns the [PluginRegistry] governing [filePath] (longest matching root, else [defaultPlugins]).
	Function of PluginRegistry is forFile(String is filePath){
		if { filePath == '' || rootPrefixes:length() == 0 } then {
			return defaultPlugins;
		}
		local String is norm: normalizePath(raw: filePath);
		local Int is bestLen: -1;
		local Int is bestIdx: -1;
		times rootPrefixes:length() { (Int is i)
			local String is pfx: rootPrefixes:get(index: i);
			local Boolean is matched: norm:startsWith(prefix: pfx);
			if { !matched && pfx:length() > 1 } then {
				local String is bare: pfx:substring(start: 0, end: pfx:length() - 1);
				matched: norm == bare;
			}
			if { matched && pfx:length() > bestLen } then {
				bestLen: pfx:length();
				bestIdx: i;
			}
		}
		if { bestIdx >= 0 } then {
			return rootRegistries:get(index: bestIdx);
		}
		return defaultPlugins;
	}

	## Returns the [PluginRegistry] governing [cls] via its source file path.
	Function of PluginRegistry is forClass(ClassInfo is cls){
		return forFile(filePath: cls:sourceFile);
	}

	## True when [name] is an implicit root class contributed by any active plugin scope.
	Function of Boolean is isAnyImplicitRoot(String is name){
		if { defaultPlugins:isPluginImplicitRoot(name: name) } then {
			return true;
		}
		if { defaultPlugins:isEmpty() && !defaultPlugins:explicitEmpty } then {
			if { name == 'Object' || name == 'Class' || name == 'Partial' || name == 'Interface' || name == 'Enum' } then {
				return true;
			}
		}
		times rootRegistries:length() { (Int is i)
			if { rootRegistries:get(index: i):isPluginImplicitRoot(name: name) } then {
				return true;
			}
		}
		return false;
	}

	## Freezes all internal registry maps for safe lock-free reads across worker threads.
	Function is freeze(){
		defaultPlugins:freeze();
		times rootRegistries:length() { (Int is i)
			rootRegistries:get(index: i):freeze();
		}
	}
}
