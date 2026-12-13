#! Package specdraw:view
#! Pure CIMV Palette panel with palette dropdown, Edit popover, and draggable color swatches.

## Declarative Palette panel hoisted onto [IPaletteCoordinator].
Class is PaletteView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Column, FlowH, Node, Padding, Row]],
		['base', 'stitch', [Button, Draggable, ScrollView, SelectDropdown]],
		['specdraw', 'model', ColorPalette],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'view', [ColorSwatchNode, PaletteEditorPopover]],
		['specdraw', 'coordinator', 'interfaces', IPaletteCoordinator]
	];

	## Builds the Palette panel bound to [coord].
	Function of Node is build(
		IPaletteCoordinator is coord,
		Function is onDragStart: local Function(String is _payload){},
		Function is onDragEnd: local Function(String is _payload){}
	){
		local FlowH is swatchFlow: (mainGapPt: 3.0, crossGapPt: 3.0);
		local Function is rebuildSwatches: local Function(){
			swatchFlow:clearChildren();
			local Array of Int is colors: coord:activeColors();
			local Int is i: 0;
			while { i < colors:length() } {
				local Int is col: colors:get(index: i);
				local String is payload: ColorPalette:encodePayload(argb: col);
				local String is tip: if({ col == 0 }, { 'Transparent' }, { 'Color swatch (drag to property)' });
				swatchFlow:addChild(child: Draggable(
					payload: payload,
					dragLabel: tip,
					showGrip: false,
					tooltip: tip,
					onDragStart: onDragStart,
					onDragEnd: onDragEnd,
					onClick: coord:pickPaletteColor,
					child: ColorSwatchNode(color: col, widthPx: 16, heightPx: 16)
				));
				i: i + 1;
			}
			swatchFlow:markLayoutDirty();
		};
		rebuildSwatches();

		local Node is panelNode: Padding(
			all: 8.0,
			child: Column(
				gapPt: 6.0,
				flexFlags: Array([false, true]),
				children: Array([
					Row(
						gapPt: 6.0,
						flexFlags: Array([true, false]),
						children: Array([
							SelectDropdown(
								optionsEmitter: coord:paletteNamesEmitter(),
								selectedIndex: coord:selectedPaletteIndex(),
								compact: true,
								onSelect: coord:selectPalette
							),
							Button(
								label: SpecDrawStrings:BTN_EDIT,
								compact: true,
								onClick: coord:editPalette
							)
						])
					),
					ScrollView(
						compact: true,
						child: swatchFlow
					)
				])
			)
		);
		return PaletteEditorPopover(coord: coord, anchor: panelNode, onRefresh: rebuildSwatches);
	}
}
