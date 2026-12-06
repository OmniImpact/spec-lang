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
		['specterm', 'viewmodel', TerminalViewModel],
		['specterm', 'view', [TermAboutDialogView, TermMenuBar, TermRenamePopover, TermStatusBar, TermTab]]
	];

	held Int is DEFAULT_WIDTH: 920;
	held Int is DEFAULT_HEIGHT: 580;

	replace Function is init(){
		local BoolEmitter is aboutOpen: BoolEmitter(initial: false);

		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local SuitApp is app: SuitApp(
					title: TermStrings:APP_TITLE,
					width: SpecTerm:DEFAULT_WIDTH,
					height: SpecTerm:DEFAULT_HEIGHT,
					iconSvg: TermIcons:shared:appIcon
				);
				local Array of TermTab is tabs: Array();
				local Int is nextTabNum: 1;
				local Int is selectedIdx: 0;

				local TabBar is tabBar: TabBar(
					closable: true,
					draggable: true
				);
				local ZStack is termHost: ZStack();
				local MenuContext is ctxMenu: MenuContext();
				ctxMenu:registerShared();

				local Function of Int is activeTabIndex: local Function of Int(){
					if({ selectedIdx < 0 || selectedIdx >= tabs:length() }, { return 0; });
					return selectedIdx;
				};

				local Function is unfocusAllTabs: local Function(){
					times(count: tabs:length(), worker: local Function(Int is i){
						tabs:get(index: i):view:setFocused(next: false);
					});
				};

				local Function is focusActiveTab: local Function(){
					local Int is sel: activeTabIndex();
					times(count: tabs:length(), worker: local Function(Int is i){
						tabs:get(index: i):view:setFocused(next: i == sel);
					});
				};

				local TermStatusBar is statusBar: TermStatusBar:build(
					onToggleScrollLock: {
						if({ tabs:length() > 0 }, {
							local TermTab is cur: tabs:get(index: activeTabIndex());
							cur:scrollLocked: !cur:scrollLocked;
							if({ !cur:scrollLocked }, {
								cur:syncViewportAndScrollBottom();
							});
							focusActiveTab();
							app:requestUiRedraw();
						});
					},
					onToggleInsertMode: {
						if({ tabs:length() > 0 }, {
							tabs:get(index: activeTabIndex()):toggleOverwriteMode();
							focusActiveTab();
							app:requestUiRedraw();
						});
					}
				);

				local Function is syncStatusBar: local Function(){
					if({ tabs:length() > 0 }, {
						local TermTab is cur: tabs:get(index: activeTabIndex());
						statusBar:updateFrom(buf: cur:vm:buffer, scrollLocked: cur:scrollLocked, overwriteMode: cur:overwriteMode);
					});
				};

				local Function is applyFontAllTabs: local Function(Float is pt){
					times(count: tabs:length(), worker: local Function(Int is i){
						local TermTab is t: tabs:get(index: i);
						t:vm:applyFontPt(pt: pt);
						t:syncViewportAndScrollBottom();
					});
					syncStatusBar();
					app:requestUiRedraw();
				};

				local Function is refreshTabsUi: local Function(Int is nextSel){
					local Int is sel: nextSel;
					if({ sel >= tabs:length() }, { sel: tabs:length() - 1; });
					if({ sel < 0 }, { sel: 0; });
					selectedIdx: sel;

					local Array of String is titles: Array();
					termHost:children:clear();
					times(count: tabs:length(), worker: local Function(Int is i){
						local TermTab is t: tabs:get(index: i);
						titles:add(item: t:title);
						t:scroll:visible: i == sel;
						termHost:addChild(child: t:scroll as Node);
					});
					tabBar:tabs: titles;
					tabBar:setSelectedIndex(idx: sel);
					tabBar:markLayoutDirty();
					termHost:markLayoutDirty();
					if({ tabs:length() > 0 }, {
						local TermTab is first: tabs:get(index: 0);
						tabBar:applyTheme(theme: first:vm:theme);
						termHost:applyTheme(theme: first:vm:theme);
					});
					focusActiveTab();
					syncStatusBar();
				};

				local TermRenamePopover is renamePopover: TermRenamePopover(
					anchor: tabBar as Node,
					onRename: local Function(Int is idx, String is nextTitle){
						if({ idx >= 0 && idx < tabs:length() }, {
							tabs:get(index: idx):title: nextTitle;
							refreshTabsUi(selectedIdx);
							app:requestUiRedraw();
						});
					},
					onClose: {
						focusActiveTab();
						app:requestUiRedraw();
					}
				);

				local Function is spawnShellTab: local Function(Boolean is startNow){
					local TerminalViewModel is tabVm: TerminalViewModel();
					local String is tabTitle: "{{TermStrings:TAB_SHELL_PREFIX}}{{nextTabNum}}";
					nextTabNum: nextTabNum + 1;

					local TermTab is tab: TermTab(
						title: tabTitle,
						vm: tabVm,
						onFontDelta: local Function(Float is delta){
							applyFontAllTabs(tabVm:fontPt + delta);
						},
						onFontReset: local Function(){
							applyFontAllTabs(TermSettingsStore:DEFAULT_FONT_PT);
						},
						onUserInput: local Function(){
							if({ tabs:length() > 0 }, {
								tabs:get(index: activeTabIndex()):handleUserInput();
							});
							app:requestUiRedraw();
						}
					);
					tabs:add(item: tab);
					refreshTabsUi(tabs:length() - 1);
					if({ startNow }, {
						tab:vm:start(scope: scope, app: app);
						tab:syncViewportAndScrollBottom();
						app:requestUiRedraw();
					});
				};

				tabBar:onSelect: local Function(Int is idx){
					if({ idx >= 0 && idx < tabs:length() }, {
						refreshTabsUi(idx);
						tabs:get(index: activeTabIndex()):syncViewportAndScrollBottom();
						app:requestUiRedraw();
					});
				};

				tabBar:onReorder: local Function(Int is fromIdx, Int is toIdx){
					if({ fromIdx >= 0 && fromIdx < tabs:length() && toIdx >= 0 && toIdx < tabs:length() && fromIdx != toIdx }, {
						local TermTab is mv: tabs:get(index: fromIdx);
						if({ fromIdx < toIdx }, {
							range(start: fromIdx, end: toIdx, worker: local Function(Int is k){
								tabs:set(index: k, item: tabs:get(index: k + 1));
							});
						}, {
							downto(start: fromIdx, end: toIdx + 1, worker: local Function(Int is k){
								tabs:set(index: k, item: tabs:get(index: k - 1));
							});
						});
						tabs:set(index: toIdx, item: mv);
						refreshTabsUi(tabBar:selectedIndex);
						app:requestUiRedraw();
					});
				};

				tabBar:onRightClickTab: local Function(Int is idx, Int is x, Int is y){
					if({ idx >= 0 && idx < tabs:length() }, {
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
					});
				};

				tabBar:onCloseTab: local Function(Int is idx){
					if({ idx >= 0 && idx < tabs:length() }, {
						if({ tabs:length() <= 1 }, {
							app:stop();
						}, {
							tabs:get(index: idx):shutdown();
							local Array of TermTab is kept: Array();
							times(count: tabs:length(), worker: local Function(Int is i){
								if({ i != idx }, { kept:add(item: tabs:get(index: i)); });
							});
							tabs: kept;
							local Int is nextSel: if({ idx >= tabs:length() }, { tabs:length() - 1 }, { idx });
							refreshTabsUi(nextSel);
							app:requestUiRedraw();
						});
					});
				};

				# Spawn initial shell tab
				spawnShellTab(false);
				local TerminalViewModel is firstVm: tabs:get(index: 0):vm;

				local Dialog is aboutDlg: TermAboutDialogView:build(
					open: aboutOpen,
					theme: firstVm:theme,
					onClose: {
						focusActiveTab();
						app:requestUiRedraw();
					}
				);

				local Column is rootCol: Column();

				local TermMenuBar is menuHolder: TermMenuBar:build(
					onNewShell: { spawnShellTab(true); },
					onExit: { app:stop(); },
					onThemePreset: local Function(ThemePreset is preset){
						times(count: tabs:length(), worker: local Function(Int is i){
							tabs:get(index: i):vm:applyThemePreset(preset: preset);
						});
						if({ tabs:length() > 0 }, {
							local TerminalViewModel is curVm: tabs:get(index: activeTabIndex()):vm;
							rootCol:applyTheme(theme: curVm:theme);
							aboutDlg:applyTheme(theme: curVm:theme);
							app:setTheme(theme: curVm:theme);
						});
						app:requestUiRedraw();
					},
					onUiScale: local Function(Float is scale){
						times(count: tabs:length(), worker: local Function(Int is i){
							tabs:get(index: i):vm:applyUiScale(scale: scale);
						});
						if({ tabs:length() > 0 }, {
							local TerminalViewModel is curVm: tabs:get(index: activeTabIndex()):vm;
							rootCol:applyTheme(theme: curVm:theme);
							aboutDlg:applyTheme(theme: curVm:theme);
							app:setTheme(theme: curVm:theme);
							tabs:get(index: activeTabIndex()):syncViewportAndScrollBottom();
						});
						syncStatusBar();
						app:requestUiRedraw();
					},
					onFontPt: applyFontAllTabs,
					onFontDelta: local Function(Float is delta){
						if({ tabs:length() > 0 }, {
							applyFontAllTabs(tabs:get(index: activeTabIndex()):vm:fontPt + delta);
						});
					},
					onAbout: {
						unfocusAllTabs();
						aboutOpen:emit(value: true);
						app:requestUiRedraw();
					},
					isDark: firstVm:isDarkTheme(),
					uiScale: firstVm:uiScale,
					fontPt: firstVm:fontPt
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

				rootCol:applyTheme(theme: firstVm:theme);
				aboutDlg:applyTheme(theme: firstVm:theme);
				app:setTheme(theme: firstVm:theme);
				app:setRoot(root: rootCol);
				app:addDialog(dlg: aboutDlg);
				app:onBeforeRenderUi: {
					ctxMenu:viewportW: rootCol:bounds:width;
					ctxMenu:viewportH: rootCol:bounds:height;
					local Boolean is anyOutput: false;
					times(count: tabs:length(), worker: local Function(Int is i){
						if({ tabs:get(index: i):pollAndSync() }, { anyOutput: true; });
					});
					syncStatusBar();
					if({ anyOutput }, { app:requestUiRedraw(); });
				};

				tabs:get(index: 0):vm:start(scope: scope, app: app);
				app:run(durationMs: 0);

				times(count: tabs:length(), worker: local Function(Int is si){
					tabs:get(index: si):shutdown();
				});
			}
		);
	}
}
