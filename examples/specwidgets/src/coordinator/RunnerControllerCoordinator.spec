#! Package specwidgets:coordinator
#! In-process coordinator for the Run-mode controllable text input window.

## Manages controllable text keys/values and forwards live updates to [IRunnerHost] / [WidgetRunnerCoordinator].
Class of IRunnerControllerCoordinator is RunnerControllerCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'signal', IntEmitter],
		['specwidgets', 'model', [WidgetDoc, WidgetItem]],
		['specwidgets', 'coordinator', 'interfaces', IRunnerControllerCoordinator]
	];

	local IntEmitter is revEm: (initial: 1);
	local Array of String is keys: Array();
	local Map of String is values: Map();
	local WidgetDoc is doc: ();
	local Function(String, String) is onTextChanged: local Function(String is _k, String is _v){};
	local Function() is onCloseRequested: local Function(){};

	replace Function is init(
		WidgetDoc is doc,
		Function(String, String) is onTextChanged: local Function(String is _k, String is _v){},
		Function() is onCloseRequested: local Function(){}
	){
		:doc: doc;
		:onTextChanged: onTextChanged;
		:onCloseRequested: onCloseRequested;
		rebuildKeys();
	}

	## Updates the live [WidgetDoc] when edited in the main designer while running.
	Function is syncDoc(WidgetDoc is nextDoc){
		doc: nextDoc;
		rebuildKeys();
		revEm:emit(value: revEm:current() + 1);
	}

	replace Function of IntEmitter is revision(){ return revEm; }
	replace Function of Array of String is controlKeys(){ return keys; }

	replace Function of String is valueForKey(String is key){
		return values:get(key: key, default: '');
	}

	replace Function is setValue(String is key, String is value){
		values:set(key: key, value: value);
		local Function(String, String) is cb: onTextChanged;
		cb(key, value);
	}

	replace Function is closeRun(){
		local Function() is cb: onCloseRequested;
		cb();
	}

	replace Function of Boolean is pollActive(){
		return true;
	}

	local Function is rebuildKeys(){
		keys: Array();
		doc:controllableTextItems():each(action: local Function(WidgetItem is item){
			if { !keys:contains(search: item:controlKey) } then {
				keys:add(item: item:controlKey);
				if { !values:has(key: item:controlKey) } then {
					values:set(key: item:controlKey, value: item:text);
				}
			}
		});
		doc:variables:each(action: local Function(String is vk){
			if { !keys:contains(search: vk) } then {
				keys:add(item: vk);
				if { !values:has(key: vk) } then {
					values:set(key: vk, value: '');
				}
			}
		});
	}
}
