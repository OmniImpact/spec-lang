#! Package specwidgets:coordinator
#! In-process coordinator for the Run-mode controllable text input window.

## Manages controllable text keys/values and forwards live updates to [IRunnerHost] / [WidgetRunnerCoordinator].
Class of IRunnerControllerCoordinator is RunnerControllerCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]],
		['specwidgets', 'model', [WidgetDoc, WidgetItem]],
		['specwidgets', 'coordinator', 'interfaces', IRunnerControllerCoordinator]
	];

	local IntEmitter is revEm: (initial: 1);
	local StringListEmitter is keysEm: ();
	local BoolEmitter is hasKeysEm: (initial: false);
	local BoolEmitter is noKeysEm: (initial: true);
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
		rebuildKeys(forceEmit: true);
	}

	## Updates the live [WidgetDoc] when edited in the main designer while running.
	Function is syncDoc(WidgetDoc is nextDoc){
		doc: nextDoc;
		rebuildKeys(forceEmit: false);
		revEm:emit(value: revEm:current() + 1);
	}

	replace Function of IntEmitter is revision(){ return revEm; }
	replace Function of StringListEmitter is keysEmitter(){ return keysEm; }
	replace Function of BoolEmitter is hasControlKeys(){ return hasKeysEm; }
	replace Function of BoolEmitter is hasNoControlKeys(){ return noKeysEm; }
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

	local Function of Boolean is sameKeyList(Array of String is a, Array of String is b){
		if { a:length() != b:length() } then { return false; }
		local Int is i: 0;
		while { i < a:length() } {
			if { a:get(index: i) != b:get(index: i) } then { return false; }
			i: i + 1;
		}
		return true;
	}

	local Function is rebuildKeys(Boolean is forceEmit){
		local Array of String is nextKeys: Array();
		doc:controllableTextItems():each(action: local Function(WidgetItem is item){
			if { !nextKeys:contains(search: item:controlKey) } then {
				nextKeys:add(item: item:controlKey);
				if { !values:has(key: item:controlKey) } then {
					values:set(key: item:controlKey, value: item:text);
				}
			}
		});
		doc:variables:each(action: local Function(String is vk){
			if { !nextKeys:contains(search: vk) } then {
				nextKeys:add(item: vk);
				if { !values:has(key: vk) } then {
					values:set(key: vk, value: '');
				}
			}
		});
		local Boolean is changed: forceEmit || !sameKeyList(a: keys, b: nextKeys);
		keys: nextKeys;
		local Boolean is hasAny: keys:length() > 0;
		hasKeysEm:emit(value: hasAny);
		noKeysEm:emit(value: !hasAny);
		if { changed } then {
			local [String] is keyList: [];
			keys:each(action: local Function(String is k){
				keyList:push(item: k);
			});
			keysEm:emit(value: keyList);
		}
	}
}
