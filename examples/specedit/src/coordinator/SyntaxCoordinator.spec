#! Package specedit:coordinator
#! Coordinator owning syntax-language detection, option lists, and reactive status-bar dropdown emitters.

Class of BaseCoordinator, ISyntaxCoordinator is SyntaxCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'wardrobe', CodeEditorView],
		['base', 'wardrobe', 'highlighter', Highlighter],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', ISyntaxCoordinator]
	];

	StringListEmitter is options: (initial: []);
	IntEmitter is selectedIndex: (initial: 0);
	BoolEmitter is visible: (initial: false);
	TextEmitter is statusLabel: (initial: '');

	Array of String is currentIds: Array();
	Function is languageSelectedHandler: local Function(String is _langId){};

	replace Function is init(Function is onLanguageSelected: local Function(String is _langId){}){
		languageSelectedHandler: onLanguageSelected;
	}

	replace Function of StringListEmitter is getOptions(){ options }
	replace Function of IntEmitter is getSelectedIndex(){ selectedIndex }
	replace Function of BoolEmitter is getVisible(){ visible }

	## Resolves the display name of the built-in highlighter for [langOverride] or [path].
	Function of String is resolveDisplayName(String is langOverride, String is path){
		local String is lang: langOverride:toLower();
		local String is low: path:toLower();
		local Array of Highlighter is list: CodeEditorView:builtInHighlighters();
		local Int is i: 0;
		while { i < list:length() } {
			local Highlighter is h: list:get(index: i);
			if { lang != '' } then {
				if { h:languageId() == lang } then { return h:displayName(); }
			} else {
				if { h:matchesExtension(lowPath: low) } then { return h:displayName(); }
			}
			i++;
		}
		return Highlighter():displayName();
	}

	## Returns language IDs for all built-in highlighters.
	Function of Array of String is syntaxIds(){
		local Array of String is ids: Array();
		CodeEditorView:builtInHighlighters():each(action: local Function(Highlighter is h){ ids:add(item: h:languageId()); });
		return ids;
	}

	## Returns display names for all built-in highlighters.
	Function of Array of String is syntaxNames(){
		local Array of String is names: Array();
		CodeEditorView:builtInHighlighters():each(action: local Function(Highlighter is h){ names:add(item: h:displayName()); });
		return names;
	}

	## Recomputes dropdown options, selected index, visibility, and status label for the active document.
	Function is sync(Boolean is hasOpenDoc, String is filePath, String is langOverride){
		if { !hasOpenDoc } then {
			currentIds: Array();
			options:emit(value: []);
			selectedIndex:emit(value: 0);
			visible:emit(value: false);
			statusLabel:emit(value: '');
			return;
		}
		local String is detected: resolveDisplayName(langOverride: '', path: filePath);
		local [String] is labels: [];
		labels:push(item: SpecEditStrings:SYNTAX_AUTO_PREFIX . detected . SpecEditStrings:SYNTAX_AUTO_SUFFIX);
		labels:push(item: SpecEditStrings:SYNTAX_PLAIN_LABEL);
		syntaxNames():each(action: local Function(String is nm){ labels:push(item: nm); });

		local Array of String is ids: Array();
		ids:add(item: '');
		ids:add(item: SpecEditStrings:SYNTAX_PLAIN_ID);
		syntaxIds():each(action: local Function(String is lid){ ids:add(item: lid); });
		currentIds: ids;

		local Int is sel: 0;
		local Int is i: 0;
		while { i < ids:length() } {
			if { ids:get(index: i) == langOverride } then {
				sel: i;
				i: ids:length();
			} else {
				i++;
			}
		}

		options:emit(value: labels);
		selectedIndex:emit(value: sel);
		visible:emit(value: true);
		statusLabel:emit(value: resolveDisplayName(langOverride: langOverride, path: filePath));
	}

	replace Function is selectByIndex(Int is idx){
		if { idx >= 0 && idx < currentIds:length() } then {
			languageSelectedHandler(currentIds:get(index: idx));
		}
	}
}
