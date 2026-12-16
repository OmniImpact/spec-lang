#! Package specwidgets:view
#! Pure declarative CIMV root view for the Spectacular Widgets editor.

## Root [SuitView] hoisting [ISpecWidgetsCoordinator] for the editor window.
Class of SuitView is SpecWidgetsView{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [ISuitDialog, SuitApp, Theme]],
		['base', 'suit', 'layout', [Column, GridFlexH, GridFlexPanel, Node, ZStack]],
		['base', 'stitch', [Bar, Button, Label, MenuBar, MenuContext, ScrollView, SuitView]],
		['base', 'wardrobe', 'file', FileDialog],
		['specwidgets', 'util', [SpecWidgetsConsts, SpecWidgetsStrings]],
		['specwidgets', 'view', [AboutDialogView, InspectorView, LeftPanelView, WelcomeView, WidgetCanvasScrap]],
		['specwidgets', 'coordinator', 'interfaces', ISpecWidgetsCoordinator]
	];

	ISpecWidgetsCoordinator is coord;
	SuitApp is attachedApp: ();
	local SignalBag is bag: ();

	replace Function is init(ISpecWidgetsCoordinator is coord){
		:coord: coord;
	}

	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
		bag:track(slot: 'title', emitter: coord:windowTitle(), collector: coord:windowTitle():collect(onEmit: attachedApp:setTitle));
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	replace Function of Array of ISuitDialog is dialogs(){
		return Array([
			AboutDialogView(coord: coord:about()) as ISuitDialog,
			FileDialog(
				open: coord:fileDialog():getOpen(),
				saveMode: coord:fileDialog():getSaveMode(),
				dialogTitle: coord:fileDialog():getTitle(),
				suggestedName: coord:fileDialog():getSuggestedName(),
				filters: Array(['*.json']),
				defaultExt: '.json',
				onSelect: coord:fileDialog():onSelected,
				onCancel: coord:fileDialog():cancel
			) as ISuitDialog
		]);
	}

	replace Function of Node is onCreate(){
		local MenuBar is topBar: (menus: coord:topMenuBarMenus(), useOsMenuBar: true, drawChrome: true);
		local MenuContext is ctxMenu: ();
		ctxMenu:registerShared();
		attachedApp:setTheme(theme: Theme:forPreset(preset: ThemePreset:DARK));
		attachedApp:setMenuBar(menuBar: topBar);
		attachedApp:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _s){
			coord:pollRunState();
		};

		local WidgetCanvasScrap is canvasScrap: (coord: coord:canvas());
		local ScrollView is canvasScroll: (
			horizontal: true,
			compact: true,
			child: canvasScrap
		);
		canvasScrap:onPanScrollAdjust: local Function(Int is dx, Int is dy){
			canvasScroll:shiftScrollOffset(dx: dx, dy: dy);
		};

		local Node is editorArea: Column(
			visible: coord:isEditorVisible(),
			flexFlags: Array([true, false]),
			children: Array([
				GridFlexH(
					spacingPt: 4.0,
					movable: true,
					panels: Array([
						GridFlexPanel(
							child: LeftPanelView:build(coord: coord:itemList()),
							sizePt: SpecWidgetsConsts:LEFT_PANEL_WIDTH_PT,
							minSizePt: 160.0,
							maxSizePt: 340.0,
							flex: false
						),
						GridFlexPanel(
							child: canvasScroll,
							minSizePt: 260.0,
							flex: true
						),
						GridFlexPanel(
							child: InspectorView():build(coord: coord:inspector()),
							sizePt: SpecWidgetsConsts:RIGHT_PANEL_WIDTH_PT,
							minSizePt: 260.0,
							maxSizePt: 480.0,
							flex: false
						)
					])
				),
				buildBottomBar()
			])
		);

		return Column(
			flexFlags: Array([false, true, false]),
			children: Array([
				topBar,
				ZStack(
					children: Array([
						WelcomeView():build(coord: coord:welcome()),
						editorArea
					])
				),
				ctxMenu
			])
		);
	}

	local Function of Node is buildBottomBar(){
		Bar(
			leftText: coord:statusText(),
			drawTopBorder: true,
			drawBottomBorder: false,
			centerWidgets: Array([
				Button(
					label: coord:runButtonLabel(),
					compact: true,
					onClick: coord:toggleRun
				)
			]),
			rightWidgets: Array([
				Button(label: SpecWidgetsStrings:BTN_ZOOM_OUT, compact: true, onClick: coord:canvas():zoomOut),
				Label(text: coord:canvas():zoomLabel()),
				Button(label: SpecWidgetsStrings:BTN_ZOOM_IN, compact: true, onClick: coord:canvas():zoomIn)
			])
		)
	}
}
