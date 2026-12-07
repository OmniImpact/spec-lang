#! Package spectoolkit:view
#! Pure declarative MVVM View for [SpecToolkit], binding [BrowserViewModel]
#! to [SuitApp], [BrowserMenuBar], Back/Forward [Bar], shrink-wrapped search cards + [TreeView],
#! multi-tab [DocTabsHost], [WelcomeView], and bottom status [Bar] with indeterminate [ProgressBar].

Class of SuitView, BrowserHost is BrowserView{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'fabric', [Color, ThemePreset]],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'stitch', SuitView],
		['base', 'scrap', [Dialog, TabEdge]],
		['base', 'wardrobe', [TableView, TreeView, TreeNode]],
		['base', 'wardrobe', 'file', FileDialog],
		['spectoolkit', 'util', [BrowserIcons, BrowserStrings]],
		['spectoolkit', 'model', [DocTabState, SearchHit]],
		['spectoolkit', 'viewmodel', [BrowserHost, BrowserViewModel]],
		['spectoolkit', 'view', [AboutDialogView, BrowserMenuBar, BrowserWorkers, DocTabsHost, SearchCardView, WelcomeView]]
	];

	BrowserViewModel is vm: BrowserViewModel();
	SuitApp is app: SuitApp();
	Theme is theme: Theme();
	DocTabsHost is tabsHost: DocTabsHost();
	BrowserWorkers is workers: BrowserWorkers();
	TreeView is projectTree: TreeView();
	Column is searchCardsCol: Column();
	GridFlexV is leftPane: GridFlexV();
	BrowserMenuBar is topMenus: BrowserMenuBar();
	WelcomeView is welcome: WelcomeView();
	SearchCardView is cardView: SearchCardView();

	local Function of Node is buildOpenSearchTabWrap(Button is openSearchTabBtn){
		local Node is wrap: ZStack(children: Array([
			openSearchTabBtn as Node,
			Padding(
				left: 6.0,
				right: 6.0,
				top: 4.0,
				bottom: 4.0,
				child: Center(child: Icon(svg: BrowserIcons:shared:openTab, sizePt: 11.0))
			) as Node
		])) as Node;
		wrap:setVisible(next: false);
		return wrap;
	}

	local Function of Node is buildSearchHeader(TextInput is searchInput, Node is openSearchTabWrap){
		Row(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([searchInput as Node, openSearchTabWrap])
		) as Node
	}

	local Function is openProjectAsync(String is dirPath){
		local String is normDir: vm:prepareOpenDirectory(dirPath: dirPath);
		if { normDir != '' } then {
			workers:requestIndex(dir: normDir);
			vm:prepareLint(dirPath: normDir);
			workers:requestLint(dir: normDir);
			vm:prepareUnitDiscovery(dirPath: normDir);
			workers:requestUnitDiscovery(dir: normDir);
		}
	}

	replace Function is onTreeUpdated(Array of TreeNode is roots){
		projectTree:setRoots(roots: roots);
		app:requestUiRedraw();
	}

	replace Function is onSearchUpdated(Array of SearchHit is hits, Boolean is hasQuery){
		local Array of Node is cards: Array();
		if { hasQuery } then {
			if { hits:length() == 0 } then {
				cards:add(item: Label(text: BrowserStrings:NO_MATCHES_LABEL, muted: true) as Node);
			} else {
				local Int is i: 0;
				while { i < hits:length() } {
					local SearchHit is h: hits:get(index: i);
					cards:add(item: cardView:compact(
						hit: h,
						onOpenHit: local Function(SearchHit is clicked){
							vm:openInNewTab(targetId: clicked:targetId);
						}
					));
					i: i + 1;
				}
			}
		}
		searchCardsCol:setChildren(children: cards);
		searchCardsCol:applyTheme(theme: theme);
		leftPane:markLayoutDirty();
		app:requestUiRedraw();
	}

	replace Function is onRecentUpdated(Array of String is dirs){
		local Function is pickRecent: local Function(String is d){
			openProjectAsync(dirPath: d);
		};
		topMenus:syncRecent(recentDirs: dirs, onPickRecent: pickRecent);
		welcome:syncRecent(recentDirs: dirs, onPickRecent: pickRecent);
		welcome:rootNode:applyTheme(theme: theme);
	}

	replace Function is onScrollToAnchor(String is anchor){}

	replace Function is onTabsChanged(Array of DocTabState is tabs, Int is selectIdx){
		tabsHost:syncTabs(tabs: tabs, selectIdx: selectIdx);
	}

	replace Function is onTabTitleChanged(Int is tabIdx, String is title){
		tabsHost:updateTabTitle(tabIdx: tabIdx, title: title);
	}

	replace Function is onTabScrollToAnchor(Int is tabIdx, String is anchor){
		tabsHost:scrollTabToAnchor(tabIdx: tabIdx, anchor: anchor);
	}

	replace Function is onRedraw(){
		app:requestUiRedraw();
	}

	replace Function is onShutdown(){
		workers:shutdown();
	}

	## Builds and wires the [SuitApp] shell around [vm] inside [scope].
	Function of SuitApp is build(
		BrowserViewModel is vm,
		ThreadScope is scope,
		String is initialDir: ''
	){
		:vm: vm;
		theme: vm:theme;
		app: SuitApp(
			title: BrowserStrings:APP_TITLE,
			width: 1120,
			height: 740,
			minWidth: 760,
			minHeight: 520,
			centerOnOpen: true,
			useVulkan: false,
			iconSvg: BrowserIcons:shared:appIcon
		);
		:vm:bindHost(host: :);

		local TabContainer is docTabs: tabsHost:build(vm: :vm, app: app, theme: theme, workers: workers);

		local ProgressBar is indexProgress: ProgressBar(
			indeterminate: true,
			minWidthPt: 60.0,
			maxWidthPt: 180.0,
			heightPt: 10.0,
			tooltip: BrowserStrings:INDEXING_TOOLTIP
		);
		indexProgress:setVisible(next: false);

		local Bar is navBar: Bar(
			leftText: :vm:navTitle,
			rightText: :vm:indexSummary,
			leftWidgets: Array([
				Button(
					label: BrowserStrings:BTN_BACK,
					compact: true,
					enabled: :vm:canBack,
					padXPt: 8.0,
					padYPt: 2.0,
					onClick: { :vm:goBack(); }
				) as Node,
				Button(
					label: BrowserStrings:BTN_FORWARD,
					compact: true,
					enabled: :vm:canForward,
					padXPt: 8.0,
					padYPt: 2.0,
					onClick: { :vm:goForward(); }
				) as Node
			]),
			drawTopBorder: false,
			drawBottomBorder: true,
			visible: :vm:hasTabs
		);

		local Bar is bottomBar: Bar(
			leftText: :vm:statusText,
			rightWidgets: Array([indexProgress as Node]),
			drawTopBorder: true,
			drawBottomBorder: false
		);

		:vm:indexingActive:collect(onEmit: local Function(Boolean is _active){
			indexProgress:setVisible(next: :vm:indexingActive:current() || :vm:searchingActive:current());
			app:requestUiRedraw();
		});

		projectTree: TreeView(
			roots: Array(),
			showBorder: true,
			showBackground: true,
			onSelect: local Function(TreeNode is node){
				:vm:openInNewTab(targetId: node:id);
			}
		);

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
			tooltip: BrowserStrings:OPEN_SEARCH_TAB_TOOLTIP,
			onClick: { :vm:openSearchResultsTab(); }
		);
		local Node is openSearchTabWrap: buildOpenSearchTabWrap(openSearchTabBtn: openSearchTabBtn);
		local Node is searchHeader: buildSearchHeader(searchInput: searchInput, openSearchTabWrap: openSearchTabWrap);

		local Label is searchingLabel: Label(
			text: BrowserStrings:SEARCHING_LABEL,
			muted: true,
			visible: :vm:searchingActive
		);

		searchCardsCol: Column(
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
		leftPane: GridFlexV(
			panels: Array([
				searchGridPanel,
				GridFlexPanel(child: projectTree, minSizePt: 120.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);

		local ProgressBar is lintProgress: ProgressBar(
			indeterminate: true,
			heightPt: 6.0,
			visible: :vm:lintingActive
		);
		local TableView is lintBreakdownTable: TableView(
			columns: Array([BrowserStrings:LINT_BREAKDOWN_COL_TYPE, BrowserStrings:LINT_BREAKDOWN_COL_COUNT]),
			colWidthsPt: Array([110.0, 64.0]),
			rows: :vm:lintBreakdownRows,
			flexCol: 0,
			maxCellLines: 1,
			sortable: false,
			emptyText: '',
			minWidthPt: 0.0,
			heightPt: 0.0
		);
		local Panel is lintBreakdownWrap: Panel(
			child: lintBreakdownTable,
			paddingPt: 0.0,
			visible: :vm:hasLintReport
		);
		local Button is openLintBtn: Button(
			label: BrowserStrings:LINT_OPEN_ANALYSIS,
			compact: true,
			enabled: :vm:hasLintReport,
			onClick: { :vm:openLintAnalysisTab(); }
		);
		local Panel is lintSection: Panel(
			child: Column(
				gapPt: 6.0,
				crossAlign: Align:STRETCH,
				children: Array([
					Label(text: BrowserStrings:LINT_SECTION_TITLE, bold: true) as Node,
					Label(text: :vm:lintSummary, muted: true, wrap: true) as Node,
					lintProgress as Node,
					lintBreakdownWrap as Node,
					openLintBtn as Node
				])
			),
			paddingPt: 8.0
		);
		local ProgressBar is unitProgress: ProgressBar(
			indeterminate: true,
			heightPt: 6.0,
			visible: :vm:unitRunning
		);
		local Button is openUnitBtn: Button(
			label: BrowserStrings:UNIT_OPEN_RUNNER,
			compact: true,
			enabled: :vm:hasUnitSuites,
			onClick: { :vm:openTestRunnerTab(); }
		);
		local Panel is unitSection: Panel(
			child: Column(
				gapPt: 6.0,
				crossAlign: Align:STRETCH,
				children: Array([
					Label(text: BrowserStrings:UNIT_SECTION_TITLE, bold: true) as Node,
					Label(text: :vm:unitSummary, muted: true, wrap: true) as Node,
					unitProgress as Node,
					openUnitBtn as Node
				])
			),
			paddingPt: 8.0
		);
		local Column is codeTabPage: Column(
			gapPt: 8.0,
			crossAlign: Align:STRETCH,
			children: Array([lintSection as Node, unitSection as Node])
		);
		local TabContainer is leftTabs: TabContainer(
			titles: Array([BrowserStrings:TAB_DOCS, BrowserStrings:TAB_CODE]),
			pages: Array([leftPane as Node, codeTabPage as Node]),
			edge: TabEdge:TOP,
			closable: false,
			draggable: false,
			useBackgroundSurface: true,
			contentPaddingPt: 4.0
		);

		:vm:onLintBreakdownChange: local Function(){
			lintBreakdownTable:setRows(next: :vm:lintBreakdownRows);
			if { :vm:lintBreakdownRows:length() >= 4 } then {
				lintBreakdownTable:setCellTextTintKind(row: 0, col: 1, tintKind: if({ :vm:lintReport:warnings > 0 }, { -1 }, { 1 }));
				lintBreakdownTable:setCellTextTintKind(row: 1, col: 1, tintKind: if({ :vm:lintReport:notices > 0 }, { 2 }, { 1 }));
				lintBreakdownTable:setCellTextTintKind(row: 2, col: 1, tintKind: 3);
				lintBreakdownTable:setCellTextTintKind(row: 3, col: 1, tintKind: 0);
			}
			lintBreakdownTable:markLayoutDirty();

			local Int is dotArgb: 0;
			if { :vm:hasLintReport:current() } then {
				local Theme is th: leftTabs:activeTheme;
				local Boolean is isDarkBg: th:foreground:background:fill:baseColorA():luminance() > 0.5;
				if { :vm:lintReport:broken > 0 } then {
					local Color is c: th:tints:alert:baseColorA();
					local Color is adj: if({ isDarkBg }, { c:saturate(amount: 0.45):lighten(amount: 0.32) }, { c:saturate(amount: 0.45):darken(amount: 0.48) });
					dotArgb: adj:toArgb();
				} else {
					if { :vm:lintReport:warnings > 0 } then {
						local Color is c: th:tints:negative:baseColorA();
						local Color is adj: if({ isDarkBg }, { c:saturate(amount: 0.45):lighten(amount: 0.32) }, { c:saturate(amount: 0.45):darken(amount: 0.48) });
						dotArgb: adj:toArgb();
					} else {
						if { :vm:lintReport:notices > 0 } then {
							local Color is c: th:tints:neutral:baseColorA();
							local Color is adj: if({ isDarkBg }, { c:saturate(amount: 0.45):lighten(amount: 0.32) }, { c:saturate(amount: 0.45):darken(amount: 0.48) });
							dotArgb: adj:toArgb();
						}
					}
				}
			}
			leftTabs:setTabDot(idx: 1, argbColor: dotArgb);
		};

		:vm:onRequestLint: local Function(String is dir){
			workers:requestLint(dir: dir);
		};
		:vm:onRequestUnitDiscovery: local Function(String is dir){
			workers:requestUnitDiscovery(dir: dir);
		};

		:vm:onProjectFilesChanged: local Function(String is changedPath){
			if { changedPath:sEndsWith(suffix: '.spec') && :vm:docIndex:rootDir != '' } then {
				local String is projRoot: :vm:docIndex:rootDir;
				if { :vm:lintingActive:current() } then {
					:vm:pendingLintRefresh: true;
				} else {
					:vm:prepareLint(dirPath: projRoot);
					workers:requestLint(dir: projRoot);
				}
				if { :vm:unitDiscoveringActive || :vm:unitRunning:current() } then {
					:vm:pendingUnitRefresh: true;
				} else {
					:vm:refreshUnitDiscovery(dirPath: projRoot);
					workers:requestUnitDiscovery(dir: projRoot);
				}
			}
		};

		local GridFlexH is midSplit: GridFlexH(
			panels: Array([
				GridFlexPanel(child: leftTabs, sizePt: 230.0, minSizePt: 190.0, maxSizePt: 520.0, flex: false),
				GridFlexPanel(child: docTabs, minSizePt: 240.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);
		midSplit:setVisible(next: false);

		local Function is pickRecent: local Function(String is d){
			openProjectAsync(dirPath: d);
		};

		welcome: WelcomeView:build(
			recentDirs: :vm:recentStore:entries,
			onOpenProject: {
				:vm:dirDialogOpen:emit(value: true);
				app:requestUiRedraw();
			},
			onPickRecent: pickRecent
		);
		welcome:rootNode:setVisible(next: true);

		:vm:hasSearchResults:collect(onEmit: local Function(Boolean is hasRes){
			openSearchTabBtn:enabled: hasRes;
			openSearchTabWrap:setVisible(next: hasRes);
			app:requestUiRedraw();
		});

		workers:start(scope: scope, app: app, vm: :vm);

		:vm:searchingActive:collect(onEmit: local Function(Boolean is active){
			searchInput:setEnabled(next: !active);
			if { active } then {
				openSearchTabBtn:enabled: false;
				openSearchTabWrap:setVisible(next: false);
			}
			indexProgress:setVisible(next: :vm:indexingActive:current() || :vm:searchingActive:current());
			app:requestUiRedraw();
		});

		:vm:searchExpanded:collect(onEmit: local Function(Boolean is expanded){
			if { !expanded } then {
				searchGridPanel:sizePt: 42.0;
			} else {
				if { searchGridPanel:sizePt < 200.0 } then {
					searchGridPanel:sizePt: 220.0;
				}
			}
			leftPane:markLayoutDirty();
			app:requestUiRedraw();
		});

		searchInput:onSubmit: local Function(String is val){
			local String is q: :vm:prepareSearch(query: val);
			if { q != '' } then {
				workers:requestSearch(query: q);
			}
		};
		searchInput:onChange: local Function(String is next){
			:vm:onSearchInputChanged(text: next);
		};

		welcome:syncRecent(recentDirs: :vm:recentStore:entries, onPickRecent: pickRecent);

		local FileDialog is dirDlg: FileDialog(
			title: BrowserStrings:OPEN_PROJECT_DIALOG_TITLE,
			open: :vm:dirDialogOpen,
			directoryMode: BoolEmitter(initial: true),
			initialDir: '.',
			onSelect: local Function(Array of String is paths){
				if { paths:length() > 0 } then {
					openProjectAsync(dirPath: paths:get(index: 0));
				}
			}
		);
		dirDlg:applyTheme(theme: theme);
		app:addDialog(dlg: dirDlg);

		local Dialog is aboutDlg: AboutDialogView:build(
			open: :vm:aboutDialogOpen,
			theme: theme,
			onClose: { app:requestUiRedraw(); }
		);
		aboutDlg:applyTheme(theme: theme);
		app:addDialog(dlg: aboutDlg);

		local Array of Function is onThemeSyncSlot: Array();
		local Array of Function is onScaleSyncSlot: Array();
		topMenus: BrowserMenuBar:build(
			onOpenProject: {
				:vm:dirDialogOpen:emit(value: true);
				app:requestUiRedraw();
			},
			onCloseProject: {
				:vm:closeProject();
			},
			onExit: {
				:vm:shutdown();
				app:stop();
			},
			onThemePreset: local Function(ThemePreset is preset){
				if { onThemeSyncSlot:length() > 0 } then {
					local Function is syncFn: onThemeSyncSlot:get(index: 0);
					syncFn(preset);
				} else {
					:vm:applyThemePreset(preset: preset);
				}
			},
			onUiScale: local Function(Float is scale){
				if { onScaleSyncSlot:length() > 0 } then {
					local Function is syncFn: onScaleSyncSlot:get(index: 0);
					syncFn(scale);
				} else {
					:vm:applyUiScale(scale: scale);
				}
			},
			onToggleFullColorEmoji: {
				:vm:toggleFullColorEmoji();
			},
			onAbout: {
				:vm:aboutDialogOpen:emit(value: true);
				app:requestUiRedraw();
			},
			isDark: :vm:isDarkTheme(),
			uiScale: :vm:uiScale,
			fullColorEmoji: :vm:fullColorEmoji:current()
		);
		topMenus:syncRecent(recentDirs: :vm:recentStore:entries, onPickRecent: pickRecent);
		topMenus:closeProjectEntry:enabled: :vm:hasTabs:current();
		:vm:hasTabs:collect(onEmit: local Function(Boolean is anyTabs){
			welcome:rootNode:setVisible(next: !anyTabs);
			midSplit:setVisible(next: anyTabs);
			topMenus:closeProjectEntry:enabled: anyTabs;
			app:requestUiRedraw();
		});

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

		onThemeSyncSlot:add(item: local Function(ThemePreset is preset){
			:vm:applyThemePreset(preset: preset);
			root:applyTheme(theme: theme);
			dirDlg:applyTheme(theme: theme);
			aboutDlg:applyTheme(theme: theme);
			app:setTheme(theme: theme);
			app:requestUiRedraw();
		});
		onScaleSyncSlot:add(item: local Function(Float is scale){
			:vm:applyUiScale(scale: scale);
			root:applyTheme(theme: theme);
			root:markLayoutDirty();
			dirDlg:applyTheme(theme: theme);
			aboutDlg:applyTheme(theme: theme);
			app:setTheme(theme: theme);
			app:requestUiRedraw();
		});

		app:onBeforeRenderUi: local Function(Int is w, Int is h, Float is _scale){
			ctxMenu:viewportW: w;
			ctxMenu:viewportH: h;

			local Float is maxProgPt: ((w as Float) / 4.0) / theme:sizes:uiScaleFactor;
			if { maxProgPt < 40.0 } then { maxProgPt: 40.0; }
			if { indexProgress:maxWidthPt != maxProgPt } then {
				indexProgress:maxWidthPt: maxProgPt;
				indexProgress:markLayoutDirty();
			}

			workers:poll(vm: :vm);
			if { indexProgress:visible } then {
				app:requestUiRedraw();
			}
			:vm:pollWatcher();
		};

		if { initialDir != '' } then {
			openProjectAsync(dirPath: initialDir);
		}

		return app;
	}
}
