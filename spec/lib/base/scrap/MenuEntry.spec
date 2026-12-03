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
	Array of MenuEntry is children: Array();
	Function is onSelect: local Function(){};

	## Initializes a new [MenuEntry] instance with [label], [kind], [checked], [enabled], ....
	replace Function is init(
		String is label: '',
		MenuEntryKind is kind: MenuEntryKind:ACTION,
		Boolean is checked: false,
		Boolean is enabled: true,
		Boolean is visible: true,
		String is shortcut: '',
		Array of MenuEntry is children: Array(),
		Function is onSelect: local Function(){}
	){
		:label: label;
		:kind: kind;
		:checked: checked;
		:enabled: enabled;
		:visible: visible;
		:shortcut: shortcut;
		:children: children;
		:onSelect: onSelect;
	}

	## Returns `true` when has children.
	Function of Boolean is hasChildren(){
		return :children:length() > 0;
	}

	## Returns the uppercase key token from [shortcut] (e.g. `'Z'` from `'Ctrl+Z'`).
	Function of String is shortcutKey(){
		if({ :shortcut == '' }, { return ''; });
		local Array of String is parts: :shortcut:split(delimiter: '+');
		if({ parts:length() == 0 }, { return ''; });
		return parts:get(index: parts:length() - 1):toUpper();
	}

	## Returns the modifier prefix from [shortcut] (e.g. `'Ctrl'` from `'Ctrl+Z'`).
	Function of String is shortcutModLabel(){
		if({ :shortcut == '' }, { return ''; });
		local Array of String is parts: :shortcut:split(delimiter: '+');
		if({ parts:length() <= 1 }, { return ''; });
		local String is out: '';
		local Int is i: 0;
		while({ i < parts:length() - 1 }, {
			if({ i > 0 }, { out: out . '+'; });
			out: out . parts:get(index: i);
			i: i + 1;
		});
		return out;
	}

	## Index of the shortcut key character in [label] (case-insensitive), or `-1` if not present.
	Function of Int is shortcutKeyMatchIndex(){
		local String is k: :shortcutKey();
		if({ k:length() != 1 || :label == '' }, { return -1; });
		return :label:indexOf(search: k, default: -1, caseSensitive: false);
	}

	## Badge text shown at the right end of the menu item: `Ctrl` when key is underlined in [label], or `Ctrl+Z` otherwise.
	Function of String is shortcutBadgeText(){
		if({ :shortcut == '' }, { return ''; });
		local Int is matchIdx: :shortcutKeyMatchIndex();
		if({ matchIdx >= 0 }, {
			local String is mods: :shortcutModLabel();
			if({ mods != '' }, { return mods; });
		});
		return :shortcut;
	}

	## Returns `true` when key press ([key], [mods]) matches this entry's [shortcut].
	Function of Boolean is matchesShortcut(Int is key, Int is mods){
		if({ :shortcut == '' || !:enabled || :kind == MenuEntryKind:SEPARATOR }, { return false; });
		local Array of String is parts: :shortcut:split(delimiter: '+');
		if({ parts:length() == 0 }, { return false; });
		local Boolean is needCtrl: false;
		local Boolean is needAlt: false;
		local Boolean is needShift: false;
		local Boolean is needMeta: false;
		local Int is i: 0;
		while({ i < parts:length() - 1 }, {
			local String is tok: parts:get(index: i):toUpper();
			if({ tok == 'CTRL' || tok == 'CONTROL' }, { needCtrl: true; });
			if({ tok == 'ALT' || tok == 'OPTION' }, { needAlt: true; });
			if({ tok == 'SHIFT' }, { needShift: true; });
			if({ tok == 'META' || tok == 'CMD' || tok == 'SUPER' }, { needMeta: true; });
			i: i + 1;
		});
		if({ KeyMod:hasCtrl(mods: mods) != needCtrl }, { return false; });
		if({ KeyMod:hasAlt(mods: mods) != needAlt }, { return false; });
		if({ KeyMod:hasShift(mods: mods) != needShift }, { return false; });
		if({ KeyMod:hasSuper(mods: mods) != needMeta }, { return false; });
		local String is k: parts:get(index: parts:length() - 1):toUpper();
		if({ k:length() != 1 }, { return false; });
		local Int is targetUpper: k:charCodeAt(index: 0, default: -1);
		if({ targetUpper < 0 }, { return false; });
		local Int is targetLower: if({ targetUpper >= 65 && targetUpper <= 90 }, { targetUpper + 32 }, { targetUpper });
		return key == targetUpper || key == targetLower;
	}
}
