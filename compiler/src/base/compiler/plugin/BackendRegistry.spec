#! Package base:compiler:plugin
#! Registry of pluggable code-generation backends ([IBackendPlugin]).

Class is BackendRegistry{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'plugin', IBackendPlugin],
		['base', 'struct', [Array, Map]]
	];

	[IBackendPlugin] is backends: [];
	Map of Int is byName: Map();

	## Returns an empty [BackendRegistry] with no backends registered.
	held Function of BackendRegistry is empty(){
		return BackendRegistry();
	}

	## Registers [plugin] under its `name()`, replacing any existing registration of the same name.
	Function is register(IBackendPlugin is plugin){
		local String is nm: plugin:name();
		if { nm == '' } then { return; }
		if { byName:has(key: nm) } then {
			local Int is idx: byName:get(key: nm, default: -1);
			if { idx >= 0 && idx < backends:length() } then {
				backends:set(index: idx, item: plugin);
				return;
			}
		}
		byName:set(key: nm, value: backends:length());
		backends:push(item: plugin);
	}

	## True when a backend named [name] is registered.
	Function of Boolean is has(String is name){
		return byName:has(key: name);
	}

	## Returns the registered [IBackendPlugin] for [name] (call `has(name:)` first).
	Function of IBackendPlugin is get(String is name){
		if { !byName:has(key: name) } then {
			return backends:get(index: 0);
		}
		local Int is idx: byName:get(key: name, default: 0);
		return backends:get(index: idx);
	}

	## Returns the index of the first backend name in [order] that is registered
	## and reports `supports(targetOs:, buildMode:) == true`, or -1 if none match.
	Function of Int is findFirstSupportedIndex(
		Array of String is order,
		String is targetOs,
		String is buildMode
	){
		times order:length() { (Int is i)
			local String is nm: order:get(index: i, default: ''):trim();
			if { nm != '' && has(name: nm) } then {
				local IBackendPlugin is b: get(name: nm);
				if { b:supports(targetOs: targetOs, buildMode: buildMode) } then {
					return i;
				}
			}
		}
		return -1;
	}

	## Returns all registered backend names in registration order.
	Function of Array of String is names(){
		local Array of String is out: Array();
		times backends:length() { (Int is i)
			out:add(item: backends:get(index: i):name());
		}
		return out;
	}

	## True when no backends are registered.
	Function of Boolean is isEmpty(){
		return backends:length() == 0;
	}
}
