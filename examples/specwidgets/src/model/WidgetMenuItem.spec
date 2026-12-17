#! Package specwidgets:model
#! Pure CIMV menu item descriptor for SpecWidgets menus and context menus.

## UI-agnostic menu entry descriptor mapped to [MenuEntry] at the view boundary.
Class is WidgetMenuItem{
	replace [String] is namespace: ['specwidgets', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specwidgets', 'model', WidgetMenuItemKind]
	];

	String is label: '';
	String is shortcut: '';
	WidgetMenuItemKind is kind: WidgetMenuItemKind:ACTION;
	Boolean is enabled: true;
	Function() is onSelect: local Function(){};
	Array of WidgetMenuItem is children: Array();
}
