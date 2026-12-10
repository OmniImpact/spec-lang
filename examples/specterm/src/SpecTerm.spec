#! Package specterm
#! SpecTerm composition root — tabbed interactive terminal emulator built with Suit,
#! standalone [TabBar], [ScrollView], [Bar], [MenuContext], [Popover], and [base:sys:Pty].

Class is SpecTerm{
	replace [String] is namespace: ['specterm'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'fabric', ThemePreset],
		['base', 'suit', SuitApp],
		['base', 'suit', 'layout', [Align, Column, Node, ZStack]],
		['base', 'scrap', [Dialog, MenuContext, MenuEntry, TabBar]],
		['specterm', 'util', [TermIcons, TermSettingsStore, TermStrings]],
		['specterm', 'coordinator', TerminalSessionCoordinator],
		['specterm', 'coordinator', 'interfaces', ITerminalSessionCoordinator],
		['specterm', 'view', [TermAboutDialogView, TermMenuBar, TermRenamePopover, TermStatusBar, TermTab]]
	];

	held Int is DEFAULT_WIDTH: 920;
	held Int is DEFAULT_HEIGHT: 580;

	local Array of TermTab is tabs: Array();
	local Int is nextTabNum: 1;
	local Int is selectedIdx: 0;
	local TabBar is tabBar: (closable: true, draggable: true);
	local ZStack is termHost: ();
	local MenuContext is ctxMenu: ();

	local Function of Int is activeTabIndex(){
		if { selectedIdx < 0 || selectedIdx >= tabs:length() } then { return 0; }
		return selectedIdx;
	}

	local Function is unfocusAllTabs(){
		times tabs:length() { (Int is i)
			tabs:get(index: i):view:setFocused(next: false);
		}
	}

	local Function is focusActiveTab(){
		local Int is sel: activeTabIndex();
		times tabs:length() { (Int is i)
			tabs:get(index: i):view:setFocused(next: i == sel);
		}
	}

	local Function is syncStatusBar(TermStatusBar is statusBar){
		if { tabs:length() > 0 } then {
			local TermTab is cur: tabs:get(index: activeTabIndex());
			statusBar:updateFrom(buf: cur:coord:getBuffer(), scrollLocked: cur:scrollLocked, overwriteMode: cur:overwriteMode);
		}
	}

	local Function is applyFontAllTabs(Float is pt, TermStatusBar is statusBar, SuitApp is app){
		times tabs:length() { (Int is i)
			local TermTab is t: tabs:get(index: i);
			t:coord:applyFontPt(pt: pt);
			t:syncViewportAndScrollBottom();
		}
		syncStatusBar(statusBar: statusBar);
		app:requestUiRedraw();
	}

	local Function is refreshTabsUi(Int is nextSel, TermStatusBar is statusBar){
		local Int is sel: nextSel;
		if { sel >= tabs:length() } then { sel: tabs:length() - 1; }
		if { sel < 0 } then { sel: 0; }
		selectedIdx: sel;

		local Array of String is titles: Array();
		local Array of Node is hostNodes: Array();
		termHost:clearChildren();
		times tabs:length() { (Int is i)
			local TermTab is t: tabs:get(index: i);
			titles:add(item: t:title);
			t:scroll:visible: i == sel;
			t:scroll:setParent(parent: termHost as Node);
			t:scroll:setScale(scale: termHost:activeScale);
			hostNodes:add(item: t:scroll as Node);
		}
		termHost:children: hostNodes;
		tabBar:tabs: titles;
		tabBar:setSelectedIndex(idx: sel);
		tabBar:markLayoutDirty();
		termHost:markLayoutDirty();
		if { tabs:length() > 0 } then {
			local TermTab is first: tabs:get(index: 0);
			tabBar:applyTheme(theme: first:coord:getTheme());
			termHost:applyTheme(theme: first:coord:getTheme());
		}
		focusActiveTab();
		syncStatusBar(statusBar: statusBar);
	}

	local Function is spawnShellTab(Boolean is startNow, ThreadScope is scope, SuitApp is app, TermStatusBar is statusBar){
		local ITerminalSessionCoordinator is tabCoord: TerminalSessionCoordinator();
		local String is tabTitle: "{{TermStrings:TAB_SHELL_PREFIX}}{{nextTabNum}}";
		nextTabNum: nextTabNum + 1;

		local TermTab is tab: (
			title: tabTitle,
			coord: tabCoord,
			onFontDelta: local Function(Float is delta){
				applyFontAllTabs(pt: tabCoord:getFontPt() + delta, statusBar: statusBar, app: app);
			},
			onFontReset: local Function(){
				applyFontAllTabs(pt: TermSettingsStore:DEFAULT_FONT_PT, statusBar: statusBar, app: app);
			},
			onUserInput: local Function(){
				if { tabs:length() > 0 } then {
					tabs:get(index: activeTabIndex()):handleUserInput();
				}
				app:requestUiRedraw();
			}
		);
		tabs:add(item: tab);
		refreshTabsUi(nextSel: tabs:length() - 1, statusBar: statusBar);
		if { startNow } then {
			tab:coord:start(scope: scope, app: app);
			tab:syncViewportAndScrollBottom();
			app:requestUiRedraw();
		}
	}

	local Function is wireTabBar(SuitApp is app, TermStatusBar is statusBar, TermRenamePopover is renamePopover){
		tabBar:onSelect: local Function(Int is idx){
			if { idx >= 0 && idx < tabs:length() } then {
				refreshTabsUi(nextSel: idx, statusBar: statusBar);
				tabs:get(index: activeTabIndex()):syncViewportAndScrollBottom();
				app:requestUiRedraw();
			}
		};

		tabBar:onReorder: local Function(Int is fromIdx, Int is toIdx){
			if { fromIdx >= 0 && fromIdx < tabs:length() && toIdx >= 0 && toIdx < tabs:length() && fromIdx != toIdx } then {
				local TermTab is mv: tabs:get(index: fromIdx);
				if { fromIdx < toIdx } then {
					range fromIdx toIdx { (Int is k)
						tabs:set(index: k, item: tabs:get(index: k + 1));
					}
				} else {
					downto fromIdx (toIdx + 1) { (Int is k)
						tabs:set(index: k, item: tabs:get(index: k - 1));
					}
				}
				tabs:set(index: toIdx, item: mv);
				refreshTabsUi(nextSel: tabBar:selectedIndex, statusBar: statusBar);
				app:requestUiRedraw();
			}
		};

		tabBar:onRightClickTab: local Function(Int is idx, Int is x, Int is y){
			if { idx >= 0 && idx < tabs:length() } then {
				local String is curTitle: tabs:get(index: idx):title;
				MenuContext:openShared(
					x: x,
					y: y,
					items: Array([
						MenuEntry(
							label: TermStrings:MENU_RENAME_TAB,
							onSelect: {
								unfocusAllTabs();
								renamePopover:openForTab(idx: idx, currentTitle: curTitle);
								app:requestUiRedraw();
							}
						)
					])
				);
				app:requestUiRedraw();
			}
		};

		tabBar:onCloseTab: local Function(Int is idx){
			if { idx >= 0 && idx < tabs:length() } then {
				if { tabs:length() <= 1 } then {
					app:stop();
				} else {
					tabs:get(index: idx):shutdown();
					local Array of TermTab is kept: Array();
					times tabs:length() { (Int is i)
						if { i != idx } then { kept:add(item: tabs:get(index: i)); }
					}
					tabs: kept;
					local Int is nextSel: if({ idx >= tabs:length() }, { tabs:length() - 1 }, { idx });
					refreshTabsUi(nextSel: nextSel, statusBar: statusBar);
					app:requestUiRedraw();
				}
			}
		};
	}

	local Function of TermMenuBar is buildMenuBar(
		ThreadScope is scope,
		SuitApp is app,
		TermStatusBar is statusBar,
		Column is rootCol,
		Dialog is aboutDlg,
		BoolEmitter is aboutOpen,
		ITerminalSessionCoordinator is firstCoord
	){
		return TermMenuBar:build(
			onNewShell: { spawnShellTab(startNow: true, scope: scope, app: app, statusBar: statusBar); },
			onExit: { app:stop(); },
			onThemePreset: local Function(ThemePreset is preset){
				times tabs:length() { (Int is i)
					tabs:get(index: i):coord:applyThemePreset(preset: preset);
				}
				if { tabs:length() > 0 } then {
					local ITerminalSessionCoordinator is curCoord: tabs:get(index: activeTabIndex()):coord;
					rootCol:applyTheme(theme: curCoord:getTheme());
					aboutDlg:applyTheme(theme: curCoord:getTheme());
					app:setTheme(theme: curCoord:getTheme());
				}
				app:requestUiRedraw();
			},
			onUiScale: local Function(Float is scale){
				times tabs:length() { (Int is i)
					tabs:get(index: i):coord:applyUiScale(scale: scale);
				}
				if { tabs:length() > 0 } then {
					local ITerminalSessionCoordinator is curCoord: tabs:get(index: activeTabIndex()):coord;
					rootCol:applyTheme(theme: curCoord:getTheme());
					aboutDlg:applyTheme(theme: curCoord:getTheme());
					app:setTheme(theme: curCoord:getTheme());
					tabs:get(index: activeTabIndex()):syncViewportAndScrollBottom();
				}
				syncStatusBar(statusBar: statusBar);
				app:requestUiRedraw();
			},
			onFontPt: local Function(Float is pt){
				applyFontAllTabs(pt: pt, statusBar: statusBar, app: app);
			},
			onFontDelta: local Function(Float is delta){
				if { tabs:length() > 0 } then {
					applyFontAllTabs(pt: tabs:get(index: activeTabIndex()):coord:getFontPt() + delta, statusBar: statusBar, app: app);
				}
			},
			onAbout: {
				unfocusAllTabs();
				aboutOpen:emit(value: true);
				app:requestUiRedraw();
			},
			isDark: firstCoord:isDarkTheme(),
			uiScale: firstCoord:getUiScale(),
			fontPt: firstCoord:getFontPt()
		);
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
				ctxMenu:registerShared();

				local TermStatusBar is statusBar: TermStatusBar:build(
					onToggleScrollLock: {
						if { tabs:length() > 0 } then {
							local TermTab is cur: tabs:get(index: activeTabIndex());
							cur:scrollLocked: !cur:scrollLocked;
							if { !cur:scrollLocked } then {
								cur:syncViewportAndScrollBottom();
							}
							focusActiveTab();
							app:requestUiRedraw();
						}
					},
					onToggleInsertMode: {
						if { tabs:length() > 0 } then {
							tabs:get(index: activeTabIndex()):toggleOverwriteMode();
							focusActiveTab();
							app:requestUiRedraw();
						}
					}
				);

				local TermRenamePopover is renamePopover: (
					anchor: tabBar as Node,
					onRename: local Function(Int is idx, String is nextTitle){
						if { idx >= 0 && idx < tabs:length() } then {
							tabs:get(index: idx):title: nextTitle;
							refreshTabsUi(nextSel: selectedIdx, statusBar: statusBar);
							app:requestUiRedraw();
						}
					},
					onClose: {
						focusActiveTab();
						app:requestUiRedraw();
					}
				);

				wireTabBar(app: app, statusBar: statusBar, renamePopover: renamePopover);

				# Spawn initial shell tab
				spawnShellTab(startNow: false, scope: scope, app: app, statusBar: statusBar);
				local ITerminalSessionCoordinator is firstCoord: tabs:get(index: 0):coord;

				local Dialog is aboutDlg: TermAboutDialogView:build(
					open: aboutOpen,
					theme: firstCoord:getTheme(),
					onClose: {
						focusActiveTab();
						app:requestUiRedraw();
					}
				);

				local Column is rootCol: ();
				local TermMenuBar is menuHolder: buildMenuBar(
					scope: scope,
					app: app,
					statusBar: statusBar,
					rootCol: rootCol,
					aboutDlg: aboutDlg,
					aboutOpen: aboutOpen,
					firstCoord: firstCoord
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

				rootCol:applyTheme(theme: firstCoord:getTheme());
				aboutDlg:applyTheme(theme: firstCoord:getTheme());
				app:setTheme(theme: firstCoord:getTheme());
				app:setRoot(root: rootCol);
				app:addDialog(dlg: aboutDlg);
				app:onBeforeRenderUi: {
					ctxMenu:viewportW: rootCol:bounds:width;
					ctxMenu:viewportH: rootCol:bounds:height;
					local Boolean is anyOutput: false;
					times tabs:length() { (Int is i)
						if { tabs:get(index: i):pollAndSync() } then { anyOutput: true; }
					}
					syncStatusBar(statusBar: statusBar);
					if { anyOutput } then { app:requestUiRedraw(); }
				};

				tabs:get(index: 0):coord:start(scope: scope, app: app);
				app:run(durationMs: 0);

				times tabs:length() { (Int is si)
					tabs:get(index: si):shutdown();
				}
			}
		);
	}
}
