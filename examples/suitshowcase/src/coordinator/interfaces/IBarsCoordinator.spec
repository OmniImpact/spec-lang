#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [BarsView].

Interface is IBarsCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter]
	];

	## Returns the reactive bars/menus status text emitter.
	Function of TextEmitter is statusText();

	## Handles embedded Run button click.
	Function is onRunClick();

	## Handles embedded Switch toggle.
	Function is onEmbeddedSwitch(Boolean is next);

	## Handles File -> New menu item.
	Function is onFileNew();

	## Handles File -> Undo menu item.
	Function is onUndo();

	## Handles File -> Export -> PNG menu item.
	Function is onExportPng();

	## Handles File -> Export -> SVG menu item.
	Function is onExportSvg();

	## Handles View -> Show Grid toggle.
	Function is onToggleGrid();

	## Handles View -> Snap to Guides toggle.
	Function is onToggleSnap();

	## Handles View -> 100% Zoom radio selection.
	Function is onZoom100();

	## Handles View -> 150% Zoom radio selection.
	Function is onZoom150();

	## Handles standalone TabBar selection.
	Function is onTabSelect(Int is idx);

	## Handles overflow TabBar selection.
	Function is onOverflowTabSelect(Int is idx);

	## Handles File MenuDropdown selection.
	Function is onFileMenuSelect(Int is idx);

	## Handles Density SelectDropdown selection.
	Function is onDensitySelect(Int is idx);
}
