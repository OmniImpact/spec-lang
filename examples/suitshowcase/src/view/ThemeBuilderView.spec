#! Package suitshowcase:view
#! Theme Builder view: Material editors, TextStylesEditor, ThemeNumbers, and State Effects.

Class of SuitView is ThemeBuilderView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [Theme, Material, EffectConfig]],
		['base', 'stitch', SuitView],
		['base', 'scrap', TabEdge],
		['base', 'wardrobe', [MaterialEditor, TextStylesEditor]],
		['suitshowcase', 'util', ShowcaseThemeAdapter],
		['suitshowcase', 'coordinator', 'interfaces', IThemeBuilderCoordinator]
	];

	held Function of Node is buildEffectGroup(
		String is name,
		EffectConfig is cfg,
		Function(Float) is onBrightness,
		Function(Float) is onSaturation,
		Function(Float) is onTint
	){
		Column(
			gapPt: 6.0,
			children: Array([
				Label(text: name, bold: true),
				Grid(
					columns: 2,
					colGapPt: 8.0,
					rowGapPt: 6.0,
					fitColumns: true,
					children: Array([
						Label(text: 'Brightness %:', wrap: true, maxWidthPt: 82.0),
						Slider(minVal: -100.0, maxVal: 100.0, value: cfg:brightness * 100.0, step: 1.0, onChange: onBrightness),
						Label(text: 'Saturation %:', wrap: true, maxWidthPt: 82.0),
						Slider(minVal: -100.0, maxVal: 100.0, value: cfg:saturationShift * 100.0, step: 1.0, onChange: onSaturation),
						Label(text: 'Tint Deg:', wrap: true, maxWidthPt: 82.0),
						Slider(minVal: -180.0, maxVal: 180.0, value: cfg:tintShiftDeg, step: 5.0, onChange: onTint)
					])
				)
			])
		)
	}

	held Function of Node is buildNumbersPage(IThemeBuilderCoordinator is coord, Theme is theme){
		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Padding(
				all: 8.0,
				child: Column(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Theme Numbers & Sizes', bold: true),
						Grid(
							columns: 2,
							colGapPt: 8.0,
							rowGapPt: 6.0,
							fitColumns: true,
							children: Array([
								Label(text: 'Base Text Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 7.0, maxVal: 18.0, value: theme:sizes:baseTextPt, step: 0.5, onChange: coord:setBaseTextPt),
								Label(text: 'Control Padding Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 1.0, maxVal: 18.0, value: theme:sizes:controlPaddingPt, step: 0.5, onChange: coord:setControlPaddingPt),
								Label(text: 'Compact Control Padding:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 0.0, maxVal: 12.0, value: theme:sizes:compactControlPaddingPt, step: 0.5, onChange: coord:setCompactControlPaddingPt),
								Label(text: 'Scrollbar Size Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 6.0, maxVal: 26.0, value: theme:sizes:scrollbarSizePt, step: 1.0, onChange: coord:setScrollbarSizePt),
								Label(text: 'Compact Scrollbar Size:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 4.0, maxVal: 18.0, value: theme:sizes:compactScrollbarSizePt, step: 0.5, onChange: coord:setCompactScrollbarSizePt),
								Label(text: 'Container Spacing Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 0.0, maxVal: 24.0, value: theme:sizes:containerSpacingPt, step: 0.5, onChange: coord:setContainerSpacingPt),
								Label(text: 'Container Padding Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 0.0, maxVal: 28.0, value: theme:sizes:containerPaddingPt, step: 0.5, onChange: coord:setContainerPaddingPt),
								Label(text: 'Divider Ratio:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 0.0, maxVal: 1.0, value: theme:sizes:dividerRatio, step: 0.05, onChange: coord:setDividerRatio)
							])
						)
					])
				)
			)
		)
	}

	held Function of Node is buildEffectsPage(IThemeBuilderCoordinator is coord, Theme is theme){
		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Column(
				gapPt: 8.0,
				children: Array([
					Label(text: 'State Effects (Brightness, Saturation & Tint)', bold: true),
					ThemeBuilderView:buildEffectGroup(
						name: 'Hover',
						cfg: theme:effects:hover,
						onBrightness: coord:setHoverBrightness,
						onSaturation: coord:setHoverSaturation,
						onTint: coord:setHoverTint
					),
					ThemeBuilderView:buildEffectGroup(
						name: 'Focus',
						cfg: theme:effects:focus,
						onBrightness: coord:setFocusBrightness,
						onSaturation: coord:setFocusSaturation,
						onTint: coord:setFocusTint
					),
					ThemeBuilderView:buildEffectGroup(
						name: 'Press',
						cfg: theme:effects:press,
						onBrightness: coord:setPressBrightness,
						onSaturation: coord:setPressSaturation,
						onTint: coord:setPressTint
					),
					ThemeBuilderView:buildEffectGroup(
						name: 'Active',
						cfg: theme:effects:active,
						onBrightness: coord:setActiveBrightness,
						onSaturation: coord:setActiveSaturation,
						onTint: coord:setActiveTint
					)
				])
			)
		)
	}

	held Function of Node is buildCursorPage(IThemeBuilderCoordinator is coord, Theme is theme){
		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Padding(
				all: 8.0,
				child: Column(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Cursor Line Configuration (theme:cursor)', bold: true),
						Grid(
							columns: 2,
							colGapPt: 8.0,
							rowGapPt: 6.0,
							fitColumns: true,
							children: Array([
								Label(text: 'Width Pt:', wrap: true, maxWidthPt: 82.0),
								Row(
									gapPt: 8.0,
									flexFlags: Array([true, false]),
									children: Array([
										Slider(minVal: 0.5, maxVal: 4.0, value: theme:cursor:getWidthPt(), step: 0.25, onChange: coord:setCursorWidth),
										Label(text: coord:cursorWidthText(), muted: true)
									])
								),
								Label(text: 'Primary Color:', wrap: true, maxWidthPt: 82.0),
								ColorSwatchDropdown(
									color: theme:cursor:getLineColor(),
									linearPicker: true,
									compactPicker: true,
									showAlpha: true,
									onChange: coord:setCursorPrimaryColor
								),
								Label(text: 'Secondary Color:', wrap: true, maxWidthPt: 82.0),
								Row(
									gapPt: 8.0,
									children: Array([
										ColorSwatchDropdown(
											color: coord:initialSecondaryCursorColor(),
											linearPicker: true,
											compactPicker: true,
											showAlpha: true,
											onChange: coord:setCursorSecondaryColor
										),
										Switch(checked: theme:cursor:isSecondaryColorSet(), onChange: coord:setCursorSecondaryEnabled)
									])
								),
								Label(text: 'Style:', wrap: true, maxWidthPt: 82.0),
								SelectDropdown(
									options: Array(['Single', 'Double', 'Bevel', 'Groove', 'Inset', 'Outset']),
									selectedIndex: coord:initialCursorStyleIndex(),
									onSelect: coord:selectCursorStyle
								)
							])
						),
						TextInput(text: 'Click here to preview cursor')
					])
				)
			)
		)
	}

	held Function of Node is buildTintsPage(IThemeBuilderCoordinator is coord, Theme is theme){
		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Padding(
				all: 8.0,
				child: Column(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Semantic Tints (theme:tints)', bold: true),
						Grid(
							columns: 2,
							colGapPt: 10.0,
							rowGapPt: 6.0,
							fitColumns: true,
							children: Array([
								Badge(text: 'Positive', tint: 'positive'),
								ColorSwatchDropdown(
									color: theme:tints:byName(name: 'positive'):baseColorA(),
									linearPicker: true,
									compactPicker: true,
									showAlpha: true,
									onChange: coord:setTintPositive
								),
								Badge(text: 'Negative', tint: 'negative'),
								ColorSwatchDropdown(
									color: theme:tints:byName(name: 'negative'):baseColorA(),
									linearPicker: true,
									compactPicker: true,
									showAlpha: true,
									onChange: coord:setTintNegative
								),
								Badge(text: 'Neutral', tint: 'neutral'),
								ColorSwatchDropdown(
									color: theme:tints:byName(name: 'neutral'):baseColorA(),
									linearPicker: true,
									compactPicker: true,
									showAlpha: true,
									onChange: coord:setTintNeutral
								),
								Badge(text: 'Alert', tint: 'alert'),
								ColorSwatchDropdown(
									color: theme:tints:byName(name: 'alert'):baseColorA(),
									linearPicker: true,
									compactPicker: true,
									showAlpha: true,
									onChange: coord:setTintAlert
								),
								Badge(text: 'Hint', tint: 'hint'),
								ColorSwatchDropdown(
									color: theme:tints:byName(name: 'hint'):baseColorA(),
									linearPicker: true,
									compactPicker: true,
									showAlpha: true,
									onChange: coord:setTintHint
								),
								Badge(text: 'Passive', tint: 'passive'),
								ColorSwatchDropdown(
									color: theme:tints:byName(name: 'passive'):baseColorA(),
									linearPicker: true,
									compactPicker: true,
									showAlpha: true,
									onChange: coord:setTintPassive
								)
							])
						)
					])
				)
			)
		)
	}

	held Function of Node is build(IThemeBuilderCoordinator is coord, Theme is theme){
		local Array of Material is allMats: ShowcaseThemeAdapter:materialsForTheme(theme: theme);

		Padding(
			all: 12.0,
			child: Column(
				gapPt: 10.0,
				flexFlags: Array([false, true]),
				children: Array([
					Panel(heightPt: 90.0),
					TabContainer(
						titles: Array(['Background', 'Panel', 'Surface', 'Button', 'Groove', 'Layer', 'Foreground', 'Highlight', 'Accent', 'Cursor', 'Tints', 'Text Styles', 'Numbers', 'Effects']),
						pages: Array([
							MaterialEditor(material: theme:background, anchorChoices: allMats, compactColorPicker: true, onChange: coord:onEdited),
							MaterialEditor(material: theme:panel, anchorChoices: allMats, compactColorPicker: true, onChange: coord:onEdited),
							MaterialEditor(material: theme:surface, anchorChoices: allMats, compactColorPicker: true, onChange: coord:onEdited),
							MaterialEditor(material: theme:button, anchorChoices: allMats, compactColorPicker: true, onChange: coord:onEdited),
							MaterialEditor(material: theme:groove, anchorChoices: allMats, compactColorPicker: true, onChange: coord:onEdited),
							MaterialEditor(material: theme:layer, anchorChoices: allMats, compactColorPicker: true, onChange: coord:onEdited),
							MaterialEditor(material: theme:foreground, anchorChoices: allMats, textPreview: true, compactColorPicker: true, onChange: coord:onEdited),
							MaterialEditor(material: theme:highlight, anchorChoices: allMats, compactColorPicker: true, onChange: coord:onEdited),
							MaterialEditor(material: theme:accent, anchorChoices: allMats, compactColorPicker: true, onChange: coord:onEdited),
							ThemeBuilderView:buildCursorPage(coord: coord, theme: theme),
							ThemeBuilderView:buildTintsPage(coord: coord, theme: theme),
							TextStylesEditor(textStyles: theme:textStyles, compactColorPicker: true, onChange: coord:onEdited),
							ThemeBuilderView:buildNumbersPage(coord: coord, theme: theme),
							ThemeBuilderView:buildEffectsPage(coord: coord, theme: theme)
						]),
						edge: TabEdge:TOP,
						onTabChange: coord:onTabChanged
					)
				])
			)
		)
	}
}
