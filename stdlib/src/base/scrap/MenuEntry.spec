#! Package base:scrap
#! Menu entry node for [MenuBar], supporting leaf actions, toggle checkboxes, radio items, separators, disabled state, and nested submenus.

Class is MenuEntry{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', KeyMod],
		['base', 'scrap', MenuEntryKind]
	];

	String is label: '';
	MenuEntryKind is kind: MenuEntryKind:ACTION;
	Boolean is checked: false;
	Boolean is enabled: true;
	Boolean is visible: true;
	String is shortcut: '';
	String is iconSvg: '';
	Array of MenuEntry is children: Array();
	Function is onSelect: local Function(){};

	## Returns `true` when has children.
	Function of Boolean is hasChildren(){
		return children:length() > 0;
	}

	## Returns the uppercase key token from [shortcut] (e.g. `'Z'` from `'Ctrl+Z'`).
	Function of String is shortcutKey(){
		if { shortcut == '' } then { return ''; }
		local Array of String is parts: shortcut:split(delimiter: '+');
		if { parts:length() == 0 } then { return ''; }
		return parts:get(index: parts:length() - 1):toUpper();
	}

	## Returns the modifier prefix from [shortcut] (e.g. `'Ctrl'` from `'Ctrl+Z'`).
	Function of String is shortcutModLabel(){
		if { shortcut == '' } then { return ''; }
		local Array of String is parts: shortcut:split(delimiter: '+');
		if { parts:length() <= 1 } then { return ''; }
		local Array of String is outParts: Array();
		local Int is i: 0;
		while { i < parts:length() - 1 } {
			outParts:add(item: parts:get(index: i));
			i: i + 1;
		}
		return outParts:join(separator: '+');
	}

	## Index of the shortcut key character in [label] (case-insensitive), or `-1` if not present.
	Function of Int is shortcutKeyMatchIndex(){
		local String is k: shortcutKey();
		if { k:length() != 1 || label == '' } then { return -1; }
		return label:indexOf(search: k, default: -1, caseSensitive: false);
	}

	## Badge text shown at the right end of the menu item: `Ctrl` when key is underlined in [label], or `Ctrl+Z` otherwise.
	Function of String is shortcutBadgeText(){
		if { shortcut == '' } then { return ''; }
		local Int is matchIdx: shortcutKeyMatchIndex();
		if { matchIdx >= 0 } then {
			local String is mods: shortcutModLabel();
			if { mods != '' } then { return mods; }
		}
		return shortcut;
	}

	## Returns `true` when key press ([key], [mods]) matches this entry's [shortcut].
	Function of Boolean is matchesShortcut(Int is key, Int is mods){
		if { shortcut == '' || !enabled || kind == MenuEntryKind:SEPARATOR } then { return false; }
		local Array of String is parts: shortcut:split(delimiter: '+');
		if { parts:length() == 0 } then { return false; }
		local Boolean is needCtrl: false;
		local Boolean is needAlt: false;
		local Boolean is needShift: false;
		local Boolean is needMeta: false;
		local Int is i: 0;
		while { i < parts:length() - 1 } {
			local String is tok: parts:get(index: i):toUpper();
			if { tok == 'CTRL' || tok == 'CONTROL' } then { needCtrl: true; }
			if { tok == 'ALT' || tok == 'OPTION' } then { needAlt: true; }
			if { tok == 'SHIFT' } then { needShift: true; }
			if { tok == 'META' || tok == 'CMD' || tok == 'SUPER' } then { needMeta: true; }
			i: i + 1;
		}
		if { KeyMod:hasCtrl(mods: mods) != needCtrl } then { return false; }
		if { KeyMod:hasAlt(mods: mods) != needAlt } then { return false; }
		if { KeyMod:hasShift(mods: mods) != needShift } then { return false; }
		if { KeyMod:hasSuper(mods: mods) != needMeta } then { return false; }
		local String is k: parts:get(index: parts:length() - 1):toUpper();
		if { k:length() != 1 } then { return false; }
		local Int is targetUpper: k:charCodeAt(index: 0, default: -1);
		if { targetUpper < 0 } then { return false; }
		local Int is targetLower: if({ targetUpper >= 65 && targetUpper <= 90 }, { targetUpper + 32 }, { targetUpper });
		return key == targetUpper || key == targetLower;
	}
}
