#! Package specdraw:view
#! Pure CIMV Palette panel with palette dropdown, Edit popover, and draggable color swatches.

## Declarative Palette panel hoisted onto [IPaletteCoordinator].
Class is PaletteView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Column, FlowH, Node, Padding, Row]],
		['base', 'stitch', [Button, ScrollView, SelectDropdown]],
		['specdraw', 'util', [PaletteSwatchBuilder, SpecDrawStrings]],
		['specdraw', 'view', PaletteEditorPopover],
		['specdraw', 'coordinator', 'interfaces', IPaletteCoordinator]
	];

	## Builds the Palette panel bound to [coord] and tracked by [bag].
	Function of Node is build(IPaletteCoordinator is coord, SignalBag is bag){
		local FlowH is swatchFlow: (mainGapPt: 3.0, crossGapPt: 3.0);
		local Function() is syncSwatches: local Function(){
			swatchFlow:setChildren(children: PaletteSwatchBuilder:buildSwatches(
				colors: coord:activeColors(),
				payloads: coord:activeSwatchPayloads(),
				tooltips: coord:activeSwatchTooltips(),
				onDragStart: coord:beginSwatchDrag,
				onDragEnd: coord:endSwatchDrag,
				onClick: coord:pickPaletteColor
			));
			swatchFlow:markLayoutDirty();
		};
		syncSwatches();
		bag:track(slot: 'paletteRev', emitter: coord:paletteRevision(), collector: coord:paletteRevision():collect(
			onEmit: local Function(Int is _rev){ syncSwatches(); }
		));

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
		return PaletteEditorPopover(coord: coord, anchor: panelNode);
	}
}
