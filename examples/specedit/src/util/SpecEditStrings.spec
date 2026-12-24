#! Package specedit:util
#! Centralized UI strings, menu IDs/labels, theme/dialog constants, and title formatters for SpecEdit.

Class is SpecEditStrings{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specedit', 'util', SettingsCategory]
	];

	held String is APP_NAME: 'SpecEdit';
	held String is UNTITLED: 'Untitled';
	held String is TITLE_SEP: ' - ';
	held String is DIRTY_SUFFIX: ' *';
	held String is DEFAULT_CURSOR_STATUS: 'Ln 1, Col 1';
	held String is VERSION_TEXT: 'SpecEdit 0.1.0';
	held String is DESCRIPTION_TEXT: 'Resolution-independent text editor built on Suit, Sew, Fabric, and Scrap.';
	held String is ABOUT_TITLE: 'About SpecEdit';
	held String is FILE_DIALOG_TITLE: 'Open File';
	held String is SAVE_DIALOG_TITLE: 'Save File';
	held String is ROUTE_WELCOME: 'Welcome';
	held String is ROUTE_FILES: 'Files';

	held String is MENU_FILE_ID: 'file';
	held String is MENU_FILE_LABEL: 'File';
	held String is ITEM_NEW_ID: 'new';
	held String is ITEM_NEW_LABEL: 'New';
	held String is ITEM_OPEN_ID: 'open';
	held String is ITEM_OPEN_LABEL: 'Open';
	held String is ITEM_SEARCH_FILES_ID: 'search_files';
	held String is ITEM_SEARCH_FILES_LABEL: 'Search in Files...';
	held String is ITEM_SAVE_ID: 'save';
	held String is ITEM_SAVE_LABEL: 'Save';
	held String is ITEM_SAVE_AS_ID: 'save_as';
	held String is ITEM_SAVE_AS_LABEL: 'Save As';
	held String is ITEM_SETTINGS_ID: 'settings';
	held String is ITEM_SETTINGS_LABEL: 'Settings';
	held String is ITEM_QUIT_ID: 'quit';
	held String is ITEM_QUIT_LABEL: 'Quit';

	held String is MENU_EDIT_ID: 'edit';
	held String is MENU_EDIT_LABEL: 'Edit';
	held String is ITEM_UNDO_ID: 'undo';
	held String is ITEM_UNDO_LABEL: 'Undo';
	held String is ITEM_REDO_ID: 'redo';
	held String is ITEM_REDO_LABEL: 'Redo';
	held String is ITEM_UNDO_HISTORY_ID: 'undo_history';
	held String is ITEM_UNDO_HISTORY_LABEL: 'Undo History';
	held String is UNDO_HISTORY_TITLE: 'Undo History';
	held String is UNDO_HISTORY_EMPTY: 'No edits recorded yet.';
	held String is UNDO_HISTORY_INITIAL: 'Original State';
	held String is ITEM_COPY_ID: 'copy';
	held String is ITEM_COPY_LABEL: 'Copy';
	held String is ITEM_CUT_ID: 'cut';
	held String is ITEM_CUT_LABEL: 'Cut';
	held String is ITEM_PASTE_ID: 'paste';
	held String is ITEM_PASTE_LABEL: 'Paste';
	held String is ITEM_SELECT_ALL_ID: 'select_all';
	held String is ITEM_SELECT_ALL_LABEL: 'Select All';
	held String is ITEM_FIND_ID: 'find';
	held String is ITEM_FIND_LABEL: 'Find';
	held String is ITEM_REPLACE_ID: 'replace';
	held String is ITEM_REPLACE_LABEL: 'Replace';

	held String is FIND_PLACEHOLDER: 'Find';
	held String is REPLACE_PLACEHOLDER: 'Replace';
	held String is FIND_NO_RESULTS: 'No results';
	held String is FIND_CASE_LABEL: 'Aa';
	held String is FIND_WORD_LABEL: 'Word';
	held String is FIND_REGEX_LABEL: '.*';
	held String is FIND_PREV_LABEL: 'Prev';
	held String is FIND_NEXT_LABEL: 'Next';
	held String is FIND_CLOSE_LABEL: 'Close';
	held String is REPLACE_ONE_LABEL: 'Replace';
	held String is REPLACE_ALL_LABEL: 'Replace All';
	held String is TOOLTIP_FIND_CASE: 'Match Case';
	held String is TOOLTIP_FIND_WORD: 'Match Whole Word';
	held String is TOOLTIP_FIND_REGEX: 'Use Regular Expression';
	held String is TOOLTIP_FIND_PREV: 'Previous Match (Shift+Enter)';
	held String is TOOLTIP_FIND_NEXT: 'Next Match (Enter)';
	held String is TOOLTIP_FIND_CLOSE: 'Close Find/Replace (Esc)';
	held String is TOOLTIP_TOGGLE_REPLACE: 'Toggle Replace Row';

	held String is FILE_SEARCH_TITLE: 'Search in Files';
	held String is FILE_SEARCH_QUERY_PLACEHOLDER: 'Search across files...';
	held String is FILE_SEARCH_FILTER_PLACEHOLDER: 'Filter (e.g. *.spec)';
	held String is FILE_SEARCH_IN_LABEL: 'In:';
	held String is FILE_SEARCH_BTN_LABEL: 'Search';
	held String is FILE_SEARCH_EMPTY_HINT: 'Enter search text and press Enter.';
	held String is FILE_SEARCH_NO_RESULTS: 'No matches found.';
	held String is FILE_SEARCH_SEARCHING: 'Searching...';
	held String is FILE_SEARCH_COL_LOCATION: 'Location';
	held String is FILE_SEARCH_COL_LINE: 'Line';
	held String is FILE_SEARCH_COL_PREVIEW: 'Preview';

	held String is MENU_VIEW_ID: 'view';
	held String is MENU_VIEW_LABEL: 'View';
	held String is ITEM_WRAP_ID: 'wrap';
	held String is ITEM_WRAP_LABEL: 'Wrap';
	held String is ITEM_LINE_NUMS_ID: 'line_numbers';
	held String is ITEM_LINE_NUMS_LABEL: 'Line Numbers';
	held String is ITEM_MONOSPACE_ID: 'monospace';
	held String is ITEM_MONOSPACE_LABEL: 'Monospace';
	held String is ITEM_FILE_TREE_ID: 'file_tree';
	held String is ITEM_FILE_TREE_LABEL: 'File Tree';

	held String is MENU_HELP_ID: 'help';
	held String is MENU_HELP_LABEL: 'Help';
	held String is ITEM_ABOUT_ID: 'about';
	held String is ITEM_ABOUT_LABEL: 'About';

	held String is ITEM_CLOSE_OTHERS_ID: 'close_others';
	held String is ITEM_CLOSE_OTHERS_LABEL: 'Close Others';
	held String is ITEM_CLOSE_ALL_ID: 'close_all';
	held String is ITEM_CLOSE_ALL_LABEL: 'Close All';

	held String is PIN_LOCATION_DIALOG_TITLE: 'Select Location to Pin';

	held String is SYNTAX_PLAIN_ID: 'plain';
	held String is SYNTAX_PLAIN_LABEL: 'Plain Text';
	held String is SYNTAX_MENU_AUTO_ID: 'syntax_auto';
	held String is SYNTAX_MENU_PLAIN_ID: 'syntax_plain';
	held String is SYNTAX_MENU_PREFIX: 'syntax_';
	held String is SYNTAX_AUTO_PREFIX: 'Auto-Detect (';
	held String is SYNTAX_AUTO_SUFFIX: ')';

	held String is SETTINGS_TITLE: 'Settings';
	held String is SETTINGS_EYEBROW: 'SETTINGS';
	held String is SETTINGS_ROUTE_APPEARANCE: 'appearance';
	held String is SETTINGS_ROUTE_LOCATIONS: 'locations';
	held String is SETTINGS_ROUTE_INTERFACE: 'interface';
	held String is SETTINGS_LABEL_APPEARANCE: 'Appearance';
	held String is SETTINGS_LABEL_LOCATIONS: 'Locations';
	held String is SETTINGS_LABEL_INTERFACE: 'Interface';
	held String is SETTINGS_FOOTER_HINT: 'Changes apply immediately and are saved automatically.';
	held String is SETTINGS_CLOSE_LABEL: 'Close';
	held String is SETTINGS_CLOSE_TOOLTIP: 'Close Settings dialog (Esc)';

	held String is UNIT_PERCENT: '%';
	held String is UNIT_PT_SUFFIX: ' pt';
	held String is BTN_RESET: 'Reset';
	held String is BTN_RESET_ALL: 'Reset All';
	held String is BTN_REMOVE: 'Remove';
	held String is BTN_PIN_CURRENT: 'Pin Current Folder';
	held String is BTN_ADD_LOCATION: 'Add Location...';

	held String is SECTION_THEME_SCALE: 'Theme & Scale';
	held String is SECTION_TYPOGRAPHY: 'Typography';
	held String is SECTION_PINNED_LOCATIONS: 'Pinned Locations';
	held String is SECTION_INTERFACE_DEFAULTS: 'Editor & Workspace Defaults';

	held String is LABEL_COLOR_THEME: 'Color Theme';
	held String is DESC_COLOR_THEME: 'Switch between light and dark palettes';
	held String is LABEL_UI_ZOOM: 'UI Zoom';
	held String is DESC_UI_ZOOM: 'Scale interface controls and spacing';
	held String is LABEL_DOC_FONT_OFFSET: 'Document Font Offset';
	held String is DESC_DOC_FONT_OFFSET: 'Relative to default editor font size';
	held String is TOOLTIP_DOC_FONT_OFFSET: 'Adjust editor font size offset (-6 to +16 pt)';
	held String is TOOLTIP_RESET_DOC_FONT: 'Reset document font offset to 0 pt';
	held String is LABEL_UI_FONT_SIZE: 'Interface Font Size';
	held String is DESC_UI_FONT_SIZE: 'Default theme text size in points';
	held String is TOOLTIP_UI_FONT_SIZE: 'Set base UI font size in points (8 to 20 pt)';
	held String is TOOLTIP_RESET_UI_FONT: 'Reset default theme text size to 10 pt';
	held String is TOOLTIP_RESET_APPEARANCE: 'Restore all appearance settings to defaults';

	held String is TOOLTIP_PIN_CURRENT: 'Pin the currently open folder to quick-access locations';
	held String is TOOLTIP_ADD_LOCATION: 'Browse for a folder to pin';
	held String is HINT_REORDER_PINNED: 'Drag a row by its gripper handle to reorder pinned folders.';

	held String is LABEL_DEFAULT_MONO: 'Default Monospace Font';
	held String is DESC_DEFAULT_MONO: 'Use a fixed-width font for newly opened documents';
	held String is TOOLTIP_DEFAULT_MONO: 'Use monospace font by default for new documents';
	held String is LABEL_DEFAULT_WRAP: 'Default Word Wrap';
	held String is DESC_DEFAULT_WRAP: 'Wrap long lines to fit the editor viewport width';
	held String is TOOLTIP_DEFAULT_WRAP: 'Enable word wrapping by default for new documents';
	held String is LABEL_SHOW_TREE: 'Show File Tree on Startup';
	held String is DESC_SHOW_TREE: 'Open the workspace file tree sidebar when launching';
	held String is TOOLTIP_SHOW_TREE: 'Show the file tree sidebar on startup';

	held String is CONFLICT_BANNER_PREFIX: 'File changed on disk: ';
	held String is CONFLICT_BANNER_SUFFIX: ' (read-only)';
	held String is CONFLICT_BTN_RELOAD: 'Reload From Disk';
	held String is CONFLICT_BTN_OVERWRITE: 'Overwrite Disk';
	held String is CONFLICT_BTN_OPEN_NEW: 'Open As New';
	held String is CONFLICT_RELOAD_TITLE: 'Confirm Reload From Disk';
	held String is CONFLICT_RELOAD_MSG_PREFIX: 'Reload "';
	held String is CONFLICT_RELOAD_MSG_SUFFIX: '" from disk? Unsaved editor changes will be overwritten.';
	held String is CONFLICT_RELOAD_CONFIRM: 'Reload';
	held String is CONFLICT_OVERWRITE_TITLE: 'Confirm Overwrite Disk';
	held String is CONFLICT_OVERWRITE_MSG_PREFIX: 'Overwrite "';
	held String is CONFLICT_OVERWRITE_MSG_SUFFIX: '" on disk? External changes will be overwritten.';
	held String is CONFLICT_OVERWRITE_CONFIRM: 'Overwrite';
	held String is CONFLICT_OPEN_NEW_TITLE: 'Opened in Background Tab';
	held String is CONFLICT_OPEN_NEW_MSG_PREFIX: 'Your changes to "';
	held String is CONFLICT_OPEN_NEW_MSG_SUFFIX: '" were copied to a new background tab, and the file was reloaded from disk.';
	held String is CONFLICT_CANCEL: 'Cancel';
	held String is CONFLICT_OK: 'OK';
	held String is COPY_SUFFIX: ' (Unsaved)';
	held String is UNSAVED_CLOSE_TITLE: 'Unsaved Changes';
	held String is UNSAVED_CLOSE_MSG_PREFIX: 'Close "';
	held String is UNSAVED_CLOSE_MSG_SUFFIX: '" without saving? Your changes will be lost.';
	held String is UNSAVED_CLOSE_MULTI_MSG: 'Close tabs with unsaved changes? Your changes will be lost.';
	held String is UNSAVED_CLOSE_CONFIRM: 'Close Without Saving';
	held String is LABEL_UNDO_LIMIT: 'Undo History Limit';
	held String is DESC_UNDO_LIMIT: 'Maximum number of diff steps kept per document (10 - 1000).';
	held String is TOOLTIP_UNDO_LIMIT: 'Maximum undo steps per document';
	held String is TOOLTIP_RESET_UNDO_LIMIT: 'Reset undo limit to 200';

	held Function of Array of SettingsCategory is settingsCategories(){
		return Array([
			SettingsCategory:APPEARANCE,
			SettingsCategory:LOCATIONS,
			SettingsCategory:INTERFACE
		]);
	}

	held Function of String is settingsCategoryRoute(SettingsCategory is cat){
		return Conditional:match(on: cat, when: [
			SettingsCategory:LOCATIONS: { SpecEditStrings:SETTINGS_ROUTE_LOCATIONS },
			SettingsCategory:INTERFACE: { SpecEditStrings:SETTINGS_ROUTE_INTERFACE },
			else: { SpecEditStrings:SETTINGS_ROUTE_APPEARANCE }
		]);
	}

	held Function of String is settingsCategoryLabel(SettingsCategory is cat){
		return Conditional:match(on: cat, when: [
			SettingsCategory:LOCATIONS: { SpecEditStrings:SETTINGS_LABEL_LOCATIONS },
			SettingsCategory:INTERFACE: { SpecEditStrings:SETTINGS_LABEL_INTERFACE },
			else: { SpecEditStrings:SETTINGS_LABEL_APPEARANCE }
		]);
	}

	held Function of Int is settingsCategoryIndex(String is routeName){
		return Conditional:match(when: [
			{ routeName == SpecEditStrings:SETTINGS_ROUTE_LOCATIONS }: { 1 },
			{ routeName == SpecEditStrings:SETTINGS_ROUTE_INTERFACE }: { 2 },
			else: { 0 }
		]);
	}

	held Function of Boolean is isValidSettingsRoute(String is routeName){
		return routeName == SpecEditStrings:SETTINGS_ROUTE_APPEARANCE ||
			routeName == SpecEditStrings:SETTINGS_ROUTE_LOCATIONS ||
			routeName == SpecEditStrings:SETTINGS_ROUTE_INTERFACE;
	}

	held Function of String is baseTitle(String is documentName){
		SpecEditStrings:APP_NAME . SpecEditStrings:TITLE_SEP . documentName
	}

	held Function of String is dirtyTitle(String is base){
		base . SpecEditStrings:DIRTY_SUFFIX
	}

	held Function of String is baseName(String is path, String is fallback: ''){
		local Int is len: path:length();
		Conditional:if({ len == 0 }, { return fallback; });
		local Int is i: len - 1;
		Loops:while({ i >= 0 }, {
			local Int is b: path:byteAt(index: i);
			Conditional:if({ b == 47 || b == 92 }, {
				local String is tail: path:substring(start: i + 1, end: len);
				return Conditional:if({ tail != '' }, { tail }, { fallback });
			});
			i--;
		});
		return path;
	}
}
