#! Package suitshowcase:view
#! Main Suit Showcase shell view: MenuBar, resizable sidebar, lazy NavStack, status bar, and About dialog.

Class of SuitView is ShowcaseView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'stitch', SuitView],
		['base', 'scrap', [Dialog, MenuEntry, MenuEntryKind]],
		['base', 'fabric', [ThemePreset, DrawContext]],
		['suitshowcase', 'util', [ShowcaseNumerics, ShowcaseRoute, ShowcaseStrings, ShowcaseIcons]],
		['suitshowcase', 'coordinator', 'interfaces', IShowcaseCoordinator],
		['suitshowcase', 'view', [IntroView, ThemeBuilderView, MaterialPlaygroundView, FillsFxView, ColorsView, DateTimeView, SurfaceView, InputsView, ProgressView, BarsView, OverlaysView, CollectionsView, TreeViewPage, FileTreeViewPage, CodeEditorPage, InteractionView, IconsView, VulkanView, AboutDialogView]]
	];

	held Function of NavStack is buildContentNav(IShowcaseCoordinator is coord){
		NavStack(
			route: coord:routeEmitter(),
			routes: Array([
				NavRoute(name: ShowcaseRoute:INTRO:key(), builder: local Function of Node(){ return IntroView:build(); }),
				NavRoute(name: ShowcaseRoute:THEME:key(), builder: local Function of Node(){ return ThemeBuilderView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:PLAYGROUND:key(), builder: local Function of Node(){ return MaterialPlaygroundView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:FILLS:key(), builder: local Function of Node(){ return FillsFxView:build(); }),
				NavRoute(name: ShowcaseRoute:COLORS:key(), builder: local Function of Node(){ return ColorsView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:DATETIME:key(), builder: local Function of Node(){ return DateTimeView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:SURFACE:key(), builder: local Function of Node(){ return SurfaceView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:INPUTS:key(), builder: local Function of Node(){ return InputsView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:PROGRESS:key(), builder: local Function of Node(){ return ProgressView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:BARS:key(), builder: local Function of Node(){ return BarsView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:OVERLAYS:key(), builder: local Function of Node(){ return OverlaysView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:COLLECTIONS:key(), builder: local Function of Node(){ return CollectionsView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:TREE:key(), builder: local Function of Node(){ return TreeViewPage:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:FILETREE:key(), builder: local Function of Node(){ return FileTreeViewPage:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:CODE:key(), builder: local Function of Node(){ return CodeEditorPage:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:INTERACTION:key(), builder: local Function of Node(){ return InteractionView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:ICONS:key(), builder: local Function of Node(){ return IconsView:build(vm: coord); }),
				NavRoute(name: ShowcaseRoute:VULKAN:key(), builder: local Function of Node(){ return VulkanView:build(vm: coord); })
			])
		)
	}

	local held Function of MenuBar is buildTopBar(IShowcaseCoordinator is coord, Dialog is aboutDlg, Theme is theme){
		local MenuEntry is lightThemeItem: (
			label: ShowcaseStrings:THEME_LIGHT,
			kind: MenuEntryKind:RADIO,
			checked: true,
			shortcut: ShowcaseStrings:THEME_LIGHT_SHORTCUT
		);
		local MenuEntry is darkThemeItem: (
			label: ShowcaseStrings:THEME_DARK,
			kind: MenuEntryKind:RADIO,
			checked: false,
			shortcut: ShowcaseStrings:THEME_DARK_SHORTCUT
		);
		lightThemeItem:onSelect: {
			coord:applyThemePreset(preset: ThemePreset:LIGHT);
			aboutDlg:applyTheme(theme: theme);
		};
		darkThemeItem:onSelect: {
			coord:applyThemePreset(preset: ThemePreset:DARK);
			aboutDlg:applyTheme(theme: theme);
		};
		local MenuEntry is keyHintsItem: (label: ShowcaseStrings:MENU_KEY_HINTS, kind: MenuEntryKind:TOGGLE, checked: false);
		local MenuEntry is aboutMenuItem: (
			label: ShowcaseStrings:MENU_ABOUT,
			shortcut: ShowcaseStrings:MENU_ABOUT_SHORTCUT,
			onSelect: { coord:about():requestOpen(); }
		);
		local MenuBar is topBar: (menus: Array([
			MenuEntry(label: ShowcaseStrings:MENU_VIEW, shortcut: ShowcaseStrings:MENU_VIEW_SHORTCUT, children: Array([
				MenuEntry(label: ShowcaseStrings:MENU_THEME, children: Array([lightThemeItem, darkThemeItem])),
				keyHintsItem
			])),
			MenuEntry(label: ShowcaseStrings:MENU_HELP, shortcut: ShowcaseStrings:MENU_HELP_SHORTCUT, children: Array([aboutMenuItem]))
		]));
		keyHintsItem:onSelect: {
			topBar:setShowTopShortcutBadges(next: keyHintsItem:checked);
			coord:requestRedraw();
		};
		return topBar;
	}

	held Function of SuitApp is build(IShowcaseCoordinator is coord){
		local Theme is theme: coord:getTheme();
		local SuitApp is app: (
			title: ShowcaseStrings:APP_TITLE,
			minWidth: ShowcaseNumerics:WINDOW_MIN_WIDTH_PX,
			minHeight: ShowcaseNumerics:WINDOW_MIN_HEIGHT_PX,
			useVulkan: false,
			iconSvg: ShowcaseIcons:APP_ICON_SVG
		);
		local SignalBag is bag: ();
		bag:track(slot: 'redraw', emitter: coord:redrawRevision(), collector: coord:redrawRevision():collect(
			onEmit: local Function(Int is _rev){
				app:requestUiRedraw();
			}
		));
		app:onCloseRequest: local Function of Boolean(){
			bag:clear();
			return true;
		};

		local Dialog is aboutDlg: AboutDialogView:build(coord: coord:about(), theme: theme);
		app:addDialog(dlg: aboutDlg);

		# Top menu bar: View -> Theme -> [Light, Dark], Menu Bar Key Hints; Help -> About
		local MenuBar is topBar: ShowcaseView:buildTopBar(coord: coord, aboutDlg: aboutDlg, theme: theme);

		# Left segmented scrollable sidebar driven by ShowcaseRoute enum
		local SectionV is navSection: (
			segmented: true,
			options: ShowcaseRoute:titles(),
			selectedIndex: 0,
			onSelect: local Function(Int is next){
				coord:selectRouteByIndex(idx: next);
			}
		);
		navSection:setPaddingPt(all: ShowcaseNumerics:SIDEBAR_PAD_PT);
		local ScrollView is sidebarScroll: (child: navSection, showEndCaps: true, showJumpButtons: true);

		local NavStack is contentNav: ShowcaseView:buildContentNav(coord: coord);

		# Bottom status bar
		local Label is bottomStatusLabel: (text: ShowcaseStrings:INITIAL_BOTTOM_STATUS, sizeMultiplier: ShowcaseNumerics:STATUS_FONT_MULT, muted: true);
		local Row is bottomBar: (
			flexFlags: Array([true]),
			children: Array([bottomStatusLabel])
		);
		bottomBar:setPaddingPt(
			top: ShowcaseNumerics:STATUS_BAR_PAD_Y_PT,
			right: ShowcaseNumerics:STATUS_BAR_PAD_X_PT,
			bottom: ShowcaseNumerics:STATUS_BAR_PAD_Y_PT,
			left: ShowcaseNumerics:STATUS_BAR_PAD_X_PT
		);

		local GridFlexH is midSplit: (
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
		local MenuContext is ctxMenu: ();
		ctxMenu:registerShared();
		local Column is root: (
			flexFlags: Array([false, true, false, false, false]),
			children: Array([topBar, midSplit, bottomBar, tipOverlay, ctxMenu])
		);
		tipOverlay:setTarget(root: root);
		root:applyTheme(theme: theme);
		app:setRoot(root: root);
		app:setTheme(theme: theme);
		app:setMenuBar(menuBar: topBar);

		app:onBeforeRenderUi: local Function(Int is w, Int is h, Float is _scale){
			ctxMenu:viewportW: w;
			ctxMenu:viewportH: h;
			bottomStatusLabel:setText(next: coord:formatBottomStatus(renderUs: app:lastUiRenderUs(), gen: app:lastUiGen()));
		};

		app:onAfterArrangeUi: local Function(DrawContext is ctx, Int is w, Int is _h, Float is scale){
			theme:panel:render(ctx: ctx, x: 0, y: 0, w: w, h: topBar:bounds:height, scaleFactor: scale);
			theme:groove:render(ctx: ctx, x: 0, y: topBar:bounds:height - 1, w: w, h: 2, scaleFactor: scale);
			theme:panel:render(ctx: ctx, x: 0, y: midSplit:bounds:y, w: sidebarScroll:bounds:width, h: midSplit:bounds:height, scaleFactor: scale);
			theme:panel:render(ctx: ctx, x: 0, y: bottomBar:bounds:y, w: w, h: bottomBar:bounds:height, scaleFactor: scale);
			theme:groove:render(ctx: ctx, x: 0, y: bottomBar:bounds:y, w: w, h: 2, scaleFactor: scale);
		};

		return app;
	}
}
