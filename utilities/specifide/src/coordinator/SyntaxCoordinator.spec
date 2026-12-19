#! Package specifide:coordinator
#! Coordinator owning syntax-language detection, option lists, and reactive status-bar dropdown emitters.

## Implements [ISyntaxCoordinator] using the injected [IEditorHost] highlighter registry.
Class of ISyntaxCoordinator is SyntaxCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', [IEditorHost, ISyntaxCoordinator, NoOpEditorHost]]
	];

	local StringListEmitter is options: (initial: []);
	local IntEmitter is selectedIndex: (initial: 0);
	local BoolEmitter is visible: (initial: false);
	local Array of String is currentIds: Array();
	local IEditorHost is host: NoOpEditorHost();
	local Function(String) is onLangSelected: local Function(String is _langId){};

	## Initializes [SyntaxCoordinator] with [onLanguageSelected].
	replace Function is init(Function(String) is onLanguageSelected: local Function(String is _langId){}){
		onLangSelected: onLanguageSelected;
	}

	## Binds the [IEditorHost] port for querying built-in syntax highlighters.
	Function is bindHost(IEditorHost is host){
		:host: host;
	}

	## Detaches the bound [IEditorHost] port.
	Function is unbindHost(){
		host: NoOpEditorHost();
	}

	## Clears callback references during teardown.
	Function is destroy(){
		onLangSelected: local Function(String is _langId){};
		host: NoOpEditorHost();
	}

	replace Function of StringListEmitter is getOptions(){ return options; }
	replace Function of IntEmitter is getSelectedIndex(){ return selectedIndex; }
	replace Function of BoolEmitter is getVisible(){ return visible; }

	## Recomputes dropdown options, selected index, and visibility for the active document.
	Function is sync(Boolean is hasOpenDoc, String is filePath, String is langOverride){
		if { !hasOpenDoc } then {
			currentIds: Array();
			options:emit(value: []);
			selectedIndex:emit(value: 0);
			visible:emit(value: false);
			return;
		}
		local String is detected: host:resolveSyntaxDisplayName(langOverride: '', path: filePath);
		local [String] is labels: [];
		labels:push(item: "Auto ({{detected}})");
		labels:push(item: 'Plain Text');
		local Array of String is names: host:syntaxNames();
		times names:length() { (Int is i)
			labels:push(item: names:get(index: i));
		}

		local Array of String is ids: Array();
		ids:add(item: '');
		ids:add(item: 'plain');
		local Array of String is regIds: host:syntaxIds();
		times regIds:length() { (Int is i)
			ids:add(item: regIds:get(index: i));
		}
		currentIds: ids;

		local Int is sel: 0;
		times ids:length() { (Int is i)
			if { ids:get(index: i) == langOverride } then {
				sel: i;
			}
		}

		options:emit(value: labels);
		selectedIndex:emit(value: sel);
		visible:emit(value: true);
	}

	replace Function is selectByIndex(Int is idx){
		if { idx >= 0 && idx < currentIds:length() } then {
			local Function is cb: onLangSelected;
			cb(currentIds:get(index: idx));
		}
	}
}
