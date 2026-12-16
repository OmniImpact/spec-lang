#! Package specdraw:view
#! Pure CIMV Properties panel showing Page configuration (size, units, and draggable background color target).

## Declarative Properties panel hoisted onto [IPropertiesCoordinator].
Class is PropertiesView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter]],
		['base', 'suit', 'layout', [Column, Grid, Node, Padding, Row]],
		['base', 'scrap', ColorSwatch],
		['base', 'stitch', [Button, Checkbox, DropTarget, Label, NumberInput, Panel, ScrollView, SelectDropdown, TextInput]],
		['base', 'wardrobe', [GradientStopBar, GradientStopTable]],
		['specdraw', 'model', SwatchTarget],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'coordinator', 'interfaces', IPropertiesCoordinator]
	];

	## Builds the Properties panel bound to [coord].
	Function of Node is build(IPropertiesCoordinator is coord){
		return Padding(
			all: 8.0,
			child: ScrollView(
				compact: true,
				child: Column(
					gapPt: 8.0,
					children: Array([
						Label(text: SpecDrawStrings:PROP_EMPTY_HINT, wrap: true, muted: true, visible: coord:isEmptyVisible()),
							Column(
								gapPt: 8.0,
								visible: coord:isPageVisible(),
								children: Array([
									Label(text: SpecDrawStrings:PROP_PAGE_HEADER, bold: true),
									Grid(
										columns: 2,
										colGapPt: 8.0,
										rowGapPt: 6.0,
										fitColumns: true,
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
											),
											Label(text: SpecDrawStrings:PROP_HEIGHT),
											NumberInput(
												value: coord:pageHeight(),
												minVal: 1.0,
												maxVal: 16384.0,
												step: 10.0,
												decimals: 0,
												minWidthPt: 90.0,
												onChange: coord:setPageHeight
											),
											Label(text: SpecDrawStrings:PROP_UNITS),
											SelectDropdown(
												options: Array([SpecDrawStrings:UNIT_PIXELS, SpecDrawStrings:UNIT_POINTS]),
												selectedIndex: coord:pageUnitIndex(),
												compact: true,
												onSelect: coord:setPageUnitIndex
											),
											Label(text: SpecDrawStrings:PROP_BACKGROUND),
											buildColorDropTarget(
												color: coord:pageBackgroundColor(),
												onDrop: coord:dropPageBackgroundColor,
												armed: coord:isSwatchTargetArmed(target: SwatchTarget:PAGE_BG),
												onArm: coord:armPageBgTarget,
												tooltip: 'Drop a palette swatch or click then pick a swatch to set page background'
											),
											Label(text: SpecDrawStrings:PROP_GRID_SPACING),
											NumberInput(
												value: coord:pageGridSpacing(),
												minVal: 4.0,
												maxVal: 256.0,
												step: 5.0,
												decimals: 0,
												minWidthPt: 90.0,
												onChange: coord:setPageGridSpacing
											)
										])
									),
									Checkbox(
										label: SpecDrawStrings:PROP_GRID_SHOW,
										checked: coord:pageGridEnabled(),
										onChange: coord:setPageGridEnabled,
										tooltip: 'Show grid on the document canvas'
									),
									Checkbox(
										label: SpecDrawStrings:PROP_GRID_SNAP,
										checked: coord:pageSnapToGrid(),
										onChange: coord:setPageSnapToGrid,
										tooltip: 'Snap drawing, moving, and nodes to the grid'
									)
								])
							),
							Column(
								gapPt: 8.0,
								visible: coord:isShapeVisible(),
								children: Array([
									Label(text: SpecDrawStrings:PROP_SHAPE_HEADER, bold: true),
									Grid(
										columns: 2,
										colGapPt: 8.0,
										rowGapPt: 6.0,
										fitColumns: true,
										children: Array([
											Label(text: SpecDrawStrings:PROP_BORDER_WIDTH),
											NumberInput(
												value: coord:shapeBorderWidth(),
												minVal: 0.0,
												maxVal: 64.0,
												step: 1.0,
												decimals: 0,
												minWidthPt: 90.0,
												onChange: coord:setShapeBorderWidth
											),
											Label(text: SpecDrawStrings:PROP_BORDER_COLOR),
											buildColorDropTarget(
												color: coord:shapeBorderColor(),
												onDrop: coord:dropShapeBorderColor,
												armed: coord:isSwatchTargetArmed(target: SwatchTarget:BORDER),
												onArm: coord:armBorderTarget,
												tooltip: 'Drop a palette swatch or click then pick a swatch to set border color'
											),
											Label(text: SpecDrawStrings:PROP_CORNER_RADIUS, visible: coord:isRectCornerVisible()),
											NumberInput(
												value: coord:shapeCornerRadius(),
												minVal: 0.0,
												maxVal: 512.0,
												step: 2.0,
												decimals: 0,
												minWidthPt: 90.0,
												visible: coord:isRectCornerVisible(),
												onChange: coord:setShapeCornerRadius
											),
											Label(text: SpecDrawStrings:PROP_FILL_MODE),
											SelectDropdown(
												options: Array([
													SpecDrawStrings:FILL_SOLID,
													SpecDrawStrings:FILL_LINEAR,
													SpecDrawStrings:FILL_RADIAL,
													SpecDrawStrings:FILL_CONICAL
												]),
												selectedIndex: coord:shapeFillKindIndex(),
												compact: true,
												onSelect: coord:setShapeFillKindIndex
											),
											Label(text: SpecDrawStrings:PROP_FILL_COLOR, visible: coord:isSolidFillVisible()),
											buildColorDropTarget(
												color: coord:shapeFillColor(),
												onDrop: coord:dropShapeFillColor,
												armed: coord:isSwatchTargetArmed(target: SwatchTarget:FILL1),
												onArm: coord:armFill1Target,
												tooltip: 'Drop a palette swatch or click then pick a swatch to set fill color',
												visible: coord:isSolidFillVisible()
											)
										])
									),
									Column(
										gapPt: 6.0,
										visible: coord:isTextVisible(),
										children: Array([
											Grid(
												columns: 2,
												colGapPt: 8.0,
												rowGapPt: 6.0,
												fitColumns: true,
												children: Array([
													Label(text: SpecDrawStrings:PROP_TEXT_CONTENT),
													TextInput(
														text: coord:shapeTextContent(),
														minWidthPt: 90.0,
														onChange: coord:setShapeTextContent
													),
													Label(text: SpecDrawStrings:PROP_FONT_SIZE),
													NumberInput(
														value: coord:shapeFontSize(),
														minVal: 6.0,
														maxVal: 256.0,
														step: 2.0,
														decimals: 0,
														minWidthPt: 90.0,
														onChange: coord:setShapeFontSize
													),
													Label(text: SpecDrawStrings:PROP_TEXT_ALIGN),
													SelectDropdown(
														options: Array([
															SpecDrawStrings:ALIGN_LEFT,
															SpecDrawStrings:ALIGN_CENTER,
															SpecDrawStrings:ALIGN_RIGHT
														]),
														selectedIndex: coord:shapeTextAlignIndex(),
														compact: true,
														onSelect: coord:setShapeTextAlignIndex
													)
												])
											),
											Row(
												gapPt: 8.0,
												children: Array([
													Checkbox(
														label: SpecDrawStrings:PROP_TEXT_BOLD,
														checked: coord:shapeTextBold(),
														onChange: coord:setShapeTextBold
													),
													Checkbox(
														label: SpecDrawStrings:PROP_TEXT_ITALIC,
														checked: coord:shapeTextItalic(),
														onChange: coord:setShapeTextItalic
													),
													Checkbox(
														label: SpecDrawStrings:PROP_TEXT_MONO,
														checked: coord:shapeTextMono(),
														onChange: coord:setShapeTextMono
													)
												])
											)
										])
									),
									Column(
										gapPt: 6.0,
										visible: coord:isGradientVisible(),
										children: Array([
											GradientStopBar(
												revision: coord:gradStopRev(),
												selectedIndex: coord:selectedGradStopIndex(),
												getStops: coord:activeGradStops,
												onSelect: coord:selectGradStop,
												onAdd: coord:addGradStop,
												onMove: coord:setGradStopOffset,
												onDropColor: coord:dropGradStopColor
											),
											GradientStopTable(
												revision: coord:gradStopRev(),
												selectedIndex: coord:selectedGradStopIndex(),
												getStops: coord:activeGradStops,
												onSelect: coord:selectGradStop,
												onRemove: coord:removeGradStop,
												onSwapColors: coord:swapGradStopColors,
												onDropColor: coord:dropGradStopColor
											),
											Button(
												label: 'Add Stop',
												compact: true,
												tooltip: 'Add gradient stop',
												onClick: coord:addDefaultGradStop
											)
										])
									)
								])
							)
					])
				)
			)
		);
	}

	local Function of Node is buildColorDropTarget(
		IntEmitter is color,
		Function(String) is onDrop,
		BoolEmitter is armed,
		Function() is onArm,
		String is tooltip,
		BoolEmitter is visible: (initial: true)
	){
		return Panel(
			paddingPt: 0.0,
			visible: visible,
			child: DropTarget(
				onDrop: onDrop,
				tooltip: tooltip,
				onClick: onArm,
				armed: armed,
				child: Padding(
					all: 4.0,
					child: Row(
						gapPt: 6.0,
						children: Array([
							ColorSwatch(color: color, widthPx: 28, heightPx: 18),
							Label(text: 'Drop or click', muted: true)
						])
					)
				)
			)
		);
	}
}
