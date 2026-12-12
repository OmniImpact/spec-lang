#! Package specdraw:view
#! Pure declarative CIMV root view for the SpecDraw main window.

## Root [SuitView] hoisting [ISpecDrawCoordinator].
Class of SuitView is SpecDrawView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [ISuitDialog, SuitApp, Theme]],
		['base', 'suit', 'layout', [Column, GridFlexH, GridFlexPanel, GridFlexV, Node]],
		['base', 'stitch', [Bar, Button, Label, MenuBar, NumberInput, ScrollView, Slider, SuitView, TabContainer]],
		['base', 'wardrobe', 'file', FileDialog],
		['specdraw', 'util', [SpecDrawConsts, SpecDrawStrings]],
		['specdraw', 'view', [
			AboutDialogView, DrawCanvasScrap, LayersView, PaletteView, PropertiesView, ToolboxView, WelcomeDialogView
		]],
		['specdraw', 'coordinator', 'interfaces', ISpecDrawCoordinator]
	];

	ISpecDrawCoordinator is coord;
	SuitApp is attachedApp: ();
	local SignalBag is bag: ();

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

		local Node is leftRegion: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					minSizePt: SpecDrawConsts:SUB_PANEL_MIN_HEIGHT_PT,
					flex: true,
					child: ToolboxView():build(coord: coord:toolbox())
				),
				GridFlexPanel(
					minSizePt: SpecDrawConsts:SUB_PANEL_MIN_HEIGHT_PT,
					flex: true,
					child: LayersView():build(coord: coord:layers(), bag: bag)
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
					child: PropertiesView():build(coord: coord:properties())
				),
				GridFlexPanel(
					minSizePt: SpecDrawConsts:SUB_PANEL_MIN_HEIGHT_PT,
					flex: true,
					child: PaletteView():build(coord: coord:palette())
				)
			])
		);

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
}
