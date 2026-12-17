#! Package specdraw:model
#! Pure CIMV tree-item descriptor for the Layers panel.

## UI-agnostic layer, group, or shape tree node descriptor.
Class is LayerTreeItem{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	String is id: '';
	String is label: '';
	Boolean is expandable: false;
	Boolean is expanded: false;
	Boolean is loaded: true;
	String is iconSvg: '';
	Boolean is hasToggle: false;
	Boolean is toggled: false;
	Boolean is canDropInto: false;
	Array of LayerTreeItem is children: Array();
}
