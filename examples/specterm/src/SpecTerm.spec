#! Package specterm
#! SpecTerm CIMV composition root — wires [SpecTermCoordinator] with Suit views
#! ([TabBar], [TermMenuBar], [TermStatusBar], [TermRenamePopover], [TermAboutDialogView])
#! and hosts [base:wardrobe:terminal:TerminalView] sessions inside a [SuitApp].

Class is SpecTerm{
	replace [String] is namespace: ['specterm'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'suit', 'layout', [Align, Column, Node, ZStack]],
		['base', 'scrap', [Dialog, MenuContext, MenuEntry, TabBar]],
		['specterm', 'util', [TermIcons, TermStrings]],
		['specterm', 'coordinator', SpecTermCoordinator],
		['specterm', 'coordinator', 'interfaces', ISpecTermCoordinator],
		['specterm', 'view', [TermAboutDialogView, TermMenuBar, TermRenamePopover, TermStatusBar]]
	];

	held Int is DEFAULT_WIDTH: 920;
	held Int is DEFAULT_HEIGHT: 580;

	local Function is wireTabBar(
		TabBar is tabBar,
		ISpecTermCoordinator is coord,
		TermRenamePopover is renamePopover,
		SuitApp is app
	){
		tabBar:onSelect: local Function(Int is idx){ coord:selectTab(idx: idx); };
		tabBar:onReorder: local Function(Int is fromIdx, Int is toIdx){ coord:reorderTab(fromIdx: fromIdx, toIdx: toIdx); };
		tabBar:onCloseTab: local Function(Int is idx){
			if { coord:closeTab(idx: idx) } then { app:stop(); }
		};
		tabBar:onRightClickTab: local Function(Int is idx, Int is x, Int is y){
			local String is curTitle: coord:tabTitle(idx: idx);
			if { curTitle != '' } then {
				MenuContext:openShared(
					x: x,
					y: y,
					items: Array([
						MenuEntry(
							label: TermStrings:MENU_RENAME_TAB,
							onSelect: {
								coord:unfocusAllTabs();
								renamePopover:openForTab(idx: idx, currentTitle: curTitle);
								app:requestUiRedraw();
							}
						)
					])
				);
				app:requestUiRedraw();
			}
		};
	}

	replace Function is init(){
		local BoolEmitter is aboutOpen: (initial: false);

		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local SuitApp is app: (
					title: TermStrings:APP_TITLE,
					width: SpecTerm:DEFAULT_WIDTH,
					height: SpecTerm:DEFAULT_HEIGHT,
					iconSvg: TermIcons:shared:appIcon
				);
				local MenuContext is ctxMenu: ();
				ctxMenu:registerShared();

				local TabBar is tabBar: (closable: true, draggable: true);
				local ZStack is termHost: ();
				local Column is rootCol: ();
				local Dialog is aboutDlg: ();
				local TermStatusBar is statusBar: TermStatusBar:build(
					onToggleScrollLock: {},
					onToggleInsertMode: {}
				);

				local ISpecTermCoordinator is coord: SpecTermCoordinator(
					tabBar: tabBar,
					termHost: termHost,
					statusBar: statusBar,
					onRedraw: { app:requestUiRedraw(); },
					onThemeChanged: local Function(Theme is theme){
						rootCol:applyTheme(theme: theme);
						aboutDlg:applyTheme(theme: theme);
						app:setTheme(theme: theme);
					}
				);
				statusBar:scrollLockBtn:onClick: { coord:toggleScrollLock(); };
				statusBar:insertModeBtn:onClick: { coord:toggleOverwriteMode(); };

				local TermRenamePopover is renamePopover: (
					anchor: tabBar as Node,
					onRename: local Function(Int is idx, String is nextTitle){
						coord:renameTab(idx: idx, nextTitle: nextTitle);
					},
					onClose: {
						coord:focusActiveTab();
						app:requestUiRedraw();
					}
				);

				wireTabBar(tabBar: tabBar, coord: coord, renamePopover: renamePopover, app: app);

				coord:spawnShellTab(startNow: false, scope: scope, app: app);

				aboutDlg: TermAboutDialogView:build(
					open: aboutOpen,
					theme: coord:activeTheme(),
					onClose: {
						coord:focusActiveTab();
						app:requestUiRedraw();
					}
				);

				local TermMenuBar is menuHolder: TermMenuBar:build(
					onNewShell: { coord:spawnShellTab(startNow: true, scope: scope, app: app); },
					onExit: { app:stop(); },
					onThemePreset: local Function(ThemePreset is preset){ coord:applyThemePreset(preset: preset); },
					onUiScale: local Function(Float is scale){ coord:applyUiScale(scale: scale); },
					onFontPt: local Function(Float is pt){ coord:applyFontPt(pt: pt); },
					onFontDelta: local Function(Float is delta){ coord:adjustFontPt(delta: delta); },
					onAbout: {
						coord:unfocusAllTabs();
						aboutOpen:emit(value: true);
						app:requestUiRedraw();
					},
					isDark: coord:isDarkTheme(),
					uiScale: coord:activeUiScale(),
					fontPt: coord:activeFontPt()
				);

				rootCol: Column(
					gapPt: 0.0,
					crossAlign: Align:STRETCH,
					flexFlags: Array([false, false, true, false, false]),
					children: Array([
						menuHolder:menuBar as Node,
						renamePopover:popover as Node,
						termHost as Node,
						statusBar:bar as Node,
						ctxMenu as Node
					])
				);

				rootCol:applyTheme(theme: coord:activeTheme());
				aboutDlg:applyTheme(theme: coord:activeTheme());
				app:setTheme(theme: coord:activeTheme());
				app:setRoot(root: rootCol);
				app:addDialog(dlg: aboutDlg);
				app:onBeforeRenderUi: {
					ctxMenu:viewportW: rootCol:bounds:width;
					ctxMenu:viewportH: rootCol:bounds:height;
					if { coord:pollAllTabs() } then { app:requestUiRedraw(); }
				};

				coord:startInitialTab(scope: scope, app: app);
				app:run(durationMs: 0);
				coord:shutdownAll();
			}
		);
	}
}
