#! Package specwidgets:coordinator
#! In-process coordinator for the Run-mode controllable text input window.

## Manages controllable text keys/values and forwards live updates to [IRunnerHost] / [WidgetRunnerCoordinator].
Class of IRunnerControllerCoordinator is RunnerControllerCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', [Array, List, Map]],
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['specwidgets', 'model', [WidgetDoc, WidgetItem]],
		['specwidgets', 'coordinator', 'interfaces', IRunnerControllerCoordinator]
	];

	local IntEmitter is revEm: (initial: 1);
	local ListEmitter of Array of String is controlRowsEm: ();
	local BoolEmitter is hasKeysEm: (initial: false);
	local BoolEmitter is noKeysEm: (initial: true);
	local TextEmitter is selectedKeyEm: (initial: '');
	local TextEmitter is selectedValEm: (initial: '');
	local Int is selectedKeyIdx: 0;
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
	replace Function of ListEmitter of Array of String is controlRows(){ return controlRowsEm; }
	replace Function of BoolEmitter is hasControlKeys(){ return hasKeysEm; }
	replace Function of BoolEmitter is hasNoControlKeys(){ return noKeysEm; }
	replace Function of TextEmitter is selectedKeyLabel(){ return selectedKeyEm; }
	replace Function of TextEmitter is selectedValue(){ return selectedValEm; }
	replace Function of Array of String is controlKeys(){ return keys; }

	replace Function is selectKeyIndex(Int is index){
		if { index < 0 || index >= keys:length() } then { return; }
		selectedKeyIdx: index;
		syncKeyEmitters();
	}

	replace Function is setSelectedValue(String is value){
		if { selectedKeyIdx < 0 || selectedKeyIdx >= keys:length() } then { return; }
		local String is k: keys:get(index: selectedKeyIdx);
		setValue(key: k, value: value);
	}

	replace Function of String is valueForKey(String is key){
		return values:get(key: key, default: '');
	}

	replace Function is setValue(String is key, String is value){
		values:set(key: key, value: value);
		local Function(String, String) is cb: onTextChanged;
		cb(key, value);
		syncKeyEmitters();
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
		if { selectedKeyIdx >= keys:length() } then { selectedKeyIdx: 0; }
		syncKeyEmitters();
	}

	local Function is syncKeyEmitters(){
		local Boolean is hasAny: keys:length() > 0;
		hasKeysEm:emit(value: hasAny);
		noKeysEm:emit(value: !hasAny);
		local [Array of String] is rows: [];
		keys:each(action: local Function(String is k){
			rows:push(item: Array([k, values:get(key: k, default: '')]));
		});
		controlRowsEm:emit(value: rows);
		if { hasAny && selectedKeyIdx >= 0 && selectedKeyIdx < keys:length() } then {
			local String is sk: keys:get(index: selectedKeyIdx);
			selectedKeyEm:emit(value: sk);
			selectedValEm:emit(value: values:get(key: sk, default: ''));
		} else {
			selectedKeyEm:emit(value: '');
			selectedValEm:emit(value: '');
		}
	}
}
