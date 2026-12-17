#! Package specwidgets:util
#! Maps pure [WidgetMenuItem] descriptors to [MenuEntry] and opens [MenuContext] at the view boundary.

## View-boundary adapter converting [WidgetMenuItem] trees into [MenuEntry] trees.
Class is WidgetMenuUtil{
	replace [String] is namespace: ['specwidgets', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', [MenuContext, MenuEntry, MenuEntryKind]],
		['specwidgets', 'model', [WidgetMenuItem, WidgetMenuItemKind]]
	];

	## Converts an array of [WidgetMenuItem] descriptors into [MenuEntry] instances.
	held Function of Array of MenuEntry is toMenuEntries(Array of WidgetMenuItem is items){
		local Array of MenuEntry is out: Array();
		local Int is i: 0;
		while { i < items:length() } {
			out:add(item: WidgetMenuUtil:toMenuEntry(item: items:get(index: i)));
			i: i + 1;
		}
		return out;
	}

	## Converts a single [WidgetMenuItem] and its submenu children into a [MenuEntry].
	held Function of MenuEntry is toMenuEntry(WidgetMenuItem is item){
		if { item:kind == WidgetMenuItemKind:SEPARATOR } then {
			return MenuEntry(kind: MenuEntryKind:SEPARATOR);
		}
		return MenuEntry(
			label: item:label,
			shortcut: item:shortcut,
			enabled: item:enabled,
			onSelect: item:onSelect,
			children: WidgetMenuUtil:toMenuEntries(items: item:children)
		);
	}

	## Opens the shared [MenuContext] at ([x], [y]) when [items] is non-empty.
	held Function is openContextMenu(Int is x, Int is y, Array of WidgetMenuItem is items){
		if { items:length() == 0 } then { return; }
		MenuContext:openShared(x: x, y: y, items: WidgetMenuUtil:toMenuEntries(items: items));
	}
}
