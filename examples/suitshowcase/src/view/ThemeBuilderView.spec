#! Package suitshowcase:view
#! Theme Builder view: Material editors, TextStylesEditor, ThemeNumbers, and State Effects.

Class is ThemeBuilderView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()],
		['base', 'struct', Array],
		['base', 'fabric', [Color, FillStyle, SolidFill, StrokeStyle]],
		['base', 'suit', [Theme, Material, EffectConfig]],
		['base', 'suit', 'layout', [Node, Row, Column, Grid, Padding]],
		['base', 'scrap', [Badge, ColorSwatchDropdown, Label, SelectDropdown, Slider, Switch, ScrollView, TabEdge, TabContainer, TextInput, Panel]],
		['base', 'wardrobe', [MaterialEditor, TextStylesEditor]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildEffectGroup(String is name, EffectConfig is cfg, ShowcaseViewModel is vm){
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
						Slider(minVal: -100.0, maxVal: 100.0, value: cfg:brightness * 100.0, step: 1.0, onChange: local Function(Float is v){
							cfg:brightness: v / 100.0;
							vm:requestRedraw();
						}),
						Label(text: 'Saturation %:', wrap: true, maxWidthPt: 82.0),
						Slider(minVal: -100.0, maxVal: 100.0, value: cfg:saturationShift * 100.0, step: 1.0, onChange: local Function(Float is v){
							cfg:saturationShift: v / 100.0;
							vm:requestRedraw();
						}),
						Label(text: 'Tint Deg:', wrap: true, maxWidthPt: 82.0),
						Slider(minVal: -180.0, maxVal: 180.0, value: cfg:tintShiftDeg, step: 5.0, onChange: local Function(Float is v){
							cfg:tintShiftDeg: v;
							vm:requestRedraw();
						})
					])
				)
			])
		)
	}

	held Function is addTintRow(Array of Node is cells, String is key, String is title, Theme is theme, ShowcaseViewModel is vm){
		local Color is curCol: theme:tints:byName(name: key):baseColorA();
		cells:add(item: Badge(text: title, tint: key));
		cells:add(item: ColorSwatchDropdown(color: curCol, linearPicker: true, compactPicker: true, showAlpha: true, onChange: local Function(Color is nextCol){
			theme:tints:setByName(name: key, fill: SolidFill(colorA: nextCol) as FillStyle);
			vm:requestRedraw();
		}));
	}

	held Function of Node is buildNumbersPage(Theme is theme, ShowcaseViewModel is vm){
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
								Slider(minVal: 7.0, maxVal: 18.0, value: theme:sizes:baseTextPt, step: 0.5, onChange: local Function(Float is v){
									theme:sizes:baseTextPt: v;
									vm:requestRedraw();
								}),
								Label(text: 'Control Padding Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 1.0, maxVal: 18.0, value: theme:sizes:controlPaddingPt, step: 0.5, onChange: local Function(Float is v){
									theme:sizes:controlPaddingPt: v;
									vm:requestRedraw();
								}),
								Label(text: 'Compact Control Padding:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 0.0, maxVal: 12.0, value: theme:sizes:compactControlPaddingPt, step: 0.5, onChange: local Function(Float is v){
									theme:sizes:compactControlPaddingPt: v;
									vm:requestRedraw();
								}),
								Label(text: 'Scrollbar Size Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 6.0, maxVal: 26.0, value: theme:sizes:scrollbarSizePt, step: 1.0, onChange: local Function(Float is v){
									theme:sizes:scrollbarSizePt: v;
									vm:requestRedraw();
								}),
								Label(text: 'Compact Scrollbar Size:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 4.0, maxVal: 18.0, value: theme:sizes:compactScrollbarSizePt, step: 0.5, onChange: local Function(Float is v){
									theme:sizes:compactScrollbarSizePt: v;
									vm:requestRedraw();
								}),
								Label(text: 'Container Spacing Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 0.0, maxVal: 24.0, value: theme:sizes:containerSpacingPt, step: 0.5, onChange: local Function(Float is v){
									theme:sizes:containerSpacingPt: v;
									vm:requestRedraw();
								}),
								Label(text: 'Container Padding Pt:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 0.0, maxVal: 28.0, value: theme:sizes:containerPaddingPt, step: 0.5, onChange: local Function(Float is v){
									theme:sizes:containerPaddingPt: v;
									vm:requestRedraw();
								}),
								Label(text: 'Divider Ratio:', wrap: true, maxWidthPt: 88.0),
								Slider(minVal: 0.0, maxVal: 1.0, value: theme:sizes:dividerRatio, step: 0.05, onChange: local Function(Float is v){
									theme:sizes:dividerRatio: v;
									vm:requestRedraw();
								})
							])
						)
					])
				)
			)
		)
	}

	held Function of Node is buildEffectsPage(Theme is theme, ShowcaseViewModel is vm){
		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Column(
				gapPt: 8.0,
				children: Array([
					Label(text: 'State Effects (Brightness, Saturation & Tint)', bold: true),
					ThemeBuilderView:buildEffectGroup(name: 'Hover', cfg: theme:effects:hover, vm: vm),
					ThemeBuilderView:buildEffectGroup(name: 'Focus', cfg: theme:effects:focus, vm: vm),
					ThemeBuilderView:buildEffectGroup(name: 'Press', cfg: theme:effects:press, vm: vm),
					ThemeBuilderView:buildEffectGroup(name: 'Active', cfg: theme:effects:active, vm: vm)
				])
			)
		)
	}

	held Function of Node is buildCursorPage(Theme is theme, ShowcaseViewModel is vm){
		local Label is curWidthLbl: Label(text: (theme:cursor:getWidthPt() as String) . ' pt', muted: true);
		local Color is initSecCol: Conditional:if({ theme:cursor:isSecondaryColorSet() }, { theme:cursor:getSecondaryColor() }, { Color(r: 220, g: 120, b: 60) });
		local Array of StrokeStyle is curStyles: Array([
			StrokeStyle:SINGLE, StrokeStyle:DOUBLE, StrokeStyle:BEVEL,
			StrokeStyle:GROOVE, StrokeStyle:INSET, StrokeStyle:OUTSET
		]);
		local Int is curStyleIdx: 0;
		local Int is csi: 0;
		Loops:while({ csi < curStyles:length() }, {
			Conditional:if({ curStyles:get(index: csi) == theme:cursor:style }, { curStyleIdx: csi; });
			csi: csi + 1;
		});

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
										Slider(minVal: 0.5, maxVal: 4.0, value: theme:cursor:getWidthPt(), step: 0.25, onChange: local Function(Float is v){
											theme:cursor:widthPt: v;
											theme:cursor:hasWidth: true;
											curWidthLbl:setText(next: (v as String) . ' pt');
											vm:requestRedraw();
										}),
										curWidthLbl
									])
								),
								Label(text: 'Primary Color:', wrap: true, maxWidthPt: 82.0),
								ColorSwatchDropdown(color: theme:cursor:getLineColor(), linearPicker: true, compactPicker: true, showAlpha: true, onChange: local Function(Color is nextCol){
									theme:cursor:lineColor: nextCol;
									theme:cursor:hasColor: true;
									vm:requestRedraw();
								}),
								Label(text: 'Secondary Color:', wrap: true, maxWidthPt: 82.0),
								Row(
									gapPt: 8.0,
									children: Array([
										ColorSwatchDropdown(color: initSecCol, linearPicker: true, compactPicker: true, showAlpha: true, onChange: local Function(Color is nextCol){
											theme:cursor:secondaryColor: nextCol;
											theme:cursor:hasSecondaryColor: true;
											vm:requestRedraw();
										}),
										Switch(checked: theme:cursor:isSecondaryColorSet(), onChange: local Function(Boolean is next){
											theme:cursor:hasSecondaryColor: next;
											Conditional:if({ next && theme:cursor:secondaryColor:alpha() == 0 }, {
												theme:cursor:secondaryColor: initSecCol;
											});
											vm:requestRedraw();
										})
									])
								),
								Label(text: 'Style:', wrap: true, maxWidthPt: 82.0),
								SelectDropdown(
									options: Array(['Single', 'Double', 'Bevel', 'Groove', 'Inset', 'Outset']),
									selectedIndex: curStyleIdx,
									onSelect: local Function(Int is idx){
										Conditional:if({ idx >= 0 && idx < curStyles:length() }, {
											theme:cursor:style: curStyles:get(index: idx);
											theme:cursor:hasStyle: true;
											vm:requestRedraw();
										});
									}
								)
							])
						),
						TextInput(text: 'Click here to preview cursor')
					])
				)
			)
		)
	}

	held Function of Node is buildTintsPage(Theme is theme, ShowcaseViewModel is vm){
		local Array of Node is tintCells: Array();
		ThemeBuilderView:addTintRow(cells: tintCells, key: 'positive', title: 'Positive', theme: theme, vm: vm);
		ThemeBuilderView:addTintRow(cells: tintCells, key: 'negative', title: 'Negative', theme: theme, vm: vm);
		ThemeBuilderView:addTintRow(cells: tintCells, key: 'neutral', title: 'Neutral', theme: theme, vm: vm);
		ThemeBuilderView:addTintRow(cells: tintCells, key: 'alert', title: 'Alert', theme: theme, vm: vm);
		ThemeBuilderView:addTintRow(cells: tintCells, key: 'hint', title: 'Hint', theme: theme, vm: vm);
		ThemeBuilderView:addTintRow(cells: tintCells, key: 'passive', title: 'Passive', theme: theme, vm: vm);

		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Padding(
				all: 8.0,
				child: Column(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Semantic Tints (theme:tints)', bold: true),
						Grid(children: tintCells, columns: 2, colGapPt: 10.0, rowGapPt: 6.0, fitColumns: true)
					])
				)
			)
		)
	}

	held Function of Node is build(ShowcaseViewModel is vm){
		local Theme is theme: vm:theme;
		local Array of Material is allMats: vm:allThemeMaterials();
		local Function is onMatChange: local Function(){
			vm:requestRedraw();
		};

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
							MaterialEditor(material: theme:background, anchorChoices: allMats, compactColorPicker: true, onChange: onMatChange),
							MaterialEditor(material: theme:panel, anchorChoices: allMats, compactColorPicker: true, onChange: onMatChange),
							MaterialEditor(material: theme:surface, anchorChoices: allMats, compactColorPicker: true, onChange: onMatChange),
							MaterialEditor(material: theme:button, anchorChoices: allMats, compactColorPicker: true, onChange: onMatChange),
							MaterialEditor(material: theme:groove, anchorChoices: allMats, compactColorPicker: true, onChange: onMatChange),
							MaterialEditor(material: theme:layer, anchorChoices: allMats, compactColorPicker: true, onChange: onMatChange),
							MaterialEditor(material: theme:foreground, anchorChoices: allMats, textPreview: true, compactColorPicker: true, onChange: onMatChange),
							MaterialEditor(material: theme:highlight, anchorChoices: allMats, compactColorPicker: true, onChange: onMatChange),
							MaterialEditor(material: theme:accent, anchorChoices: allMats, compactColorPicker: true, onChange: onMatChange),
							ThemeBuilderView:buildCursorPage(theme: theme, vm: vm),
							ThemeBuilderView:buildTintsPage(theme: theme, vm: vm),
							TextStylesEditor(textStyles: theme:textStyles, compactColorPicker: true, onChange: onMatChange),
							ThemeBuilderView:buildNumbersPage(theme: theme, vm: vm),
							ThemeBuilderView:buildEffectsPage(theme: theme, vm: vm)
						]),
						edge: TabEdge:TOP,
						onTabChange: local Function(Int is _idx){
							vm:requestRedraw();
						}
					)
				])
			)
		)
	}
}
