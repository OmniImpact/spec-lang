#! Package spectoolkit:view
#! Manages the [TabContainer] and per-[DocTabState] rendered page cache for [BrowserView],
#! preserving scroll state across tab switches, reorders, and title/anchor updates.

Class of SuitView is DocTabsHost{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'stitch', SuitView],
		['base', 'scrap', TabEdge],
		['base', 'wardrobe', [MarkdownView, MarkdownTheme]],
		['spectoolkit', 'util', BrowserIcons],
		['spectoolkit', 'model', [DocTabKind, DocTabState, SearchHit]],
		['spectoolkit', 'viewmodel', BrowserViewModel],
		['spectoolkit', 'view', [BrowserWorkers, LintAnalysisTabView, SearchResultsTabView, TestRunnerTabView]]
	];

	BrowserViewModel is vm: BrowserViewModel();
	SuitApp is app: SuitApp();
	Theme is theme: Theme();
	BrowserWorkers is workers: BrowserWorkers();
	TabContainer is docTabs: TabContainer();
	BoolEmitter is tintColorEmojiEmitter: BoolEmitter(initial: true);

	Array of DocTabState is renderedTabs: Array();
	Array of Node is renderedPages: Array();
	Array of MarkdownView is renderedMdViews: Array();
	MarkdownView is dummyMd: MarkdownView();

	## Configures the [TabContainer] and binds it to [vm], [app], and [theme].
	Function of TabContainer is build(BrowserViewModel is vm, SuitApp is app, Theme is theme, BrowserWorkers is workers: BrowserWorkers()){
		:vm: vm;
		:app: app;
		:theme: theme;
		:workers: workers;
		tintColorEmojiEmitter: BoolEmitter(initial: !vm:fullColorEmoji:current());

		vm:fullColorEmoji:collect(onEmit: local Function(Boolean is full){
			tintColorEmojiEmitter:emit(value: !full);
			:app:requestUiRedraw();
		});

		docTabs: TabContainer(
			edge: TabEdge:TOP,
			closable: true,
			draggable: true,
			useBackgroundSurface: true,
			contentPaddingPt: 0.0,
			onTabChange: local Function(Int is idx){
				:vm:selectTab(index: idx);
			},
			onCloseTab: local Function(Int is idx){
				:vm:closeTab(index: idx);
			},
			onReorder: local Function(Int is fromIdx, Int is toIdx){
				:vm:reorderTab(fromIdx: fromIdx, toIdx: toIdx);
			}
		);
		return docTabs;
	}

	local Function of Node is pageForTab(DocTabState is st){
		local Int is existing: -1;
		local Int is i: 0;
		while { i < renderedTabs:length() } {
			if { renderedTabs:get(index: i) == st } then {
				existing: i;
			}
			i: i + 1;
		}
		if { existing >= 0 } then {
			return renderedPages:get(index: existing);
		}

		if { st:kind == DocTabKind:SEARCH } then {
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
		}

		if { st:kind == DocTabKind:LINT } then {
			local Node is lp: LintAnalysisTabView():build(report: st:lintReport);
			renderedTabs:add(item: st);
			renderedPages:add(item: lp);
			renderedMdViews:add(item: dummyMd);
			return lp;
		}

		if { st:kind == DocTabKind:TEST_RUNNER } then {
			local Node is tp: TestRunnerTabView():build(
				rootDir: st:projectRoot,
				suites: st:unitSuites,
				vm: vm,
				workers: workers,
				app: app
			);
			renderedTabs:add(item: st);
			renderedPages:add(item: tp);
			renderedMdViews:add(item: dummyMd);
			return tp;
		}

		local MarkdownView is mv: MarkdownView(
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
			if { anc != '' } then {
				mv:setPendingAnchor(anchor: anc);
			}
		});
		renderedTabs:add(item: st);
		renderedPages:add(item: mv as Node);
		renderedMdViews:add(item: mv);
		return mv as Node;
	}

	## Synchronizes the tab strip and cached pages with [tabs] and [selectIdx].
	Function is syncTabs(Array of DocTabState is tabs, Int is selectIdx){
		# Prune cached pages whose DocTabState was closed or replaced
		local Int is ci: renderedTabs:length() - 1;
		while { ci >= 0 } {
			local DocTabState is cachedSt: renderedTabs:get(index: ci);
			local Boolean is stillPresent: false;
			local Int is ti: 0;
			while { ti < tabs:length() } {
				if { tabs:get(index: ti) == cachedSt } then { stillPresent: true; }
				ti: ti + 1;
			}
			if { !stillPresent } then {
				renderedTabs:removeAt(index: ci);
				renderedPages:removeAt(index: ci);
				renderedMdViews:removeAt(index: ci);
			}
			ci: ci - 1;
		}

		local Array of String is titles: Array();
		local Array of Node is pages: Array();
		local Int is i: 0;
		while { i < tabs:length() } {
			local DocTabState is st: tabs:get(index: i);
			titles:add(item: st:title);
			pages:add(item: pageForTab(st: st));
			i: i + 1;
		}
		if { tabs:length() == 0 } then {
			renderedTabs:clear();
			renderedPages:clear();
			renderedMdViews:clear();
		}
		docTabs:setPages(titles: titles, pages: pages, selectedIndex: selectIdx);
		docTabs:applyTheme(theme: theme);
		app:requestUiRedraw();
	}

	## Updates the visible tab title at [tabIdx] to [title].
	Function is updateTabTitle(Int is tabIdx, String is title){
		if { tabIdx >= 0 && tabIdx < docTabs:tabBar:tabs:length() } then {
			docTabs:tabBar:tabs:get(index: tabIdx):label: title;
			docTabs:tabBar:markLayoutDirty();
			app:requestUiRedraw();
		}
	}

	## Scrolls the rendered [MarkdownView] for [tabIdx] to [anchor].
	Function is scrollTabToAnchor(Int is tabIdx, String is anchor){
		if { tabIdx >= 0 && tabIdx < vm:tabs:length() } then {
			local DocTabState is st: vm:tabs:get(index: tabIdx);
			local Int is i: 0;
			while { i < renderedTabs:length() } {
				if { renderedTabs:get(index: i) == st } then {
					renderedMdViews:get(index: i):scrollToAnchor(anchor: anchor);
				}
				i: i + 1;
			}
		}
	}
}
