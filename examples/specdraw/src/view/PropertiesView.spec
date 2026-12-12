#! Package specdraw:view
#! Pure CIMV Properties panel showing Page configuration (size, units, and draggable background color target).

## Declarative Properties panel hoisted onto [IPropertiesCoordinator].
Class is PropertiesView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Column, Node, Padding, Row]],
		['base', 'stitch', [DropTarget, Label, NumberInput, Panel, ScrollView, SelectDropdown]],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'view', ColorSwatchNode],
		['specdraw', 'coordinator', 'interfaces', IPropertiesCoordinator]
	];

	## Builds the Properties panel bound to [coord].
	Function of Node is build(IPropertiesCoordinator is coord){
		return Panel(
			paddingPt: 8.0,
			child: ScrollView(
				compact: true,
				child: Padding(
					all: 4.0,
					child: Column(
						gapPt: 8.0,
						children: Array([
							Label(text: SpecDrawStrings:PANEL_PROPERTIES, bold: true),
							Label(text: SpecDrawStrings:PROP_EMPTY_HINT, wrap: true, muted: true, visible: coord:isEmptyVisible()),
							Column(
								gapPt: 8.0,
								visible: coord:isPageVisible(),
								children: Array([
									Label(text: SpecDrawStrings:PROP_PAGE_HEADER, bold: true),
									Row(
										gapPt: 6.0,
										flexFlags: Array([false, true]),
										children: Array([
											Label(text: SpecDrawStrings:PROP_WIDTH),
											NumberInput(
												value: coord:pageWidth(),
												minVal: 1.0,
												maxVal: 16384.0,
												step: 10.0,
												decimals: 0,
												minWidthPt: 90.0,
												onChange: coord:setPageWidth
											)
										])
									),
									Row(
										gapPt: 6.0,
										flexFlags: Array([false, true]),
										children: Array([
											Label(text: SpecDrawStrings:PROP_HEIGHT),
											NumberInput(
												value: coord:pageHeight(),
												minVal: 1.0,
												maxVal: 16384.0,
												step: 10.0,
												decimals: 0,
												minWidthPt: 90.0,
												onChange: coord:setPageHeight
											)
										])
									),
									Row(
										gapPt: 6.0,
										flexFlags: Array([false, true]),
										children: Array([
											Label(text: SpecDrawStrings:PROP_UNITS),
											SelectDropdown(
												options: Array([SpecDrawStrings:UNIT_PIXELS, SpecDrawStrings:UNIT_POINTS]),
												selectedIndex: coord:pageUnitIndex(),
												compact: true,
												onSelect: coord:setPageUnitIndex
											)
										])
									),
									Row(
										gapPt: 8.0,
										flexFlags: Array([false, true]),
										children: Array([
											Label(text: SpecDrawStrings:PROP_BACKGROUND),
											DropTarget(
												onDrop: coord:dropPageBackgroundColor,
												tooltip: 'Drop a palette swatch to set page background',
												child: Panel(
													paddingPt: 4.0,
													child: Row(
														gapPt: 6.0,
														children: Array([
															ColorSwatchNode(color: coord:pageBackgroundColor(), widthPx: 28, heightPx: 18),
															Label(text: 'Drop swatch', muted: true)
														])
													)
												)
											)
										])
									)
								])
							)
						])
					)
				)
			)
		);
	}
}
