#! Package specifide:util
#! Concise factory helpers for `specifide` [MenuBar] entries.

## Static factory helpers for building `specifide` menus.
Class is IdeMenus{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'scrap', [MenuEntry, MenuEntryKind]]
	];

	## Returns a placeholder [MenuEntry] for class field initialization.
	held Function of MenuEntry is emptyItem(){
		return MenuEntry(label: '');
	}

	## Builds a clickable [MenuEntry].
	held Function of MenuEntry is action(
		String is label,
		String is shortcut: '',
		Boolean is enabled: true,
		Function() is onSelect: local Function(){}
	){
		return MenuEntry(label: label, shortcut: shortcut, enabled: enabled, onSelect: onSelect);
	}

	## Builds a checkable toggle [MenuEntry].
	held Function of MenuEntry is toggle(
		String is label,
		Boolean is checked: false,
		String is shortcut: '',
		Function() is onSelect: local Function(){}
	){
		return MenuEntry(label: label, kind: MenuEntryKind:TOGGLE, checked: checked, shortcut: shortcut, onSelect: onSelect);
	}

	## Builds a separator [MenuEntry].
	held Function of MenuEntry is separator(){
		return MenuEntry(kind: MenuEntryKind:SEPARATOR);
	}
}
