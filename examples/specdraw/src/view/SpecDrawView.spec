#! Package specdraw:view
#! Pure declarative CIMV root view for the SpecDraw main window.

## Root [SuitView] hoisting [ISpecDrawCoordinator].
Class of SuitView is SpecDrawView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'fabric', ThemePreset],
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', [ICursor, ISuitDialog, SuitApp, SvgCursor, Theme]],
		['base', 'suit', 'layout', [Column, GridFlexH, GridFlexPanel, GridFlexV, Node]],
		['base', 'scrap', [TabToolbar, TabToolbarContainer, TabToolbarGroup]],
		['base', 'stitch', [Bar, Button, Label, MenuBar, NumberInput, ScrollView, Slider, SuitView, TabContainer]],
		['base', 'wardrobe', 'file', FileDialog],
		['specdraw', 'model', ColorPalette],
		['specdraw', 'util', [SpecDrawConsts, SpecDrawStrings]],
		['specdraw', 'view', [
			AboutDialogView, DrawCanvasScrap, LayersView, PaletteView, PropertiesView, ToolboxView, WelcomeDialogView
		]],
		['specdraw', 'coordinator', 'interfaces', ISpecDrawCoordinator]
	];

	ISpecDrawCoordinator is coord;
	SuitApp is attachedApp: ();
	local SignalBag is bag: ();
	local Int is dropCursorId: -1;

	replace Function is init(ISpecDrawCoordinator is coord){
		:coord: coord;
	}

	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
		bag:track(slot: 'title', emitter: coord:windowTitle(), collector: coord:windowTitle():collect(onEmit: attachedApp:setTitle));
		bag:track(slot: 'theme', emitter: coord:themePreset(), collector: coord:themePreset():collect(
			onEmit: local Function(ThemePreset is preset){
				attachedApp:setTheme(theme: Theme:forPreset(preset: preset));
			}
		));
	}

	replace Function is onDestroy(){
		bag:clear();
		clearDropCursor();
	}

	replace Function of Array of ISuitDialog is dialogs(){
		return Array([
			WelcomeDialogView(coord: coord:welcome()) as ISuitDialog,
			AboutDialogView(coord: coord:about()) as ISuitDialog,
			FileDialog(
				open: coord:fileDialog():getOpen(),
				saveMode: coord:fileDialog():getSaveMode(),
				dialogTitle: coord:fileDialog():getTitle(),
				suggestedName: coord:fileDialog():getSuggestedName(),
				filters: Array(['*.sdraw', '*.svg', '*.json']),
				defaultExt: '.sdraw',
				onSelect: coord:fileDialog():onSelected,
				onCancel: coord:fileDialog():cancel
			) as ISuitDialog
		]);
	}

	replace Function of Node is onCreate(){
		local MenuBar is topBar: (menus: coord:topMenuBarMenus(), useOsMenuBar: true, drawChrome: true);
		attachedApp:setTheme(theme: Theme:forPreset(preset: coord:themePreset():current()));
		attachedApp:setMenuBar(menuBar: topBar);

		local Array of Node is docks: buildSidebarDocks(coord: coord);
		local Node is leftRegion: docks:get(index: 0);
		local Node is rightRegion: docks:get(index: 1);

		local Node is centerRegion: buildCenterRegion(coord: coord);

		local Node is workspace: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					child: leftRegion,
					sizePt: SpecDrawConsts:LEFT_PANEL_WIDTH_PT,
					minSizePt: SpecDrawConsts:PANEL_MIN_WIDTH_PT,
					maxSizePt: SpecDrawConsts:PANEL_MAX_WIDTH_PT,
					flex: false
				),
				GridFlexPanel(
					child: centerRegion,
					minSizePt: 260.0,
					flex: true
				),
				GridFlexPanel(
					child: rightRegion,
					sizePt: SpecDrawConsts:RIGHT_PANEL_WIDTH_PT,
					minSizePt: SpecDrawConsts:PANEL_MIN_WIDTH_PT,
					maxSizePt: SpecDrawConsts:PANEL_MAX_WIDTH_PT,
					flex: false
				)
			])
		);

		local Node is bottomBar: Bar(
			leftText: coord:statusText(),
			drawTopBorder: true,
			drawBottomBorder: false,
			centerWidgets: Array([
				Slider(
					minVal: coord:zoomMinPercent(),
					maxVal: coord:zoomMaxPercent(),
					step: 1.0,
					widthPt: 130.0,
					value: coord:zoomPercent(),
					onChange: coord:setZoomPercent,
					tooltip: 'Canvas zoom (%)'
				),
				NumberInput(
					value: coord:zoomPercent(),
					minVal: coord:zoomMinPercent(),
					maxVal: coord:zoomMaxPercent(),
					step: 5.0,
					decimals: 0,
					suffix: '%',
					minWidthPt: 76.0,
					onChange: coord:setZoomPercent,
					tooltip: 'Type zoom percentage'
				),
				Button(
					label: SpecDrawStrings:BTN_FIT,
					compact: true,
					onClick: coord:zoomToFit,
					tooltip: 'Zoom to fit page'
				)
			]),
			rightWidgets: Array([
				Label(text: coord:docSummaryText(), muted: true)
			])
		);

		return Column(
			flexFlags: Array([false, true, false]),
			children: Array([
				topBar,
				workspace,
				bottomBar
			])
		);
	}

	local Function of Node is buildCenterRegion(ISpecDrawCoordinator is coord){
		local DrawCanvasScrap is canvasScrap: (coord: coord:canvas());
		local ScrollView is canvasScroll: (
			horizontal: true,
			compact: true,
			child: canvasScrap
		);
		canvasScrap:onPanScrollAdjust: local Function(Int is dx, Int is dy){
			canvasScroll:shiftScrollOffset(dx: dx, dy: dy);
		};
		return TabContainer(
			titlesEmitter: coord:tabTitles(),
			selectedIndex: coord:activeTabIndex(),
			closable: true,
			onTabChange: coord:selectTab,
			onCloseTab: coord:closeTab,
			pages: Array([
				canvasScroll as Node
			])
		);
	}

	local Function of Array of Node is buildSidebarDocks(ISpecDrawCoordinator is coord){
		local TabToolbarGroup is tbGroup: (
			onLayoutChange: local Function(String is layoutJson){
				coord:saveToolbarLayout(layoutJson: layoutJson);
			}
		);
		local TabToolbarContainer is leftTopDock: (containerId: 'left_top');
		local TabToolbarContainer is leftBottomDock: (containerId: 'left_bottom');
		local TabToolbarContainer is rightTopDock: (containerId: 'right_top');
		local TabToolbarContainer is rightBottomDock: (containerId: 'right_bottom');
		tbGroup:registerContainer(container: leftTopDock);
		tbGroup:registerContainer(container: leftBottomDock);
		tbGroup:registerContainer(container: rightTopDock);
		tbGroup:registerContainer(container: rightBottomDock);

		tbGroup:registerToolbar(toolbar: TabToolbar(
			id: 'toolbox',
			title: SpecDrawStrings:PANEL_TOOLBOX,
			content: ToolboxView():build(coord: coord:toolbox()),
			defaultContainerId: 'left_top'
		));
		tbGroup:registerToolbar(toolbar: TabToolbar(
			id: 'layers',
			title: SpecDrawStrings:PANEL_LAYERS,
			content: LayersView():build(coord: coord:layers(), bag: bag),
			defaultContainerId: 'left_bottom'
		));
		tbGroup:registerToolbar(toolbar: TabToolbar(
			id: 'properties',
			title: SpecDrawStrings:PANEL_PROPERTIES,
			content: PropertiesView():build(coord: coord:properties()),
			defaultContainerId: 'right_top'
		));
		tbGroup:registerToolbar(toolbar: TabToolbar(
			id: 'palette',
			title: SpecDrawStrings:PANEL_PALETTE,
			content: PaletteView():build(
				coord: coord:palette(),
				onDragStart: onSwatchDragStart,
				onDragEnd: onSwatchDragEnd
			),
			defaultContainerId: 'right_bottom'
		));
		tbGroup:applyLayoutJson(jsonStr: coord:toolbarLayout());

		local Node is leftRegion: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					minSizePt: SpecDrawConsts:SUB_PANEL_MIN_HEIGHT_PT,
					flex: true,
					visible: leftTopDock:visibleSignal,
					child: leftTopDock
				),
				GridFlexPanel(
					minSizePt: SpecDrawConsts:SUB_PANEL_MIN_HEIGHT_PT,
					flex: true,
					visible: leftBottomDock:visibleSignal,
					child: leftBottomDock
				)
			])
		);
		local Node is rightRegion: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					minSizePt: SpecDrawConsts:SUB_PANEL_MIN_HEIGHT_PT,
					flex: true,
					visible: rightTopDock:visibleSignal,
					child: rightTopDock
				),
				GridFlexPanel(
					minSizePt: SpecDrawConsts:SUB_PANEL_MIN_HEIGHT_PT,
					flex: true,
					visible: rightBottomDock:visibleSignal,
					child: rightBottomDock
				)
			])
		);
		return Array([leftRegion, rightRegion]);
	}

	local Function is onSwatchDragStart(String is payload){
		clearDropCursor();
		local Int is col: ColorPalette:decodePayload(payload: payload, fallback: 0);
		local Int is alpha: (col >> 24) & 255;
		local String is dropPath: 'M12 2 C10 6, 4.5 11.2, 4.5 15.5 C4.5 19.7, 7.8 22.2, 12 22.2 C16.2 22.2, 19.5 19.7, 19.5 15.5 C19.5 11.2, 14 6, 12 2 Z';
		local String is shineSvg: '<path d="M9.3 11.8 C7.9 13.6, 7.6 15.6, 8.3 17.4" fill="none" stroke="#FFFFFF" stroke-opacity="0.75" stroke-width="1.7" stroke-linecap="round"/><circle cx="9.6" cy="19.1" r="0.9" fill="#FFFFFF" fill-opacity="0.65"/>';
		local String is svgSrc: if({ alpha == 0 }, {
			"<svg viewBox=\"0 0 24 24\"><path d=\"{{dropPath}}\" fill=\"#FFFFFF\" stroke=\"#18181E\" stroke-width=\"1.4\" stroke-linejoin=\"round\"/><line x1=\"8\" y1=\"12\" x2=\"16\" y2=\"19\" stroke=\"#D32F2F\" stroke-width=\"1.8\" stroke-linecap=\"round\"/>{{shineSvg}}</svg>"
		}, {
			local String is hex: rgbHex(argb: col);
			"<svg viewBox=\"0 0 24 24\"><path d=\"{{dropPath}}\" fill=\"#{{hex}}\" stroke=\"#18181E\" stroke-width=\"1.4\" stroke-linejoin=\"round\"/>{{shineSvg}}</svg>"
		});
		local SvgCursor is cur: (
			asset: SvgAsset(svgSrc: svgSrc),
			sizePx: 26,
			hotX: 13,
			hotY: 2
		);
		dropCursorId: attachedApp:registerCursor(cursor: cur as ICursor);
		attachedApp:setCursorOverride(cursorId: dropCursorId);
	}

	local Function is onSwatchDragEnd(String is _payload){
		clearDropCursor();
	}

	local Function is clearDropCursor(){
		attachedApp:clearCursorOverride();
		if { dropCursorId >= 100 } then {
			attachedApp:unregisterCursor(id: dropCursorId);
			dropCursorId: -1;
		}
	}

	local Function of String is rgbHex(Int is argb){
		local String is d: '0123456789ABCDEF';
		local Int is n5: (argb >> 20) & 15;
		local Int is n4: (argb >> 16) & 15;
		local Int is n3: (argb >> 12) & 15;
		local Int is n2: (argb >> 8) & 15;
		local Int is n1: (argb >> 4) & 15;
		local Int is n0: argb & 15;
		return d:charAt(index: n5) . d:charAt(index: n4) .
			d:charAt(index: n3) . d:charAt(index: n2) .
			d:charAt(index: n1) . d:charAt(index: n0);
	}
}
