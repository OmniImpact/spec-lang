#! Package specdraw:util
#! Maps pure [DrawMenuItem] descriptors to [MenuEntry] widgets at the view boundary.

## View-boundary adapter converting [DrawMenuItem] trees into [MenuEntry] trees.
Class is DrawMenuUtil{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['specdraw', 'model', [DrawMenuItem, DrawMenuItemKind]]
	];

	## Converts an array of [DrawMenuItem] descriptors into [MenuEntry] instances.
	held Function of Array of MenuEntry is toMenuEntries(Array of DrawMenuItem is items){
		local Array of MenuEntry is out: Array();
		local Int is i: 0;
		while { i < items:length() } {
			out:add(item: DrawMenuUtil:toMenuEntry(item: items:get(index: i)));
			i: i + 1;
		}
		return out;
	}

	## Converts a single [DrawMenuItem] and its submenu children into a [MenuEntry].
	held Function of MenuEntry is toMenuEntry(DrawMenuItem is item){
		if { item:kind == DrawMenuItemKind:SEPARATOR } then {
			return MenuEntry(kind: MenuEntryKind:SEPARATOR);
		}
		local MenuEntryKind is entryKind: if({ item:kind == DrawMenuItemKind:RADIO }, { MenuEntryKind:RADIO }, { MenuEntryKind:ACTION });
		return MenuEntry(
			label: item:label,
			shortcut: item:shortcut,
			iconSvg: item:iconSvg,
			kind: entryKind,
			checked: item:checked,
			enabled: item:enabled,
			onSelect: item:onSelect,
			children: DrawMenuUtil:toMenuEntries(items: item:children)
		);
	}
}
