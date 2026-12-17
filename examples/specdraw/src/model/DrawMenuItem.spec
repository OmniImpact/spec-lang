#! Package specdraw:model
#! Pure CIMV menu item descriptor for SpecDraw's top menu bar.

## UI-agnostic menu entry descriptor mapped to [MenuEntry] at the view boundary.
Class is DrawMenuItem{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specdraw', 'model', DrawMenuItemKind]
	];

	String is label: '';
	String is shortcut: '';
	String is iconSvg: '';
	DrawMenuItemKind is kind: DrawMenuItemKind:ACTION;
	Boolean is checked: false;
	Boolean is enabled: true;
	Function() is onSelect: local Function(){};
	Array of DrawMenuItem is children: Array();
}
