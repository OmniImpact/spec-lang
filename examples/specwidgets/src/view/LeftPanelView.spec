#! Package specwidgets:view
#! Pure CIMV left-hand item list panel with Add Surface, Add Line, and Add Text buttons.

## Declarative left panel bound to [IItemListCoordinator].
Class is LeftPanelView{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Column, Node, Padding]],
		['base', 'stitch', [Button, Panel]],
		['base', 'wardrobe', ListView],
		['specwidgets', 'util', [SpecWidgetsConsts, SpecWidgetsStrings, WidgetMenuUtil]],
		['specwidgets', 'coordinator', 'interfaces', IItemListCoordinator]
	];

	## Builds the left item list and Add buttons bound to [coord].
	held Function of Node is build(IItemListCoordinator is coord){
		Panel(
			child: Padding(
				all: SpecWidgetsConsts:PANEL_PAD_PT,
				child: Column(
					gapPt: SpecWidgetsConsts:ROW_GAP_PT,
					flexFlags: Array([true, false, false, false]),
					children: Array([
						ListView(
							itemsEmitter: coord:itemLabels(),
							reorderable: true,
							minWidthPt: 180.0,
							heightPt: 360.0,
							onSelect: coord:selectRow,
							onReorder: coord:reorderRow,
							onRightClick: local Function(Int is idx, Int is x, Int is y){
								WidgetMenuUtil:openContextMenu(x: x, y: y, items: coord:itemContextMenuItems(idx: idx));
							}
						),
						Button(label: SpecWidgetsStrings:BTN_ADD_SURFACE, expand: true, onClick: coord:addSurface),
						Button(label: SpecWidgetsStrings:BTN_ADD_LINE, expand: true, onClick: coord:addLine),
						Button(label: SpecWidgetsStrings:BTN_ADD_TEXT, expand: true, onClick: coord:addText)
					])
				)
			)
		)
	}
}
