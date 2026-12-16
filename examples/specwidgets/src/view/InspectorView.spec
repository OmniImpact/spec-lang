#! Package specwidgets:view
#! Pure CIMV right-hand property inspector bound to [IInspectorCoordinator].

## Declarative property inspector using [Section], [Grid], [ColorDropdown], and [Slider].
Class is InspectorView{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', FloatEmitter],
		['base', 'suit', 'layout', [Column, Grid, Node, Padding, Row]],
		['base', 'stitch', [Button, Checkbox, ColorSwatchDropdown, Label, NumberInput, Panel, ScrollView, Section, SelectDropdown, Slider, TextInput]],
		['base', 'wardrobe', ListView],
		['specwidgets', 'util', SpecWidgetsConsts],
		['specwidgets', 'coordinator', 'interfaces', IInspectorCoordinator]
	];

	## Builds the scrollable right-hand inspector bound to [coord].
	Function of Node is build(IInspectorCoordinator is coord){
		Panel(
			child: ScrollView(
				compact: true,
				child: Padding(
					left: SpecWidgetsConsts:PANEL_PAD_PT,
					top: SpecWidgetsConsts:PANEL_PAD_PT,
					bottom: SpecWidgetsConsts:PANEL_PAD_PT,
					right: 16.0,
					child: Column(
						gapPt: SpecWidgetsConsts:SECTION_GAP_PT,
						children: Array([
							buildWidgetPropsSection(coord: coord),
							buildWidgetVarsSection(coord: coord),
							buildItemCommonSection(coord: coord),
							buildSurfaceSection(coord: coord),
							buildLineSection(coord: coord),
							buildTextSection(coord: coord)
						])
					)
				)
			)
		)
	}

	local Function of Node is buildWidgetPropsSection(IInspectorCoordinator is coord){
		Section(
			title: 'Widget Properties',
			visible: coord:showWidgetProps(),
			gapPt: SpecWidgetsConsts:ROW_GAP_PT,
			children: Array([
				Grid(
					columns: 2,
					fitColumns: false,
					colGapPt: 8.0,
					rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Label(text: 'Widget Name', muted: true),
						TextInput(text: coord:docWidgetName(), minWidthPt: 92.0, onChange: coord:setDocWidgetName),
						Label(text: 'Width (pt)', muted: true),
						numField(value: coord:docWidthPt(), minVal: 32.0, maxVal: 4096.0, step: 10.0, onChange: coord:setDocWidth),
						Label(text: 'Height (pt)', muted: true),
						numField(value: coord:docHeightPt(), minVal: 32.0, maxVal: 4096.0, step: 10.0, onChange: coord:setDocHeight),
						Label(text: 'Grid (pt)', muted: true),
						numField(value: coord:docGridSizePt(), minVal: 2.0, maxVal: 200.0, step: 2.0, onChange: coord:setDocGridSize),
						Label(text: 'Snap to Grid', muted: true),
						Checkbox(label: '', checked: coord:docSnapEnabled(), onChange: coord:setDocSnap),
						Label(text: 'Show Grid', muted: true),
						Checkbox(label: '', checked: coord:docShowGrid(), onChange: coord:setDocShowGrid),
						Label(text: 'Grid Opacity', muted: true),
						Row(
							gapPt: 6.0,
							flexFlags: Array([true, false]),
							children: Array([
								Slider(minVal: 5.0, maxVal: 213.0, step: 1.0, value: coord:docGridOpacity(), onChange: coord:setDocGridOpacity),
								Label(text: coord:docGridOpacityText(), muted: true)
							])
						)
					])
				)
			])
		)
	}

	local Function of Node is buildWidgetVarsSection(IInspectorCoordinator is coord){
		Section(
			title: 'Widget Variables',
			visible: coord:showWidgetVars(),
			gapPt: SpecWidgetsConsts:ROW_GAP_PT,
			children: Array([
				TextInput(
					text: coord:newVarKey(),
					placeholder: 'Variable key...',
					onChange: coord:setNewVarKey,
					onSubmit: coord:submitNewVarKey
				),
				Button(label: 'Add Variable', expand: true, onClick: coord:addVariable),
				ListView(
					itemsEmitter: coord:variableKeys(),
					minWidthPt: 180.0,
					heightPt: 180.0,
					onSelect: coord:selectVariableRow
				),
				Button(label: 'Remove Selected', expand: true, onClick: coord:removeSelectedVariable)
			])
		)
	}

	local Function of Node is buildItemCommonSection(IInspectorCoordinator is coord){
		Section(
			title: 'Item & Location',
			visible: coord:showItemProps(),
			gapPt: SpecWidgetsConsts:ROW_GAP_PT,
			children: Array([
				Grid(
					columns: 2,
					fitColumns: false,
					colGapPt: 8.0,
					rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Label(text: 'Name', muted: true),
						TextInput(text: coord:itemName(), minWidthPt: 92.0, onChange: coord:setItemName),
						Label(text: 'X (pt)', muted: true),
						numField(value: coord:placementX(), minVal: -2000.0, maxVal: 4000.0, step: 1.0, onChange: coord:setPlacementX),
						Label(text: 'Y (pt)', muted: true),
						numField(value: coord:placementY(), minVal: -2000.0, maxVal: 4000.0, step: 1.0, onChange: coord:setPlacementY),
						Label(text: 'Location', muted: true),
						Row(
							gapPt: 4.0,
							children: Array([
								Label(text: coord:placementSummary()),
								Button(label: '<', compact: true, onClick: coord:prevPlacement),
								Button(label: '>', compact: true, onClick: coord:nextPlacement),
								Button(label: 'Del', compact: true, onClick: coord:removePlacement)
							])
						)
					])
				)
			])
		)
	}

	local Function of Node is buildSurfaceSection(IInspectorCoordinator is coord){
		Section(
			title: 'Surface',
			visible: coord:showSurfaceProps(),
			gapPt: SpecWidgetsConsts:ROW_GAP_PT,
			children: Array([
				Grid(
					columns: 2,
					fitColumns: false,
					colGapPt: 8.0,
					rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Label(text: 'Width', muted: true),
						numField(value: coord:surfWidth(), minVal: 4.0, maxVal: 4096.0, step: 2.0, onChange: coord:setSurfWidth),
						Label(text: 'Height', muted: true),
						numField(value: coord:surfHeight(), minVal: 4.0, maxVal: 4096.0, step: 2.0, onChange: coord:setSurfHeight),
						Label(text: 'Radius', muted: true),
						numField(value: coord:surfRadius(), minVal: 0.0, maxVal: 512.0, step: 1.0, onChange: coord:setSurfRadius),
						Label(text: 'Fill Mode', muted: true),
						SelectDropdown(
							options: Array(['Solid', 'Linear Gradient', 'Radial Gradient']),
							selectedIndex: coord:surfFillKindIdx(),
							compact: true,
							onSelect: coord:setSurfFillKindIdx
						),
						Label(text: 'Fill Color', muted: true),
						ColorSwatchDropdown(color: coord:surfFillColor(), showAlpha: true, onChange: coord:setSurfFillColor)
					])
				),
				Column(
					visible: coord:showGradientProps(),
					gapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Grid(
							columns: 2,
							fitColumns: false,
							colGapPt: 8.0,
							rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
							children: Array([
								Label(text: 'Color B', muted: true),
								ColorSwatchDropdown(color: coord:surfGradColorB(), showAlpha: true, onChange: coord:setSurfGradColorB),
								Label(text: 'Angle', muted: true),
								Row(
									gapPt: 6.0,
									flexFlags: Array([true, false]),
									children: Array([
										Slider(minVal: -180.0, maxVal: 180.0, step: 15.0, value: coord:surfGradAngle(), onChange: coord:setSurfGradAngle),
										Label(text: coord:surfGradAngleText(), muted: true)
									])
								),
								Label(text: 'Blend', muted: true),
								Row(
									gapPt: 6.0,
									flexFlags: Array([true, false]),
									children: Array([
										Slider(minVal: 0.0, maxVal: 1.0, step: 0.05, value: coord:surfGradBlend(), onChange: coord:setSurfGradBlend),
										Label(text: coord:surfGradBlendText(), muted: true)
									])
								),
								Label(text: 'Reflected', muted: true),
								Checkbox(label: '', checked: coord:surfGradReflected(), onChange: coord:setSurfGradReflected)
							])
						)
					])
				),
				Grid(
					columns: 2,
					fitColumns: false,
					colGapPt: 8.0,
					rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Label(text: 'Border Color', muted: true),
						ColorSwatchDropdown(color: coord:surfBorderColor(), showAlpha: true, onChange: coord:setSurfBorderColor),
						Label(text: 'Border Width', muted: true),
						numField(value: coord:surfBorderWidth(), minVal: 0.0, maxVal: 64.0, step: 0.1, decimals: 1, onChange: coord:setSurfBorderWidth),
						Label(text: 'Border Style', muted: true),
						SelectDropdown(
							options: Array(['None', 'Single', 'Dotted', 'Double', 'Bevel', 'Groove', 'Inset', 'Outset']),
							selectedIndex: coord:surfBorderStyleIdx(),
							compact: true,
							onSelect: coord:setSurfBorderStyleIdx
						)
					])
				),
				Section(
					title: 'Shadow',
					gapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Grid(
							columns: 2,
							fitColumns: false,
							colGapPt: 8.0,
							rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
							children: Array([
								Label(text: 'Offset X', muted: true),
								numField(value: coord:surfShadowX(), minVal: -100.0, maxVal: 100.0, step: 0.5, decimals: 1, onChange: coord:setSurfShadowX),
								Label(text: 'Offset Y', muted: true),
								numField(value: coord:surfShadowY(), minVal: -100.0, maxVal: 100.0, step: 0.5, decimals: 1, onChange: coord:setSurfShadowY),
								Label(text: 'Blur', muted: true),
								numField(value: coord:surfShadowBlur(), minVal: 0.0, maxVal: 64.0, step: 0.5, decimals: 1, onChange: coord:setSurfShadowBlur),
								Label(text: 'Spread', muted: true),
								numField(value: coord:surfShadowSpread(), minVal: -32.0, maxVal: 64.0, step: 0.5, decimals: 1, onChange: coord:setSurfShadowSpread),
								Label(text: 'Color', muted: true),
								ColorSwatchDropdown(color: coord:surfShadowColor(), showAlpha: true, onChange: coord:setSurfShadowColor)
							])
						)
					])
				)
			])
		)
	}

	local Function of Node is buildLineSection(IInspectorCoordinator is coord){
		Section(
			title: 'Line',
			visible: coord:showLineProps(),
			gapPt: SpecWidgetsConsts:ROW_GAP_PT,
			children: Array([
				Grid(
					columns: 2,
					fitColumns: false,
					colGapPt: 8.0,
					rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Label(text: 'End X', muted: true),
						numField(value: coord:lineDx(), minVal: -4000.0, maxVal: 4000.0, step: 1.0, onChange: coord:setLineDx),
						Label(text: 'End Y', muted: true),
						numField(value: coord:lineDy(), minVal: -4000.0, maxVal: 4000.0, step: 1.0, onChange: coord:setLineDy),
						Label(text: 'Color', muted: true),
						ColorSwatchDropdown(color: coord:lineColor(), showAlpha: true, onChange: coord:setLineColor),
						Label(text: 'Thickness', muted: true),
						numField(value: coord:lineThickness(), minVal: 0.0, maxVal: 64.0, step: 0.1, decimals: 1, onChange: coord:setLineThickness),
						Label(text: 'Line Style', muted: true),
						SelectDropdown(
							options: Array(['None', 'Single', 'Dotted', 'Double', 'Bevel', 'Groove', 'Inset', 'Outset']),
							selectedIndex: coord:lineStyleIdx(),
							compact: true,
							onSelect: coord:setLineStyleIdx
						)
					])
				)
			])
		)
	}

	local Function of Node is buildTextSection(IInspectorCoordinator is coord){
		Section(
			title: 'Text',
			visible: coord:showTextProps(),
			gapPt: SpecWidgetsConsts:ROW_GAP_PT,
			children: Array([
				Grid(
					columns: 2,
					fitColumns: false,
					colGapPt: 8.0,
					rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Label(text: 'Text', muted: true),
						TextInput(text: coord:textContent(), minWidthPt: 92.0, onChange: coord:setTextContent),
						Label(text: 'Box Width', muted: true),
						numField(value: coord:textWidth(), minVal: 16.0, maxVal: 4096.0, step: 4.0, onChange: coord:setTextWidth),
						Label(text: 'Box Height', muted: true),
						numField(value: coord:textHeight(), minVal: 16.0, maxVal: 4096.0, step: 4.0, onChange: coord:setTextHeight),
						Label(text: 'Font Size', muted: true),
						numField(value: coord:textFontSize(), minVal: 8.0, maxVal: 256.0, step: 0.5, decimals: 1, onChange: coord:setTextFontSize),
						Label(text: 'H Align', muted: true),
						SelectDropdown(
							options: Array(['Left', 'Center', 'Right']),
							selectedIndex: coord:textHAlignIdx(),
							compact: true,
							onSelect: coord:setTextHAlignIdx
						),
						Label(text: 'V Align', muted: true),
						SelectDropdown(
							options: Array(['Top', 'Middle', 'Bottom']),
							selectedIndex: coord:textVAlignIdx(),
							compact: true,
							onSelect: coord:setTextVAlignIdx
						),
						Label(text: 'Color', muted: true),
						ColorSwatchDropdown(color: coord:textColor(), showAlpha: true, onChange: coord:setTextColor),
						Label(text: 'Bold', muted: true),
						Checkbox(label: '', checked: coord:textBold(), onChange: coord:setTextBold),
						Label(text: 'Wrap Text', muted: true),
						Checkbox(label: '', checked: coord:textWrap(), onChange: coord:setTextWrap),
						Label(text: 'Controllable', muted: true),
						Checkbox(label: '', checked: coord:textControllable(), onChange: coord:setTextControllable)
					])
				),
				Column(
					visible: coord:showControlKeyProp(),
					gapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Grid(
							columns: 2,
							fitColumns: false,
							colGapPt: 8.0,
							rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
							children: Array([
								Label(text: 'Control Key', muted: true),
								TextInput(text: coord:textControlKey(), minWidthPt: 92.0, onChange: coord:setTextControlKey),
								Label(text: 'Prefix', muted: true),
								TextInput(text: coord:textPrefix(), minWidthPt: 92.0, onChange: coord:setTextPrefix),
								Label(text: 'Prefix Var', muted: true, visible: coord:showVarDropdowns()),
								SelectDropdown(
									optionsEmitter: coord:varDropdownOptions(),
									selectedIndex: coord:textPrefixVarIdx(),
									compact: true,
									visible: coord:showVarDropdowns(),
									onSelect: coord:setTextPrefixVarIdx
								),
								Label(text: 'Prefix Bold', muted: true),
								Checkbox(label: '', checked: coord:textPrefixBold(), onChange: coord:setTextPrefixBold),
								Label(text: 'Suffix', muted: true),
								TextInput(text: coord:textSuffix(), minWidthPt: 92.0, onChange: coord:setTextSuffix),
								Label(text: 'Suffix Var', muted: true, visible: coord:showVarDropdowns()),
								SelectDropdown(
									optionsEmitter: coord:varDropdownOptions(),
									selectedIndex: coord:textSuffixVarIdx(),
									compact: true,
									visible: coord:showVarDropdowns(),
									onSelect: coord:setTextSuffixVarIdx
								),
								Label(text: 'Suffix Bold', muted: true),
								Checkbox(label: '', checked: coord:textSuffixBold(), onChange: coord:setTextSuffixBold)
							])
						)
					])
				),
				Section(
					title: 'Text Effects',
					gapPt: SpecWidgetsConsts:ROW_GAP_PT,
					children: Array([
						Grid(
							columns: 2,
							fitColumns: false,
							colGapPt: 8.0,
							rowGapPt: SpecWidgetsConsts:ROW_GAP_PT,
							children: Array([
								Label(text: 'Outline (pt)', muted: true),
								numField(value: coord:textOutlinePx(), minVal: 0.0, maxVal: 16.0, step: 0.1, decimals: 1, onChange: coord:setTextOutlinePx),
								Label(text: 'Outline Color', muted: true),
								ColorSwatchDropdown(color: coord:textOutlineColor(), showAlpha: true, onChange: coord:setTextOutlineColor),
								Label(text: 'Shadow X', muted: true),
								numField(value: coord:textShadowX(), minVal: -32.0, maxVal: 32.0, step: 0.5, decimals: 1, onChange: coord:setTextShadowX),
								Label(text: 'Shadow Y', muted: true),
								numField(value: coord:textShadowY(), minVal: -32.0, maxVal: 32.0, step: 0.5, decimals: 1, onChange: coord:setTextShadowY),
								Label(text: 'Shadow Blur', muted: true),
								numField(value: coord:textShadowBlur(), minVal: 0.0, maxVal: 16.0, step: 0.5, decimals: 1, onChange: coord:setTextShadowBlur),
								Label(text: 'Shadow Color', muted: true),
								ColorSwatchDropdown(color: coord:textShadowColor(), showAlpha: true, onChange: coord:setTextShadowColor)
							])
						)
					])
				)
			])
		)
	}

	local Function of Node is numField(
		FloatEmitter is value,
		Float is minVal,
		Float is maxVal,
		Float is step,
		Int is decimals: 0,
		Function(Float) is onChange
	){
		NumberInput(
			value: value,
			minVal: minVal,
			maxVal: maxVal,
			step: step,
			decimals: decimals,
			minWidthPt: 92.0,
			onChange: onChange
		)
	}
}
