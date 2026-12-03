#! Package specdocbrowser:view
#! Pure declarative MVVM View for [SpecDocBrowser], binding [BrowserViewModel]
#! to [SuitApp], [BrowserMenuBar], Back/Forward [Bar], shrink-wrapped search cards + [TreeView],
#! multi-tab [TabContainer] of [MarkdownView] / [SearchResultsTabView] pages, [WelcomeView],
#! and bottom status [Bar] with 1/4-width indeterminate [ProgressBar].

Class is BrowserView{
	replace [String] is namespace: ['specdocbrowser', 'view'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', [ThreadScope, Channel, ReadOnly]],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'suit', 'layout', [Node, Align, Center, Column, GridFlexPanel, GridFlexH, GridFlexV, Padding, Row, ZStack]],
		['base', 'scrap', [Bar, Button, Dialog, Icon, Label, MenuContext, Panel, ProgressBar, ScrollView, TabContainer, TabEdge, TextInput, Tooltip]],
		['base', 'wardrobe', [MarkdownView, MarkdownTheme, TreeView, TreeNode]],
		['base', 'wardrobe', 'file', FileDialog],
		['specdocbrowser', 'util', [BrowserIcons, BrowserStrings]],
		['specdocbrowser', 'model', [DocTabKind, DocTabState, SearchHit, SearchResultBatch]],
		['specdocbrowser', 'index', DocIndex],
		['specdocbrowser', 'viewmodel', BrowserViewModel],
		['specdocbrowser', 'view', [AboutDialogView, BrowserMenuBar, SearchCardView, SearchResultsTabView, WelcomeView]]
	];

	## Builds and wires the [SuitApp] shell around [vm] inside [scope].
	Function of SuitApp is build(
		BrowserViewModel is vm,
		ThreadScope is scope,
		String is initialDir: ''
	){
		local SuitApp is app: SuitApp(
			title: BrowserStrings:APP_TITLE,
			width: 1120,
			height: 740,
			minWidth: 760,
			minHeight: 520,
			centerOnOpen: true,
			useVulkan: false,
			iconSvg: BrowserIcons:shared:appIcon
		);
		local Theme is theme: vm:theme;
		vm:onRedraw: { app:requestUiRedraw(); };

		local TabContainer is docTabs: TabContainer(
			edge: TabEdge:TOP,
			closable: true,
			draggable: true,
			useBackgroundSurface: true,
			contentPaddingPt: 0.0,
			onTabChange: local Function(Int is idx){
				vm:selectTab(index: idx);
			},
			onCloseTab: local Function(Int is idx){
				vm:closeTab(index: idx);
			},
			onReorder: local Function(Int is fromIdx, Int is toIdx){
				vm:reorderTab(fromIdx: fromIdx, toIdx: toIdx);
			}
		);

		local ProgressBar is indexProgress: ProgressBar(
			indeterminate: true,
			minWidthPt: 60.0,
			maxWidthPt: 180.0,
			heightPt: 10.0,
			tooltip: BrowserStrings:INDEXING_TOOLTIP
		);
		indexProgress:setVisible(next: false);

		local Button is backBtn: Button(
			label: BrowserStrings:BTN_BACK,
			compact: true,
			enabled: false,
			padXPt: 8.0,
			padYPt: 2.0,
			onClick: { vm:goBack(); }
		);
		local Button is forwardBtn: Button(
			label: BrowserStrings:BTN_FORWARD,
			compact: true,
			enabled: false,
			padXPt: 8.0,
			padYPt: 2.0,
			onClick: { vm:goForward(); }
		);

		local Bar is navBar: Bar(
			leftText: vm:navTitle:current(),
			rightText: vm:indexSummary:current(),
			leftWidgets: Array([backBtn as Node, forwardBtn as Node]),
			drawTopBorder: false,
			drawBottomBorder: true
		);
		navBar:setVisible(next: false);

		local Bar is bottomBar: Bar(
			leftText: vm:statusText:current(),
			rightWidgets: Array([indexProgress as Node]),
			drawTopBorder: true,
			drawBottomBorder: false
		);

		vm:canBack:collect(onEmit: local Function(Boolean is enabled){
			backBtn:enabled: enabled;
			app:requestUiRedraw();
		});
		vm:canForward:collect(onEmit: local Function(Boolean is enabled){
			forwardBtn:enabled: enabled;
			app:requestUiRedraw();
		});
		vm:navTitle:collect(onEmit: local Function(String is next){
			navBar:setLeftText(next: next);
			app:requestUiRedraw();
		});
		vm:indexSummary:collect(onEmit: local Function(String is next){
			navBar:setRightText(next: next);
			navBar:markLayoutDirty();
			app:requestUiRedraw();
		});
		vm:statusText:collect(onEmit: local Function(String is next){
			bottomBar:setLeftText(next: next);
			app:requestUiRedraw();
		});
		vm:indexingActive:collect(onEmit: local Function(Boolean is _active){
			indexProgress:setVisible(next: vm:indexingActive:current() || vm:searchingActive:current());
			app:requestUiRedraw();
		});

		local TreeView is projectTree: TreeView(
			roots: Array(),
			showBorder: true,
			showBackground: true,
			onSelect: local Function(TreeNode is node){
				vm:openInNewTab(targetId: node:id);
			}
		);
		vm:onTreeUpdated: local Function(Array of TreeNode is roots){
			projectTree:setRoots(roots: roots);
			app:requestUiRedraw();
		};

		local TextInput is searchInput: TextInput(
			placeholder: BrowserStrings:SEARCH_PLACEHOLDER,
			clearable: true
		);
		local Button is openSearchTabBtn: Button(
			label: '',
			compact: false,
			expand: false,
			enabled: false,
			padXPt: 8.0,
			padYPt: 4.0,
			onClick: { vm:openSearchResultsTab(); }
		);
		openSearchTabBtn:tooltip: BrowserStrings:OPEN_SEARCH_TAB_TOOLTIP;
		local Node is openSearchTabWrap: ZStack(children: Array([
			openSearchTabBtn as Node,
			Padding(
				left: 6.0,
				right: 6.0,
				top: 4.0,
				bottom: 4.0,
				child: Center(child: Icon(svg: BrowserIcons:shared:openTab, sizePt: 11.0))
			) as Node
		])) as Node;
		openSearchTabWrap:setVisible(next: false);

		local Node is searchHeader: Row(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([searchInput as Node, openSearchTabWrap])
		) as Node;

		local Label is searchingLabel: Label(
			text: BrowserStrings:SEARCHING_LABEL,
			muted: true
		);
		searchingLabel:setVisible(next: false);

		local Column is searchCardsCol: Column(
			gapPt: 4.0,
			crossAlign: Align:STRETCH
		);
		local ScrollView is searchScroll: ScrollView(
			child: searchCardsCol
		);

		local Column is searchAreaCol: Column(
			gapPt: 4.0,
			flexFlags: Array([false, false, true]),
			children: Array([searchHeader, searchingLabel as Node, searchScroll as Node])
		);
		local Panel is searchBox: Panel(child: searchAreaCol, paddingPt: 4.0);
		local GridFlexPanel is searchGridPanel: GridFlexPanel(
			child: searchBox,
			sizePt: 42.0,
			minSizePt: 42.0,
			maxSizePt: 340.0,
			flex: false
		);
		local GridFlexV is leftPane: GridFlexV(
			panels: Array([
				searchGridPanel,
				GridFlexPanel(child: projectTree, minSizePt: 120.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);

		local GridFlexH is midSplit: GridFlexH(
			panels: Array([
				GridFlexPanel(child: leftPane, sizePt: 230.0, minSizePt: 190.0, maxSizePt: 520.0, flex: false),
				GridFlexPanel(child: docTabs, minSizePt: 240.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);
		midSplit:setVisible(next: false);

		local WelcomeView is welcome: WelcomeView:build(
			recentDirs: vm:recentStore:entries,
			onOpenProject: {
				vm:dirDialogOpen:emit(value: true);
				app:requestUiRedraw();
			},
			onPickRecent: local Function(String is _d){}
		);
		welcome:rootNode:setVisible(next: true);

		vm:hasTabs:collect(onEmit: local Function(Boolean is anyTabs){
			welcome:rootNode:setVisible(next: !anyTabs);
			midSplit:setVisible(next: anyTabs);
			navBar:setVisible(next: anyTabs);
			app:requestUiRedraw();
		});

		vm:hasSearchResults:collect(onEmit: local Function(Boolean is hasRes){
			openSearchTabBtn:enabled: hasRes;
			openSearchTabWrap:setVisible(next: hasRes);
			app:requestUiRedraw();
		});

		# Cache per-DocTabState rendered pages and MarkdownViews so tab switches/reorders preserve scroll state.
		local Array of DocTabState is renderedTabs: Array();
		local Array of Node is renderedPages: Array();
		local Array of MarkdownView is renderedMdViews: Array();
		local MarkdownView is dummyMd: MarkdownView();
		local BoolEmitter is tintColorEmojiEmitter: BoolEmitter(initial: !vm:fullColorEmoji:current());
		vm:fullColorEmoji:collect(onEmit: local Function(Boolean is full){
			tintColorEmojiEmitter:emit(value: !full);
			app:requestUiRedraw();
		});

		local Function of Node is pageForTab: local Function(DocTabState is st){
			local Int is existing: -1;
			local Int is i: 0;
			while({ i < renderedTabs:length() }, {
				if({ renderedTabs:get(index: i) == st }, {
					existing: i;
				});
				i: i + 1;
			});
			if({ existing >= 0 }, {
				return renderedPages:get(index: existing);
			});

			if({ st:kind == DocTabKind:SEARCH }, {
				local Node is sp: SearchResultsTabView():build(
					query: st:searchQuery,
					hits: st:searchHits,
					onOpenHit: local Function(SearchHit is hit){
						vm:openInNewTab(targetId: hit:targetId);
					}
				);
				renderedTabs:add(item: st);
				renderedPages:add(item: sp);
				renderedMdViews:add(item: dummyMd);
				return sp;
			});

			local MarkdownView is mv: MarkdownView();
			mv: MarkdownView(
				markdown: st:markdown,
				markdownTheme: MarkdownTheme(),
				scrollable: true,
				tintColorEmoji: tintColorEmojiEmitter,
				canResolveLink: local Function of Boolean(String is target){
					return vm:canResolveLinkFromDir(target: target, baseDir: st:currentDocDir);
				},
				onLinkClick: local Function(String is target){
					vm:followLinkInTab(tab: st, target: target);
				},
				headingIcons: BrowserIcons:shared:headingIconMap()
			);
			st:pendingAnchor:collect(onEmit: local Function(String is anc){
				if({ anc != '' }, {
					mv:setPendingAnchor(anchor: anc);
				});
			});
			renderedTabs:add(item: st);
			renderedPages:add(item: mv as Node);
			renderedMdViews:add(item: mv);
			return mv as Node;
		};

		vm:onTabsChanged: local Function(Array of DocTabState is tabs, Int is selectIdx){
			local Array of String is titles: Array();
			local Array of Node is pages: Array();
			local Int is i: 0;
			while({ i < tabs:length() }, {
				local DocTabState is st: tabs:get(index: i);
				titles:add(item: st:title);
				pages:add(item: pageForTab(st));
				i: i + 1;
			});
			if({ tabs:length() == 0 }, {
				renderedTabs:clear();
				renderedPages:clear();
				renderedMdViews:clear();
			});
			docTabs:setPages(titles: titles, pages: pages, selectedIndex: selectIdx);
			docTabs:applyTheme(theme: theme);
			app:requestUiRedraw();
		};

		vm:onTabTitleChanged: local Function(Int is tabIdx, String is title){
			if({ tabIdx >= 0 && tabIdx < docTabs:tabBar:tabs:length() }, {
				docTabs:tabBar:tabs:get(index: tabIdx):label: title;
				docTabs:tabBar:markLayoutDirty();
				app:requestUiRedraw();
			});
		};

		vm:onTabScrollToAnchor: local Function(Int is tabIdx, String is anchor){
			if({ tabIdx >= 0 && tabIdx < vm:tabs:length() }, {
				local DocTabState is st: vm:tabs:get(index: tabIdx);
				local Int is i: 0;
				while({ i < renderedTabs:length() }, {
					if({ renderedTabs:get(index: i) == st }, {
						renderedMdViews:get(index: i):scrollToAnchor(anchor: anchor);
					});
					i: i + 1;
				});
			});
		};

		local Channel of SearchResultBatch is searchChannel: Channel:bounded(capacity: 4);
		local Channel of String is searchReqChannel: Channel:bounded(capacity: 4);
		local Channel of DocIndex is indexChannel: Channel:bounded(capacity: 4);
		local Channel of String is indexReqChannel: Channel:bounded(capacity: 4);
		local ReadOnly of SuitApp is roApp: ReadOnly(value: app);
		local ReadOnly of BrowserViewModel is roVm: ReadOnly(value: vm);

		# Spawn persistent background workers on ThreadScope (Thread 1) so UI callbacks never call scope:spawn from Thread 3.
		scope:spawn(task: local Function(){
			local Boolean is keepGoing: true;
			while({ keepGoing }, {
				local String is dirToIndex: indexReqChannel:receive(default: '');
				if({ dirToIndex == '' }, {
					keepGoing: false;
				}, {
					local DocIndex is bg: DocIndex();
					bg:indexDirectory(dir: dirToIndex);
					indexChannel:send(item: bg);
					roApp:get():requestUiRedraw();
				});
			});
		});

		scope:spawn(task: local Function(){
			local Boolean is keepGoing: true;
			while({ keepGoing }, {
				local String is q: searchReqChannel:receive(default: '');
				if({ q == '' }, {
					keepGoing: false;
				}, {
					local Array of SearchHit is hits: roVm:get():docIndex:searchHits(query: q, maxResults: 40);
					searchChannel:send(item: SearchResultBatch(hasQuery: true, query: q, hits: hits));
					roApp:get():requestUiRedraw();
				});
			});
		});

		vm:onShutdown: {
			indexReqChannel:send(item: '');
			searchReqChannel:send(item: '');
		};

		vm:searchingActive:collect(onEmit: local Function(Boolean is active){
			searchInput:setEnabled(next: !active);
			searchingLabel:setVisible(next: active);
			if({ active }, {
				openSearchTabBtn:enabled: false;
				openSearchTabWrap:setVisible(next: false);
			});
			indexProgress:setVisible(next: vm:indexingActive:current() || vm:searchingActive:current());
			app:requestUiRedraw();
		});

		local SearchCardView is cardView: SearchCardView();

		vm:searchExpanded:collect(onEmit: local Function(Boolean is expanded){
			if({ !expanded }, {
				searchGridPanel:sizePt: 42.0;
			}, {
				if({ searchGridPanel:sizePt < 200.0 }, {
					searchGridPanel:sizePt: 220.0;
				});
			});
			leftPane:markLayoutDirty();
			app:requestUiRedraw();
		});

		vm:onSearchUpdated: local Function(Array of SearchHit is hits, Boolean is hasQuery){
			local Array of Node is cards: Array();
			if({ hasQuery }, {
				if({ hits:length() == 0 }, {
					cards:add(item: Label(text: BrowserStrings:NO_MATCHES_LABEL, muted: true) as Node);
				}, {
					local Int is i: 0;
					while({ i < hits:length() }, {
						local SearchHit is h: hits:get(index: i);
						cards:add(item: cardView:compact(
							hit: h,
							onOpenHit: local Function(SearchHit is clicked){
								vm:openInNewTab(targetId: clicked:targetId);
							}
						));
						i: i + 1;
					});
				});
			});
			searchCardsCol:setChildren(children: cards);
			searchCardsCol:applyTheme(theme: theme);
			leftPane:markLayoutDirty();
			app:requestUiRedraw();
		};

		searchInput:onSubmit: local Function(String is val){
			local String is q: vm:prepareSearch(query: val);
			if({ q != '' }, {
				searchReqChannel:send(item: q);
			});
		};
		searchInput:onChange: local Function(String is next){
			vm:onSearchInputChanged(text: next);
		};

		local Function is openProjectAsync: local Function(String is dirPath){
			local String is normDir: vm:prepareOpenDirectory(dirPath: dirPath);
			if({ normDir != '' }, {
				indexReqChannel:send(item: normDir);
			});
		};

		welcome:syncRecent(recentDirs: vm:recentStore:entries, onPickRecent: openProjectAsync);

		local FileDialog is dirDlg: FileDialog(
			title: BrowserStrings:OPEN_PROJECT_DIALOG_TITLE,
			open: vm:dirDialogOpen,
			directoryMode: BoolEmitter(initial: true),
			initialDir: '.',
			onSelect: local Function(Array of String is paths){
				if({ paths:length() > 0 }, {
					openProjectAsync(paths:get(index: 0));
				});
			}
		);
		dirDlg:applyTheme(theme: theme);
		app:addDialog(dlg: dirDlg);

		local Dialog is aboutDlg: AboutDialogView:build(
			open: vm:aboutDialogOpen,
			theme: theme,
			onClose: { app:requestUiRedraw(); }
		);
		aboutDlg:applyTheme(theme: theme);
		app:addDialog(dlg: aboutDlg);

		local BrowserMenuBar is topMenus: BrowserMenuBar:build(
			onOpenProject: {
				vm:dirDialogOpen:emit(value: true);
				app:requestUiRedraw();
			},
			onCloseProject: {
				vm:closeProject();
			},
			onExit: {
				vm:shutdown();
				app:stop();
			},
			onThemePreset: local Function(ThemePreset is preset){
				vm:applyThemePreset(preset: preset);
			},
			onToggleFullColorEmoji: {
				vm:toggleFullColorEmoji();
			},
			onAbout: {
				vm:aboutDialogOpen:emit(value: true);
				app:requestUiRedraw();
			},
			isDark: vm:isDarkTheme(),
			fullColorEmoji: vm:fullColorEmoji:current()
		);
		topMenus:syncRecent(recentDirs: vm:recentStore:entries, onPickRecent: openProjectAsync);
		topMenus:closeProjectEntry:enabled: vm:hasTabs:current();
		vm:hasTabs:collect(onEmit: local Function(Boolean is anyTabs){
			topMenus:closeProjectEntry:enabled: anyTabs;
		});
		vm:onRecentUpdated: local Function(Array of String is dirs){
			topMenus:syncRecent(recentDirs: dirs, onPickRecent: openProjectAsync);
			welcome:syncRecent(recentDirs: dirs, onPickRecent: openProjectAsync);
			welcome:rootNode:applyTheme(theme: theme);
		};

		local ZStack is centerStack: ZStack(children: Array([
			welcome:rootNode,
			midSplit as Node
		]));

		local Tooltip is tipOverlay: Tooltip();
		local MenuContext is ctxMenu: MenuContext();
		ctxMenu:registerShared();

		local Column is root: Column(
			gapPt: 0.0,
			flexFlags: Array([false, false, true, false, false, false]),
			children: Array([
				topMenus:menuBar as Node,
				navBar as Node,
				centerStack as Node,
				bottomBar as Node,
				tipOverlay as Node,
				ctxMenu as Node
			])
		);
		tipOverlay:setTarget(root: root);
		root:applyTheme(theme: theme);
		app:setRoot(root: root);
		app:setTheme(theme: theme);
		app:setMenuBar(menuBar: topMenus:menuBar);

		local Function is syncThemes: local Function(ThemePreset is preset){
			vm:applyThemePreset(preset: preset);
			root:applyTheme(theme: theme);
			dirDlg:applyTheme(theme: theme);
			aboutDlg:applyTheme(theme: theme);
			app:setTheme(theme: theme);
			app:requestUiRedraw();
		};
		# Re-bind View -> Theme items through syncThemes
		topMenus:menuBar:menus:get(index: 1):children:get(index: 0):children:get(index: 0):onSelect: { syncThemes(ThemePreset:LIGHT); };
		topMenus:menuBar:menus:get(index: 1):children:get(index: 0):children:get(index: 1):onSelect: { syncThemes(ThemePreset:DARK); };

		app:onBeforeRenderUi: local Function(Int is w, Int is h, Float is _scale){
			ctxMenu:viewportW: w;
			ctxMenu:viewportH: h;

			local Float is maxProgPt: ((w as Float) / 4.0) / theme:sizes:uiScaleFactor;
			if({ maxProgPt < 40.0 }, { maxProgPt: 40.0; });
			if({ indexProgress:maxWidthPt != maxProgPt }, {
				indexProgress:maxWidthPt: maxProgPt;
				indexProgress:markLayoutDirty();
			});

			local DocIndex is completed: indexChannel:tryReceive(default: DocIndex());
			if({ completed:rootDir != '' }, {
				vm:applyCompletedIndex(completed: completed);
			});
			local SearchResultBatch is sBatch: searchChannel:tryReceive(default: SearchResultBatch());
			if({ sBatch:hasQuery }, {
				vm:applySearchResults(hits: sBatch:hits, query: sBatch:query, hasQuery: true);
			});
			if({ indexProgress:visible }, {
				app:requestUiRedraw();
			});
			vm:pollWatcher();
		};

		if({ initialDir != '' }, {
			openProjectAsync(initialDir);
		});

		return app;
	}
}
