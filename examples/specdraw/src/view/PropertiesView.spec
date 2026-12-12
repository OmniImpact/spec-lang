#! Package specdraw:view
#! Pure CIMV Properties panel showing Page configuration (size, units, and draggable background color target).

## Declarative Properties panel hoisted onto [IPropertiesCoordinator].
Class is PropertiesView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter]],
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
									buildColorDropRow(
										label: SpecDrawStrings:PROP_BACKGROUND,
										color: coord:pageBackgroundColor(),
										onDrop: coord:dropPageBackgroundColor,
										armed: coord:isSwatchTargetArmed(targetId: 'page_bg'),
										onArm: local Function(){ coord:armSwatchTarget(targetId: 'page_bg'); },
										tooltip: 'Drop a palette swatch or click then pick a swatch to set page background'
									)
								])
							),
							Column(
								gapPt: 8.0,
								visible: coord:isShapeVisible(),
								children: Array([
									Label(text: SpecDrawStrings:PROP_SHAPE_HEADER, bold: true),
									Row(
										gapPt: 6.0,
										flexFlags: Array([false, true]),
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
											)
										])
									),
									buildColorDropRow(
										label: SpecDrawStrings:PROP_BORDER_COLOR,
										color: coord:shapeBorderColor(),
										onDrop: coord:dropShapeBorderColor,
										armed: coord:isSwatchTargetArmed(targetId: 'border'),
										onArm: local Function(){ coord:armSwatchTarget(targetId: 'border'); },
										tooltip: 'Drop a palette swatch or click then pick a swatch to set border color'
									),
									Row(
										gapPt: 6.0,
										visible: coord:isRectCornerVisible(),
										flexFlags: Array([false, true]),
										children: Array([
											Label(text: SpecDrawStrings:PROP_CORNER_RADIUS),
											NumberInput(
												value: coord:shapeCornerRadius(),
												minVal: 0.0,
												maxVal: 512.0,
												step: 2.0,
												decimals: 0,
												minWidthPt: 90.0,
												onChange: coord:setShapeCornerRadius
											)
										])
									),
									Row(
										gapPt: 6.0,
										flexFlags: Array([false, true]),
										children: Array([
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
											)
										])
									),
									buildColorDropRow(
										label: SpecDrawStrings:PROP_FILL_COLOR,
										color: coord:shapeFillColor(),
										onDrop: coord:dropShapeFillColor,
										armed: coord:isSwatchTargetArmed(targetId: 'fill1'),
										onArm: local Function(){ coord:armSwatchTarget(targetId: 'fill1'); },
										tooltip: 'Drop a palette swatch or click then pick a swatch to set fill color'
									),
									buildColorDropRow(
										label: SpecDrawStrings:PROP_FILL_COLOR2,
										color: coord:shapeFillColor2(),
										onDrop: coord:dropShapeFillColor2,
										armed: coord:isSwatchTargetArmed(targetId: 'fill2'),
										onArm: local Function(){ coord:armSwatchTarget(targetId: 'fill2'); },
										tooltip: 'Drop a palette swatch or click then pick a swatch to set gradient end color',
										visible: coord:isGradientVisible()
									),
									Row(
										gapPt: 6.0,
										visible: coord:isLinearGradVisible(),
										flexFlags: Array([false, true]),
										children: Array([
											Label(text: SpecDrawStrings:PROP_GRAD_ANGLE),
											NumberInput(
												value: coord:shapeGradAngle(),
												minVal: -360.0,
												maxVal: 360.0,
												step: 15.0,
												decimals: 0,
												minWidthPt: 90.0,
												onChange: coord:setShapeGradAngle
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

	local Function of Node is buildColorDropRow(
		String is label,
		IntEmitter is color,
		Function(String) is onDrop,
		BoolEmitter is armed,
		Function() is onArm,
		String is tooltip,
		BoolEmitter is visible: (initial: true)
	){
		return Row(
			gapPt: 8.0,
			visible: visible,
			flexFlags: Array([false, true]),
			children: Array([
				Label(text: label),
				Panel(
					paddingPt: 0.0,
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
									ColorSwatchNode(color: color, widthPx: 28, heightPx: 18),
									Label(text: 'Drop or click', muted: true)
								])
							)
						)
					)
				)
			])
		);
	}
}
