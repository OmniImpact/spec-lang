#! Package specdocbrowser:view
#! Pure declarative MVVM View for [SpecDocBrowser], binding [BrowserViewModel]
#! to [SuitApp], [BrowserMenuBar], Back/Forward [Bar], shrink-wrapped search + [TreeView],
#! [MarkdownView], and bottom status [Bar] with 1/4-width indeterminate [ProgressBar].

Class is BrowserView{
	replace [String] is namespace: ['specdocbrowser', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', 'thread', [ThreadScope, Channel, ReadOnly]],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'suit', 'layout', [Node, Column, GridFlexPanel, GridFlexH, GridFlexV]],
		['base', 'scrap', [Bar, Button, Dialog, MenuContext, Panel, ProgressBar, TextEditUtil, TextInput, Tooltip]],
		['base', 'wardrobe', [ListView, MarkdownView, MarkdownTheme, TreeView, TreeNode]],
		['base', 'wardrobe', 'file', FileDialog],
		['specdocbrowser', 'util', [BrowserIcons, BrowserStrings]],
		['specdocbrowser', 'model', SearchResultBatch],
		['specdocbrowser', 'index', DocIndex],
		['specdocbrowser', 'viewmodel', BrowserViewModel],
		['specdocbrowser', 'view', [AboutDialogView, BrowserMenuBar]]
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
			iconSvg: BrowserIcons:APP_ICON_SVG
		);
		local Theme is theme: vm:theme;
		vm:onRedraw: { app:requestUiRedraw(); };

		local TextEditUtil is teUtil: TextEditUtil:shared;
		teUtil:osWriteClipboard: local Function(String is txt){
			app:setClipboard(text: txt);
		};

		local Button is backBtn: Button(
			label: '← Back',
			compact: true,
			enabled: false,
			padXPt: 8.0,
			padYPt: 2.0,
			onClick: { vm:goBack(); }
		);
		local Button is forwardBtn: Button(
			label: 'Forward →',
			compact: true,
			enabled: false,
			padXPt: 8.0,
			padYPt: 2.0,
			onClick: { vm:goForward(); }
		);
		vm:canBack:collect(onEmit: local Function(Boolean is enabled){
			backBtn:enabled: enabled;
			app:requestUiRedraw();
		});
		vm:canForward:collect(onEmit: local Function(Boolean is enabled){
			forwardBtn:enabled: enabled;
			app:requestUiRedraw();
		});

		local ProgressBar is indexProgress: ProgressBar(
			indeterminate: true,
			minWidthPt: 60.0,
			maxWidthPt: 180.0,
			heightPt: 10.0,
			tooltip: 'Indexing project documentation...'
		);
		indexProgress:setVisible(next: false);

		local Bar is navBar: Bar(
			leftText: vm:navTitle:current(),
			rightText: vm:indexSummary:current(),
			leftWidgets: Array([backBtn as Node, forwardBtn as Node]),
			drawTopBorder: false,
			drawBottomBorder: true
		);
		local Bar is bottomBar: Bar(
			leftText: vm:statusText:current(),
			rightWidgets: Array([indexProgress as Node]),
			drawTopBorder: true,
			drawBottomBorder: false
		);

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

		local MarkdownView is mdView: MarkdownView();
		mdView: MarkdownView(
			markdown: vm:markdownText,
			markdownTheme: MarkdownTheme(),
			scrollable: true,
			canResolveLink: local Function of Boolean(String is target){
				return vm:canResolveLink(target: target);
			},
			onLinkClick: local Function(String is target){
				vm:followLink(target: target);
			}
		);
		vm:pendingAnchor:collect(onEmit: local Function(String is anc){
			if({ anc != '' }, {
				mdView:setPendingAnchor(anchor: anc);
			});
		});
		vm:onScrollToAnchor: local Function(String is anc){
			mdView:scrollToAnchor(anchor: anc);
		};

		local TreeView is projectTree: TreeView(
			roots: Array(),
			showBorder: true,
			showBackground: true,
			onSelect: local Function(TreeNode is node){
				vm:navigateToId(targetId: node:id, recordHistory: true);
			}
		);
		vm:onTreeUpdated: local Function(Array of TreeNode is roots){
			projectTree:setRoots(roots: roots);
			app:requestUiRedraw();
		};

		local ListView is searchList: ListView(
			items: Array(),
			showBorder: false,
			heightPt: 130.0,
			onSelect: local Function(Int is idx){
				vm:selectSearchResult(index: idx);
			}
		);
		local TextInput is searchInput: TextInput(
			placeholder: BrowserStrings:SEARCH_PLACEHOLDER,
			clearable: true
		);
		local Column is searchAreaCol: Column(
			gapPt: 4.0,
			flexFlags: Array([false, true]),
			children: Array([searchInput as Node, searchList as Node])
		);
		local Panel is searchBox: Panel(child: searchAreaCol, paddingPt: 4.0);
		local GridFlexPanel is searchGridPanel: GridFlexPanel(
			child: searchBox,
			sizePt: 38.0,
			minSizePt: 38.0,
			maxSizePt: 260.0,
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

		local Channel of SearchResultBatch is searchChannel: Channel:bounded(capacity: 4);
		local Channel of String is searchReqChannel: Channel:bounded(capacity: 4);
		local Channel of DocIndex is indexChannel: Channel:bounded(capacity: 4);
		local Channel of String is indexReqChannel: Channel:bounded(capacity: 4);
		local ReadOnly of SuitApp is roApp: ReadOnly(value: app);
		local ReadOnly of DocIndex is roIdx: ReadOnly(value: vm:docIndex);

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
					local Array of String is hits: roIdx:get():search(query: q, maxResults: 40);
					local Array of String is labels: Array();
					local Array of String is targets: Array();
					if({ hits:length() < 2 }, {
						labels:add(item: '(No matches)');
						targets:add(item: '');
					}, {
						local Int is i: 0;
						while({ i + 1 < hits:length() }, {
							labels:add(item: hits:get(index: i));
							targets:add(item: hits:get(index: i + 1));
							i: i + 2;
						});
					});
					searchChannel:send(item: SearchResultBatch(hasQuery: true, labels: labels, targetIds: targets));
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
			indexProgress:setVisible(next: vm:indexingActive:current() || vm:searchingActive:current());
			app:requestUiRedraw();
		});

		vm:onSearchUpdated: local Function(Array of String is labels, Boolean is hasQuery){
			searchList:setItems(next: labels);
			searchList:setSelectedIndex(index: -1);
			if({ !hasQuery }, {
				searchGridPanel:sizePt: 38.0;
			}, {
				if({ searchGridPanel:sizePt < 170.0 }, {
					searchGridPanel:sizePt: 190.0;
				});
			});
			leftPane:markLayoutDirty();
			app:requestUiRedraw();
		};
		searchInput:onSubmit: local Function(String is val){
			local String is q: val:trim();
			if({ q == '' }, {
				vm:runSearch(query: '');
			}, {
				vm:searchingActive:emit(value: true);
				searchList:setItems(next: Array(['Searching...']));
				searchList:setSelectedIndex(index: -1);
				if({ searchGridPanel:sizePt < 170.0 }, {
					searchGridPanel:sizePt: 190.0;
				});
				leftPane:markLayoutDirty();
				app:requestUiRedraw();
				searchReqChannel:send(item: q);
			});
		};
		searchInput:onChange: local Function(String is next){
			if({ next:trim() == '' && !vm:searchingActive:current() }, {
				vm:runSearch(query: '');
			});
		};
		local Function is openProjectAsync: local Function(String is dirPath){
			local String is normDir: vm:prepareOpenDirectory(dirPath: dirPath);
			if({ normDir != '' }, {
				indexReqChannel:send(item: normDir);
			});
		};

		local FileDialog is dirDlg: FileDialog(
			title: 'Open Project Directory',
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
			onExit: {
				vm:shutdown();
				app:stop();
			},
			onThemePreset: local Function(ThemePreset is preset){
				vm:applyThemePreset(preset: preset);
			},
			onAbout: {
				vm:aboutDialogOpen:emit(value: true);
				app:requestUiRedraw();
			}
		);
		topMenus:syncRecent(recentDirs: vm:recentStore:entries, onPickRecent: openProjectAsync);
		vm:onRecentUpdated: local Function(Array of String is dirs){
			topMenus:syncRecent(recentDirs: dirs, onPickRecent: openProjectAsync);
		};

		local GridFlexH is midSplit: GridFlexH(
			panels: Array([
				GridFlexPanel(child: leftPane, sizePt: 180.0, minSizePt: 180.0, maxSizePt: 480.0, flex: false),
				GridFlexPanel(child: mdView, minSizePt: 240.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);

		local Tooltip is tipOverlay: Tooltip();
		local MenuContext is ctxMenu: MenuContext();
		ctxMenu:registerShared();

		local Column is root: Column(
			gapPt: 0.0,
			flexFlags: Array([false, false, true, false, false, false]),
			children: Array([
				topMenus:menuBar as Node,
				navBar as Node,
				midSplit as Node,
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
				vm:applySearchResults(labels: sBatch:labels, targetIds: sBatch:targetIds, hasQuery: true);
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
