#! Package suitshowcase:view
#! Main Suit Showcase shell view: MenuBar, resizable sidebar, lazy NavStack, status bar, and About dialog.

Class of SuitView is ShowcaseView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', [ISuitDialog, Material, MaterialBackground, MaterialEdge, MaterialLayer, SuitApp, Theme]],
		['base', 'stitch', SuitView],
		['base', 'scrap', [Dialog, MenuEntry, MenuEntryKind]],
		['base', 'wardrobe', AboutDialog],
		['base', 'fabric', [Color, DrawContext, LinearFill, ThemePreset]],
		['suitshowcase', 'util', [ShowcaseNumerics, ShowcaseRoute, ShowcaseStrings, ShowcaseIcons]],
		['suitshowcase', 'coordinator', 'interfaces', IShowcaseCoordinator],
		['suitshowcase', 'view', [
			IntroView, ThemeBuilderView, MaterialPlaygroundView, FillsFxView,
			ColorsView, DateTimeView, SurfaceView, InputsView, ProgressView,
			BarsView, OverlaysView, CollectionsView, TreeViewPage,
			FileTreeViewPage, CodeEditorPage, InteractionView, IconsView,
			VulkanView
		]]
	];

	IShowcaseCoordinator is coord;
	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	local SuitApp is attachedApp: ();
	local SignalBag is bag: ();
	local Dialog is aboutDlg: ();
	local MenuBar is topBar: ();
	local ScrollView is sidebarScroll: ();
	local GridFlexH is midSplit: ();
	local Row is bottomBar: ();
	local Label is bottomStatusLabel: ();
	local MenuContext is ctxMenu: ();
	local Node is rootNode: ();

	replace Function is init(IShowcaseCoordinator is coord, Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT)){
		:coord: coord;
		:theme: theme;
		aboutDlg: AboutDialog(open: coord:about():isOpen(), theme: theme);
	}

	replace Function of Array of ISuitDialog is dialogs(){
		return Array([aboutDlg as ISuitDialog]);
	}

	local Function is handleBeforeRenderUi(Int is w, Int is h, Float is _scale){
		ctxMenu:viewportW: w;
		ctxMenu:viewportH: h;
		bottomStatusLabel:setText(next: coord:formatBottomStatus(renderUs: attachedApp:lastUiRenderUs(), gen: attachedApp:lastUiGen()));
	}

	local Function is drawShellChrome(DrawContext is ctx, Int is w, Int is _h, Float is scale){
		theme:panel:render(ctx: ctx, x: 0, y: 0, w: w, h: topBar:bounds:height, scaleFactor: scale);
		theme:groove:render(ctx: ctx, x: 0, y: topBar:bounds:height - 1, w: w, h: 2, scaleFactor: scale);
		theme:panel:render(ctx: ctx, x: 0, y: midSplit:bounds:y, w: sidebarScroll:bounds:width, h: midSplit:bounds:height, scaleFactor: scale);
		theme:panel:render(ctx: ctx, x: 0, y: bottomBar:bounds:y, w: w, h: bottomBar:bounds:height, scaleFactor: scale);
		theme:groove:render(ctx: ctx, x: 0, y: bottomBar:bounds:y, w: w, h: 2, scaleFactor: scale);
	}

	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
		app:setTheme(theme: theme);
		app:onBeforeRenderUi: handleBeforeRenderUi;
		app:onAfterArrangeUi: drawShellChrome;
		bag:track(slot: 'redraw', emitter: coord:redrawRevision(), collector: coord:redrawRevision():collect(
			onEmit: local Function(Int is _rev){
				attachedApp:requestUiRedraw();
			}
		));
	}

	replace Function is onDestroy(){
		bag:clear();
		attachedApp:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){};
		attachedApp:onAfterArrangeUi: local Function(DrawContext is _ctx, Int is _w, Int is _h, Float is _scale){};
		rootNode:dispose();
	}

	held Function of NavStack is buildContentNav(IShowcaseCoordinator is coord, Theme is theme, Material is playgroundMat, SignalBag is bag: ()){
		NavStack(
			route: coord:routeEmitter(),
			routes: Array([
				NavRoute(name: ShowcaseRoute:INTRO:key(), builder: local Function of Node(){ return IntroView:build(); }),
				NavRoute(name: ShowcaseRoute:THEME:key(), builder: local Function of Node(){ return ThemeBuilderView:build(coord: coord:themeBuilder(), theme: theme); }),
				NavRoute(name: ShowcaseRoute:PLAYGROUND:key(), builder: local Function of Node(){
					return MaterialPlaygroundView:build(vm: coord, theme: theme, playgroundMat: playgroundMat);
				}),
				NavRoute(name: ShowcaseRoute:FILLS:key(), builder: local Function of Node(){ return FillsFxView:build(); }),
				NavRoute(name: ShowcaseRoute:COLORS:key(), builder: local Function of Node(){ return ColorsView:build(coord: coord:colors(), bag: bag); }),
				NavRoute(name: ShowcaseRoute:DATETIME:key(), builder: local Function of Node(){ return DateTimeView:build(coord: coord:dateTime()); }),
				NavRoute(name: ShowcaseRoute:SURFACE:key(), builder: local Function of Node(){ return SurfaceView:build(coord: coord:surface()); }),
				NavRoute(name: ShowcaseRoute:INPUTS:key(), builder: local Function of Node(){ return InputsView:build(coord: coord:inputs()); }),
				NavRoute(name: ShowcaseRoute:PROGRESS:key(), builder: local Function of Node(){ return ProgressView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:BARS:key(), builder: local Function of Node(){ return BarsView:build(coord: coord:bars()); }),
				NavRoute(name: ShowcaseRoute:OVERLAYS:key(), builder: local Function of Node(){ return OverlaysView:build(coord: coord:overlays()); }),
				NavRoute(name: ShowcaseRoute:COLLECTIONS:key(), builder: local Function of Node(){ return CollectionsView:build(coord: coord:collections()); }),
				NavRoute(name: ShowcaseRoute:TREE:key(), builder: local Function of Node(){ return TreeViewPage:build(coord: coord:tree()); }),
				NavRoute(name: ShowcaseRoute:FILETREE:key(), builder: local Function of Node(){ return FileTreeViewPage:build(coord: coord:fileTree()); }),
				NavRoute(name: ShowcaseRoute:CODE:key(), builder: local Function of Node(){ return CodeEditorPage:build(vm: coord, theme: theme); }),
				NavRoute(name: ShowcaseRoute:INTERACTION:key(), builder: local Function of Node(){ return InteractionView:build(coord: coord:interaction()); }),
				NavRoute(name: ShowcaseRoute:ICONS:key(), builder: local Function of Node(){ return IconsView:build(vm: coord, theme: theme); }),
				NavRoute(name: ShowcaseRoute:VULKAN:key(), builder: local Function of Node(){ return VulkanView:build(coord: coord:vulkan()); })
			])
		)
	}

	local held Function of MenuBar is buildTopBar(IShowcaseCoordinator is coord, Dialog is aboutDlg, Theme is theme){
		local MenuEntry is lightThemeItem: (
			label: ShowcaseStrings:THEME_LIGHT,
			kind: MenuEntryKind:RADIO,
			checked: true,
			shortcut: ShowcaseStrings:THEME_LIGHT_SHORTCUT,
			onSelect: local Function(){
				coord:selectLightTheme();
				aboutDlg:applyTheme(theme: theme);
			}
		);
		local MenuEntry is darkThemeItem: (
			label: ShowcaseStrings:THEME_DARK,
			kind: MenuEntryKind:RADIO,
			checked: false,
			shortcut: ShowcaseStrings:THEME_DARK_SHORTCUT,
			onSelect: local Function(){
				coord:selectDarkTheme();
				aboutDlg:applyTheme(theme: theme);
			}
		);
		local MenuEntry is keyHintsItem: (label: ShowcaseStrings:MENU_KEY_HINTS, kind: MenuEntryKind:TOGGLE, checked: false);
		local MenuEntry is aboutMenuItem: (
			label: ShowcaseStrings:MENU_ABOUT,
			shortcut: ShowcaseStrings:MENU_ABOUT_SHORTCUT,
			onSelect: coord:about():requestOpen
		);
		local MenuBar is topBar: (menus: Array([
			MenuEntry(label: ShowcaseStrings:MENU_VIEW, shortcut: ShowcaseStrings:MENU_VIEW_SHORTCUT, children: Array([
				MenuEntry(label: ShowcaseStrings:MENU_THEME, children: Array([lightThemeItem, darkThemeItem])),
				keyHintsItem
			])),
			MenuEntry(label: ShowcaseStrings:MENU_HELP, shortcut: ShowcaseStrings:MENU_HELP_SHORTCUT, children: Array([aboutMenuItem]))
		]));
		local MenuBar is barRef: topBar;
		local MenuEntry is hintsRef: keyHintsItem;
		keyHintsItem:onSelect: local Function(){
			barRef:setShowTopShortcutBadges(next: hintsRef:checked);
			coord:requestRedraw();
		};
		return topBar;
	}

	replace Function of Node is onCreate(){
		local Material is playgroundMat: (
			name: 'playground',
			background: MaterialBackground(fill: LinearFill(
				colorA: Color(r: 52, g: 92, b: 168),
				colorB: Color(r: 120, g: 185, b: 245)
			)),
			edge: MaterialEdge(thicknessPt: 1.5, cornerRadiusPt: 8.0),
			layer: MaterialLayer(shadowBlurPt: 8.0, shadowOffsetYPt: 3.0)
		);

		topBar: ShowcaseView:buildTopBar(coord: coord, aboutDlg: aboutDlg, theme: theme);

		local SectionV is navSection: (
			segmented: true,
			options: ShowcaseRoute:titles(),
			selectedIndex: 0,
			onSelect: coord:selectRouteByIndex
		);
		navSection:setPaddingPt(all: ShowcaseNumerics:SIDEBAR_PAD_PT);
		sidebarScroll: ScrollView(child: navSection, showEndCaps: true, showJumpButtons: true);

		local NavStack is contentNav: ShowcaseView:buildContentNav(coord: coord, theme: theme, playgroundMat: playgroundMat, bag: bag);

		bottomStatusLabel: Label(text: ShowcaseStrings:INITIAL_BOTTOM_STATUS, sizeMultiplier: ShowcaseNumerics:STATUS_FONT_MULT, muted: true);
		bottomBar: Row(
			flexFlags: Array([true]),
			children: Array([bottomStatusLabel])
		);
		bottomBar:setPaddingPt(
			top: ShowcaseNumerics:STATUS_BAR_PAD_Y_PT,
			right: ShowcaseNumerics:STATUS_BAR_PAD_X_PT,
			bottom: ShowcaseNumerics:STATUS_BAR_PAD_Y_PT,
			left: ShowcaseNumerics:STATUS_BAR_PAD_X_PT
		);

		midSplit: GridFlexH(
			panels: Array([
				GridFlexPanel(
					child: sidebarScroll,
					sizePt: ShowcaseNumerics:SIDEBAR_WIDTH_PT,
					minSizePt: ShowcaseNumerics:SIDEBAR_MIN_WIDTH_PT,
					maxSizePt: ShowcaseNumerics:SIDEBAR_MAX_WIDTH_PT,
					flex: false
				),
				GridFlexPanel(child: contentNav, minSizePt: ShowcaseNumerics:CONTENT_MIN_WIDTH_PT, flex: true)
			]),
			spacingPt: ShowcaseNumerics:SPLIT_SPACING_PT,
			movable: true
		);

		local Tooltip is tipOverlay: ();
		ctxMenu: MenuContext();
		ctxMenu:registerShared();
		local Column is root: (
			flexFlags: Array([false, true, false, false, false]),
			children: Array([topBar, midSplit, bottomBar, tipOverlay, ctxMenu])
		);
		tipOverlay:setTarget(root: root);
		root:applyTheme(theme: theme);
		attachedApp:setMenuBar(menuBar: topBar);
		rootNode: root;
		return root;
	}

	held Function of SuitApp is build(IShowcaseCoordinator is coord, Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT)){
		local SuitApp is app: (
			title: ShowcaseStrings:APP_TITLE,
			minWidth: ShowcaseNumerics:WINDOW_MIN_WIDTH_PX,
			minHeight: ShowcaseNumerics:WINDOW_MIN_HEIGHT_PX,
			useVulkan: false,
			iconSvg: ShowcaseIcons:APP_ICON_SVG
		);
		app:setRootView(view: ShowcaseView(coord: coord, theme: theme));
		return app;
	}
}
