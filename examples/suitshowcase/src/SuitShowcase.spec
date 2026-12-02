#! Package suitshowcase
#! Suit2 3-layer MVVM showcase shell: MenuBar, resizable left navigation sidebar,
#! lazy NavStack content area, 3D/HUD compositor layers, and live status/memory bar.

Class is SuitShowcase{
	replace [String] is namespace: ['suitshowcase'];

	replace [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'struct', Array],
		['base', 'suit', [SuitCanvas, InputEvent]],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'suit', 'layout', [Node, Rect, Constraints, Row, Column, NavRoute, NavStack, GridFlexPanel, GridFlexH]],
		['base', 'scrap', [Label, ScrollView, MenuBar, MenuContext, MenuEntry, MenuEntryKind, SectionV, Tooltip]],
		['base', 'fabric', [Color, ThemePreset, DrawContext]],
		['suitshowcase', 'util', [ShowcaseRoute, ShowcaseStrings, ShowcaseIcons]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel],
		['suitshowcase', 'view', [IntroView, ThemeBuilderView, MaterialPlaygroundView, FillsFxView, ColorsView, DateTimeView, SurfaceView, InputsView, ProgressView, BarsView, OverlaysView, CollectionsView, TreeViewPage, FileTreeViewPage, CodeEditorPage, InteractionView, IconsView, VulkanView, AboutDialogView]]
	];

	replace Function is init(){
		local Cli is cli: Cli():parseOrExit();
		local Int is durationMs: cli:getInt(name: 'duration-ms', default: 0);

		local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
		local SuitApp is app: SuitApp(
			title: ShowcaseStrings:APP_TITLE,
			minWidth: 720,
			minHeight: 480,
			useVulkan: false,
			iconSvg: ShowcaseIcons:APP_ICON_SVG
		);

		local ShowcaseViewModel is vm: ShowcaseViewModel(
			theme: theme,
			onRedraw: local Function(){
				app:requestUiRedraw();
			},
			onRouteSelect: local Function(ShowcaseRoute is _r){
				app:requestUiRedraw();
			}
		);

		local AboutDialogView is aboutDlg: AboutDialogView(theme: theme);
		app:addDialog(dlg: aboutDlg);

		# Top menu bar: View -> Theme -> [Light, Dark], Menu Bar Key Hints; Help -> About
		local MenuEntry is lightThemeItem: MenuEntry(label: ShowcaseStrings:THEME_LIGHT, kind: MenuEntryKind:RADIO, checked: true, shortcut: 'Ctrl+L');
		local MenuEntry is darkThemeItem: MenuEntry(label: ShowcaseStrings:THEME_DARK, kind: MenuEntryKind:RADIO, checked: false, shortcut: 'Ctrl+D');
		lightThemeItem:onSelect: local Function(){
			vm:applyThemePreset(preset: ThemePreset:LIGHT);
			aboutDlg:applyTheme(theme: theme);
		};
		darkThemeItem:onSelect: local Function(){
			vm:applyThemePreset(preset: ThemePreset:DARK);
			aboutDlg:applyTheme(theme: theme);
		};
		local MenuEntry is keyHintsItem: MenuEntry(label: 'Menu Bar Key Hints', kind: MenuEntryKind:TOGGLE, checked: false);
		local MenuEntry is aboutMenuItem: MenuEntry(label: 'About', shortcut: 'Ctrl+A');
		local MenuBar is topBar: MenuBar(menus: Array([
			MenuEntry(label: ShowcaseStrings:MENU_VIEW, shortcut: 'Alt+V', children: Array([
				MenuEntry(label: ShowcaseStrings:MENU_THEME, children: Array([lightThemeItem, darkThemeItem])),
				keyHintsItem
			])),
			MenuEntry(label: ShowcaseStrings:MENU_HELP, shortcut: 'Alt+H', children: Array([aboutMenuItem]))
		]));
		keyHintsItem:onSelect: local Function(){
			topBar:setShowTopShortcutBadges(next: keyHintsItem:checked);
			vm:requestRedraw();
		};

		# Left segmented scrollable sidebar driven by ShowcaseRoute enum
		local SectionV is navSection: SectionV(
			segmented: true,
			options: ShowcaseRoute:titles(),
			selectedIndex: 0
		);
		navSection:setPaddingPt(all: 8.0);
		local ScrollView is sidebarScroll: ScrollView(child: navSection, showEndCaps: true, showJumpButtons: true);

		# Lazy NavStack pages bound to ShowcaseViewModel
		local NavStack is contentNav: NavStack(
			route: vm:routeEmitter,
			routes: Array([
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:INTRO), builder: local Function of Node(){ return IntroView:build(); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:THEME), builder: local Function of Node(){ return ThemeBuilderView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:PLAYGROUND), builder: local Function of Node(){ return MaterialPlaygroundView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:FILLS), builder: local Function of Node(){ return FillsFxView:build(); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:COLORS), builder: local Function of Node(){ return ColorsView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:DATETIME), builder: local Function of Node(){ return DateTimeView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:SURFACE), builder: local Function of Node(){ return SurfaceView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:INPUTS), builder: local Function of Node(){ return InputsView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:PROGRESS), builder: local Function of Node(){ return ProgressView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:BARS), builder: local Function of Node(){ return BarsView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:OVERLAYS), builder: local Function of Node(){ return OverlaysView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:COLLECTIONS), builder: local Function of Node(){ return CollectionsView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:TREE), builder: local Function of Node(){ return TreeViewPage:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:FILETREE), builder: local Function of Node(){ return FileTreeViewPage:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:CODE), builder: local Function of Node(){ return CodeEditorPage:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:INTERACTION), builder: local Function of Node(){ return InteractionView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:ICONS), builder: local Function of Node(){ return IconsView:build(vm: vm); }),
				NavRoute(name: ShowcaseRoute:keyOf(r: ShowcaseRoute:VULKAN), builder: local Function of Node(){ return VulkanView:build(vm: vm); })
			])
		);

		# Bottom status bar
		local Label is bottomStatusLabel: Label(text: ShowcaseStrings:INITIAL_BOTTOM_STATUS, sizeMultiplier: 0.9, muted: true);
		local Row is bottomBar: Row();
		bottomBar:setPaddingPt(top: 5.0, right: 12.0, bottom: 5.0, left: 12.0);
		bottomBar:addChildFlex(child: bottomStatusLabel, expand: true);

		local GridFlexH is midSplit: GridFlexH(
			panels: Array([
				GridFlexPanel(child: sidebarScroll, sizePt: 165.0, minSizePt: 100.0, maxSizePt: 360.0, flex: false),
				GridFlexPanel(child: contentNav, minSizePt: 200.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);

		local Tooltip is tipOverlay: Tooltip();
		local MenuContext is ctxMenu: MenuContext();
		ctxMenu:registerShared();
		local Column is root: Column();
		root:addChildFlex(child: topBar, expand: false);
		root:addChildFlex(child: midSplit, expand: true);
		root:addChildFlex(child: bottomBar, expand: false);
		root:addChildFlex(child: tipOverlay, expand: false);
		root:addChildFlex(child: ctxMenu, expand: false);
		tipOverlay:setTarget(root: root);
		root:applyTheme(theme: theme);
		app:setRoot(root: root);
		app:setMenuBar(menuBar: topBar);

		aboutMenuItem:onSelect: local Function(){
			aboutDlg:requestOpen();
		};

		navSection:onSelect: local Function(Int is next){
			local ShowcaseRoute is r: ShowcaseRoute:byIndex(idx: next);
			vm:selectRoute(r: r);
			contentNav:replaceRoute(name: r:key());
		};

		app:onInput: local Function(InputEvent is ev){
			if({ root:onOverlayEvent(ev: ev) || root:onEvent(ev: ev) }, {
				vm:requestRedraw();
			});
		};

		local DrawContext is uiCtx: DrawContext(canvas: SuitCanvas:EMPTY);

		app:onRenderUi: local Function(SuitCanvas is canvas, Int is w, Int is h, Float is scale){
			topBar:viewportW: w;
			topBar:viewportH: h;
			ctxMenu:viewportW: w;
			ctxMenu:viewportH: h;

			bottomStatusLabel:setText(next: vm:formatBottomStatus(renderUs: app:lastUiRenderUs(), gen: app:lastUiGen()));

			uiCtx:rebind(canvas: canvas);
			local DrawContext is ctx: uiCtx;
			theme:background:render(ctx: ctx, x: 0, y: 0, w: w, h: h, scaleFactor: scale);

			root:measure(c: Constraints(minW: w, maxW: w, minH: h, maxH: h));
			root:arrange(bounds: Rect(x: 0, y: 0, width: w, height: h));

			# Chrome panel backgrounds under top/bottom bars and resizable left column
			theme:panel:render(ctx: ctx, x: 0, y: 0, w: w, h: topBar:bounds:height, scaleFactor: scale);
			theme:groove:render(ctx: ctx, x: 0, y: topBar:bounds:height - 1, w: w, h: 2, scaleFactor: scale);
			theme:panel:render(ctx: ctx, x: 0, y: midSplit:bounds:y, w: sidebarScroll:bounds:width, h: midSplit:bounds:height, scaleFactor: scale);
			theme:panel:render(ctx: ctx, x: 0, y: bottomBar:bounds:y, w: w, h: bottomBar:bounds:height, scaleFactor: scale);
			theme:groove:render(ctx: ctx, x: 0, y: bottomBar:bounds:y, w: w, h: 2, scaleFactor: scale);

			root:paint(ctx: ctx);
			root:paintOverlay(ctx: ctx);
		};

		if({ durationMs > 0 }, {
			app:runHeadless(durationMs: durationMs);
		}, {
			app:run(durationMs: 0);
		});
	}
}
