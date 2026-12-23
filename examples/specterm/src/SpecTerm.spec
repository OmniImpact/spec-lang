#! Package specterm
#! SpecTerm CIMV composition root — wires [SpecTermCoordinator] with Suit views
#! ([TabBar], [TermMenuBar], [TermStatusBar], [TermRenamePopover], [TermAboutDialogView])
#! and hosts [base:wardrobe:terminal:TerminalView] sessions inside a [SuitApp].

Class is SpecTerm{
	replace [String] is namespace: ['specterm'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'suit', 'layout', [Align, Column, Node, ZStack]],
		['base', 'scrap', [Dialog, MenuContext, MenuEntry, TabBar]],
		['base', 'wardrobe', AboutDialog],
		['specterm', 'util', [PtyPortAdapter, TermHostAdapter, TermIcons, TermStrings]],
		['specterm', 'coordinator', SpecTermCoordinator],
		['specterm', 'coordinator', 'interfaces', [IPtyPort, ISpecTermCoordinator, ITermHost]],
		['specterm', 'view', [TermMenuBar, TermRenamePopover, TermStatusBar, TermTab]]
	];

	held Int is DEFAULT_WIDTH: 920;
	held Int is DEFAULT_HEIGHT: 580;

	held local Function of Theme is makeTheme(Boolean is isDark, Float is uiScale){
		local Theme is theme: ();
		theme:applyPreset(preset: if({ isDark }, { ThemePreset:DARK }, { ThemePreset:LIGHT }));
		theme:sizes:uiScaleFactor: uiScale;
		return theme;
	}

	held local Function is wireTabBar(
		TabBar is tabBar,
		ISpecTermCoordinator is coord
	){
		tabBar:onSelect: coord:selectTab;
		tabBar:onReorder: coord:reorderTab;
		tabBar:onCloseTab: coord:closeTabOrStop;
		tabBar:onRightClickTab: local Function(Int is idx, Int is x, Int is y){
			local String is curTitle: coord:tabTitle(idx: idx);
			if { curTitle != '' } then {
				MenuContext:openShared(
					x: x,
					y: y,
					items: Array([
						MenuEntry(
							label: TermStrings:MENU_RENAME_TAB,
							onSelect: { coord:startRenameTab(idx: idx, currentTitle: curTitle); }
						)
					])
				);
				coord:requestRedraw();
			}
		};
	}

	held local Function is reconcileTabViews(
		Array of TermTab is tabViews,
		ISpecTermCoordinator is coord,
		ZStack is termHost
	){
		local Array of TermTab is nextViews: Array();
		local Array of Node is hostNodes: Array();
		local Int is count: coord:tabCount();
		local Int is sel: coord:activeTabIndex();
		local Boolean is focused: coord:terminalFocused():current();
		termHost:clearChildren();

		times count { (Int is i)
			local Int is id: coord:tabIdAt(idx: i);
			local Int is foundIdx: -1;
			times tabViews:length() { (Int is j)
				if { tabViews:get(index: j):tabId == id } then {
					foundIdx: j;
				}
			}
			local TermTab is tab: if({ foundIdx >= 0 }, { tabViews:get(index: foundIdx) }, {
				TermTab(
					tabId: id,
					coord: coord:sessionAt(idx: i),
					onFontDelta: coord:adjustFontPt,
					onFontReset: coord:resetFontPt,
					onUserInput: local Function(){
						local Int is curIdx: coord:activeTabIndex();
						if { curIdx >= 0 && curIdx < tabViews:length() } then {
							tabViews:get(index: curIdx):handleUserInput();
						}
						coord:requestRedraw();
					}
				)
			});
			tab:scroll:setVisible(next: i == sel);
			tab:scroll:setParent(parent: termHost as Node);
			tab:scroll:setScale(scale: termHost:activeScale);
			tab:view:setFocused(next: focused && (i == sel));
			nextViews:add(item: tab);
			hostNodes:add(item: tab:scroll as Node);
		}
		times tabViews:length() { (Int is i)
			local TermTab is oldTab: tabViews:get(index: i);
			local Boolean is kept: false;
			times nextViews:length() { (Int is j)
				if { nextViews:get(index: j):tabId == oldTab:tabId } then {
					kept: true;
				}
			}
			if { !kept } then {
				oldTab:dispose();
			}
		}
		tabViews:clear();
		times nextViews:length() { (Int is i)
			tabViews:add(item: nextViews:get(index: i));
		}
		termHost:children: hostNodes;
		termHost:invalidate();
		local Theme is curTheme: SpecTerm:makeTheme(isDark: coord:isDarkTheme(), uiScale: coord:activeUiScale());
		termHost:applyTheme(theme: curTheme);
	}

	held local Function is bindCoordinatorSignals(
		SignalBag is signals,
		ISpecTermCoordinator is coord,
		Array of TermTab is tabViews,
		TabBar is tabBar,
		ZStack is termHost,
		Function is applyAllThemes
	){
		signals:track(
			slot: 'darkTheme',
			emitter: coord:darkTheme(),
			collector: coord:darkTheme():collect(onEmit: local Function(Boolean is _d){ applyAllThemes(); })
		);
		signals:track(
			slot: 'uiScale',
			emitter: coord:uiScale(),
			collector: coord:uiScale():collect(onEmit: local Function(Float is _s){
				applyAllThemes();
				local Int is sel: coord:activeTabIndex();
				if { sel >= 0 && sel < tabViews:length() } then {
					tabViews:get(index: sel):syncViewportAndScrollBottom();
				}
			})
		);
		signals:track(
			slot: 'fontPt',
			emitter: coord:fontPt(),
			collector: coord:fontPt():collect(onEmit: local Function(Float is _p){
				tabViews:each(action: local Function(TermTab is t){
					t:syncViewportAndScrollBottom();
				});
			})
		);
		signals:track(
			slot: 'tabTitles',
			emitter: coord:tabTitles(),
			collector: coord:tabTitles():collect(onEmit: local Function([String] is _titles){
				tabBar:tabs: coord:tabTitleArray();
				tabBar:setSelectedIndex(idx: coord:activeTabIndex());
				tabBar:markLayoutDirty();
				tabBar:invalidate();
			})
		);
		signals:track(
			slot: 'tabIds',
			emitter: coord:tabIds(),
			collector: coord:tabIds():collect(onEmit: local Function([String] is _ids){
				SpecTerm:reconcileTabViews(tabViews: tabViews, coord: coord, termHost: termHost);
			})
		);
		signals:track(
			slot: 'activeTab',
			emitter: coord:activeTab(),
			collector: coord:activeTab():collect(onEmit: local Function(Int is sel){
				tabBar:setSelectedIndex(idx: sel);
				tabBar:invalidate();
				local Boolean is focused: coord:terminalFocused():current();
				times tabViews:length() { (Int is i)
					local TermTab is t: tabViews:get(index: i);
					t:scroll:setVisible(next: i == sel);
					t:view:setFocused(next: focused && (i == sel));
				}
				termHost:invalidate();
				if { sel >= 0 && sel < tabViews:length() } then {
					tabViews:get(index: sel):syncViewportAndScrollBottom();
				}
			})
		);
		signals:track(
			slot: 'terminalFocused',
			emitter: coord:terminalFocused(),
			collector: coord:terminalFocused():collect(onEmit: local Function(Boolean is focused){
				local Int is sel: coord:activeTabIndex();
				local Int is idx: 0;
				tabViews:each(action: local Function(TermTab is t){
					t:view:setFocused(next: focused && (idx == sel));
					idx++;
				});
			})
		);
		signals:track(
			slot: 'scrollLocked',
			emitter: coord:scrollLocked(),
			collector: coord:scrollLocked():collect(onEmit: local Function(Boolean is locked){
				local Int is sel: coord:activeTabIndex();
				if { sel >= 0 && sel < tabViews:length() } then {
					local TermTab is t: tabViews:get(index: sel);
					t:scrollLocked: locked;
					if { !locked } then {
						t:syncViewportAndScrollBottom();
					}
				}
			})
		);
		signals:track(
			slot: 'overwriteMode',
			emitter: coord:overwriteMode(),
			collector: coord:overwriteMode():collect(onEmit: local Function(Boolean is ovr){
				local Int is sel: coord:activeTabIndex();
				if { sel >= 0 && sel < tabViews:length() } then {
					tabViews:get(index: sel):view:overwriteMode: ovr;
				}
			})
		);
	}

	replace Function is init(){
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

				local ITermHost is host: TermHostAdapter(app: app);
				local ISpecTermCoordinator is coord: SpecTermCoordinator(
					host: host,
					ptyFactory: local Function of IPtyPort(){
						return PtyPortAdapter(spawnTask: local Function(Function is task){
							scope:spawn(task: task);
						});
					}
				);

				local TabBar is tabBar: (closable: true, draggable: true);
				local ZStack is termHost: ();
				local Column is rootCol: ();
				local TermStatusBar is statusBar: TermStatusBar:build(coord: coord);
				local TermRenamePopover is renamePopover: (anchor: tabBar as Node, coord: coord);
				local Array of TermTab is tabViews: Array();
				local SignalBag is signals: ();

				SpecTerm:wireTabBar(tabBar: tabBar, coord: coord);
				coord:spawnShellTab(startNow: false);

				local Theme is initialTheme: SpecTerm:makeTheme(isDark: coord:isDarkTheme(), uiScale: coord:activeUiScale());
				local Dialog is aboutDlg: AboutDialog(open: coord:aboutOpen(), theme: initialTheme);
				local TermMenuBar is menuHolder: TermMenuBar:build(coord: coord);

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

				local Function is applyAllThemes: local Function(){
					local Theme is nextTheme: SpecTerm:makeTheme(isDark: coord:isDarkTheme(), uiScale: coord:activeUiScale());
					rootCol:applyTheme(theme: nextTheme);
					aboutDlg:applyTheme(theme: nextTheme);
					tabBar:applyTheme(theme: nextTheme);
					termHost:applyTheme(theme: nextTheme);
					app:setTheme(theme: nextTheme, markLayoutDirty: true);
					rootCol:markLayoutDirty();
					tabBar:markLayoutDirty();
				};

				SpecTerm:bindCoordinatorSignals(
					signals: signals,
					coord: coord,
					tabViews: tabViews,
					tabBar: tabBar,
					termHost: termHost,
					applyAllThemes: applyAllThemes
				);
				SpecTerm:reconcileTabViews(tabViews: tabViews, coord: coord, termHost: termHost);
				tabBar:tabs: coord:tabTitleArray();
				tabBar:setSelectedIndex(idx: coord:activeTabIndex());
				tabBar:markLayoutDirty();
				tabBar:invalidate();

				applyAllThemes();
				app:setRoot(root: rootCol);
				app:addDialog(dlg: aboutDlg);
				app:onBeforeRenderUi: {
					ctxMenu:viewportW: rootCol:bounds:width;
					ctxMenu:viewportH: rootCol:bounds:height;
					local Boolean is anyOutput: false;
					times tabViews:length() { (Int is i)
						if { tabViews:get(index: i):pollAndSync() } then { anyOutput: true; }
					}
					if { anyOutput } then {
						coord:syncStatus();
						host:requestUiRedraw();
					}
				};

				coord:startInitialTab();
				app:run(durationMs: 0);
				app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){};
				signals:clear();
				renamePopover:dispose();
				statusBar:dispose();
				tabViews:each(action: local Function(TermTab is t){ t:dispose(); });
				tabViews:clear();
				rootCol:dispose();
				coord:shutdownAll();
				coord:clearHost();
			}
		);
	}
}
