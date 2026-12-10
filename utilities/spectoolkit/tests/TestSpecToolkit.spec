#! specunit: suite
#! Thorough unit & integration tests for SpecToolkit MVVM, parser, binary index,
#! navigation history, recent store, search, anchor scrolling, and pure views.

Class of SpecUnitTest, IBrowserHost is TestSpecToolkit{
	replace [String] is namespace: ['spectoolkit', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'tooling', 'unit', [SpecUnitBatchRunner, SpecUnitCaseResult, SpecUnitProtocol, SpecUnitSuiteOutcome, SpecUnitSuiteWork]],
		['base', 'tooling', 'lint', [LintFileResult, LintIssue, LintReport, LintRunner]],
		['base', 'sys', [as File(), as Dir(), as Path()]],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', [Array, Map]],
		['base', 'signal', TextEmitter],
		['base', 'fabric', ThemePreset],
		['base', 'suit', SuitApp],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Size]],
		['base', 'wardrobe', [MarkdownView, MarkdownTheme, TreeNode]],
		['spectoolkit', 'model', [DocSymbol, DocFileEntry, DocTabKind, DocTabState, NavHistory, SearchHit, SearchHitKind, SuiteDocSummary]],
		['spectoolkit', 'util', [BrowserStrings, RecentHistoryStore, SettingsStore]],
		['spectoolkit', 'index', [DocParser, DocIndex, DocMarkdownRenderer, DocSearchRanker]],
		['spectoolkit', 'coordinator', [BrowserCoordinator, LintAnalysisCoordinator, TestRunnerCoordinator]],
		['spectoolkit', 'coordinator', 'interfaces', IBrowserHost],
		['spectoolkit', 'view', [BrowserView, MultiCheckDropdown, SearchResultsTabView, WelcomeView]]
	];

	replace [Str] is testGroup: ['utilities', 'spectoolkit'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Int is scrolledIdx: -1;
	String is scrolledAnc: '';

	replace Function is onTreeUpdated(Array of TreeNode is _roots){}
	replace Function is onSearchUpdated(Array of SearchHit is _hits, Boolean is _hasQuery){}
	replace Function is onRecentUpdated(Array of String is _dirs){}
	replace Function is onScrollToAnchor(String is _anchor){}
	replace Function is onTabsChanged(Array of DocTabState is _tabs, Int is _selectIdx){}
	replace Function is onTabTitleChanged(Int is _tabIdx, String is _title){}
	replace Function is onTabScrollToAnchor(Int is tabIdx, String is anchor){
		scrolledIdx: tabIdx;
		scrolledAnc: anchor;
	}
	replace Function is onRedraw(){}
	replace Function is onShutdown(){}

	## Verifies DocParser extracts package names, symbols, paramNames, primary headers,
	## Markdown links, and DOCS.md @before/@after anchor blocks.
	Function is testDocParserSpecAndAnchors(){
		local String is lf: String:fromCodePoint(code: 10);
		local DocParser is parser: ();

		local String is sampleSpec: '''#! Package demo:core
#! Demo class summary.

Class is Widget{
	## Runs [loop] for [count] steps.
	Function of Boolean is runSteps(Int is count, Loop is loop){
		return true;
	}
}''';

		local DocFileEntry is fe: parser:parseSpecFile(filePath: '/tmp/Widget.spec', content: sampleSpec);
		Assert:areEqualString('demo:core', fe:packageName);
		Assert:areEqualString('Demo class summary.', fe:summary);
		Assert:areEqualInt(2, fe:symbols:length());

		local DocSymbol is clsSym: fe:symbols:get(index: 0);
		Assert:areEqualString('class', clsSym:kind);
		Assert:areEqualString('Widget', clsSym:name);

		local DocSymbol is fnSym: fe:symbols:get(index: 1);
		Assert:areEqualString('method', fnSym:kind);
		Assert:areEqualString('runSteps', fnSym:name);
		Assert:areEqualString('demo:core:Widget:runSteps', fnSym:qualifiedName);
		Assert:areEqualInt(2, fnSym:paramNames:length());
		Assert:areEqualString('count', fnSym:paramNames:get(index: 0));
		Assert:areEqualString('loop', fnSym:paramNames:get(index: 1));

		local String is mdWithHdr: "# Primary Title{{lf}}{{lf}}See [Guide](guide.md#sec) and [Ext](https://example.com).";
		Assert:areEqualString('Primary Title', parser:extractPrimaryHeader(content: mdWithHdr));
		local Array of String is links: parser:extractMarkdownLinks(content: mdWithHdr);
		Assert:areEqualInt(1, links:length());
		Assert:areEqualString('guide.md', links:get(index: 0));

		local Map of String is bef: [:];
		local Map of String is aft: [:];
		local String is docsSrc: '''<!-- @before demo:core:Widget:runSteps -->
Before note.
<!-- @after demo:core:Widget:runSteps -->
After example.
<!-- @end -->''';
		parser:parseDocsAnchors(content: docsSrc, beforeAnchors: bef, afterAnchors: aft);
		Assert:areEqualString('Before note.', bef:getString(key: 'demo:core:Widget:runSteps'));
		Assert:areEqualString('After example.', aft:getString(key: 'demo:core:Widget:runSteps'));

		# @after without @end should stop before section dividers / headings outside fences
		local Map of String is bef2: [:];
		local Map of String is aft2: [:];
		local String is docsSectionSrc: '''<!-- @after demo:core:Widget:runSteps -->
```spec
# comment inside fence
runSteps();
```

---

## Next Section
Should not leak into after anchor.''';
		parser:parseDocsAnchors(content: docsSectionSrc, beforeAnchors: bef2, afterAnchors: aft2);
		local String is gotAfter: aft2:getString(key: 'demo:core:Widget:runSteps');
		Assert:isTrue(gotAfter:sContains(needle: 'runSteps();'));
		Assert:isFalse(gotAfter:sContains(needle: 'Next Section'));

		# Backtick-delineated inline (`...`) and multi-line (```...```) code in docblocks
		local String is codeDocSrc: '''#! Package demo:core
Class is CodeSample{
	## Uses [items] and `[items]` inline:
	## ```spec
	## local [String] is items: [];
	## ```
	Function is demo(String is items){
	}
}''';
		local DocFileEntry is codeFe: parser:parseSpecFile(filePath: 'demo/core/CodeSample.spec', content: codeDocSrc);
		local DocMarkdownRenderer is renderer: ();
		local Map of String is symPaths: ['String': 'String.spec'];
		local String is rendered: renderer:renderSpecFile(
			rootDir: '',
			filePath: 'demo/core/CodeSample.spec',
			fe: codeFe,
			packagesByName: [:],
			filesByPath: [:],
			specPathBySymbol: symPaths
		);
		Assert:isTrue(rendered:sContains(needle: '[items](#@arg:L'));
		Assert:isTrue(rendered:sContains(needle: '`[items]`'));
		Assert:isTrue(rendered:sContains(needle: 'local [String] is items: [];'));
	}

	## Verifies DocIndex indexes a real package, round-trips the v4 binary cache,
	## builds primary-header TreeNodes, resolves cross-refs, and formats search anchors.
	Function is testDocIndexBinaryCacheAndCrossRefs(){
		local DocIndex is idx: ();
		idx:indexDirectory(dir: 'utilities/spectoolkit');
		Assert:isTrue(idx:packageCount() >= 1);
		Assert:isTrue(idx:specFileCount() >= 1);
		Assert:isTrue(idx:symbolCount() >= 1);
		Assert:isTrue(fileExists(path: 'utilities/spectoolkit/.specdoc.idx'));

		# Anchored DOCS.md blocks from parent/sibling package should render alongside inline docblocks
		local String is docIndexMd: idx:renderSpecFileMarkdown(filePath: normalize(path: 'utilities/spectoolkit/src/index/DocIndex.spec'));
		Assert:isTrue(docIndexMd:sContains(needle: 'v4 binary cache'));

		# Reload from binary cache into a fresh DocIndex
		local DocIndex is reloaded: ();
		reloaded:rootDir: normalize(path: 'utilities/spectoolkit');
		Assert:isTrue(reloaded:loadBinaryIndex());
		Assert:isTrue(reloaded:filesByPath:keys():length() >= 1);

		local Array of TreeNode is roots: idx:buildTreeNodes();
		Assert:isTrue(roots:length() >= 1);

		# Search for navigateToId should yield a symbol result with #navigatetoid anchor
		local Array of String is hits: idx:search(query: 'navigateToId', maxResults: 10);
		Assert:isTrue(hits:length() >= 2);
		local Boolean is foundAnchor: false;
		local Int is hi: 1;
		while { hi < hits:length() } {
			if { hits:get(index: hi):sContains(needle: '#navigatetoid') } then {
				foundAnchor: true;
			}
			hi: hi + 2;
		}
		Assert:isTrue(foundAnchor);

		# Package markdown should contain clickable links to .spec files
		local String is pkgMd: idx:renderPackageMarkdown(pkgName: 'spectoolkit:model');
		Assert:isTrue(pkgMd:sContains(needle: '(NavHistory.spec)'));
	}

	## Verifies NavHistory back/forward stacks and RecentHistoryStore deduplication + 10-item cap.
	Function is testNavHistoryAndRecentStore(){
		local NavHistory is nav: ();
		Assert:isFalse(nav:canGoBack());
		Assert:isFalse(nav:canGoForward());

		nav:visit(nextId: 'md:a.md');
		nav:visit(nextId: 'md:b.md');
		nav:visit(nextId: 'md:c.md');
		Assert:isTrue(nav:canGoBack());
		Assert:isFalse(nav:canGoForward());

		Assert:areEqualString('md:b.md', nav:goBack());
		Assert:isTrue(nav:canGoForward());
		Assert:areEqualString('md:a.md', nav:goBack());
		Assert:isFalse(nav:canGoBack());
		Assert:areEqualString('md:b.md', nav:goForward());

		# Visiting a new node clears forwardStack
		nav:visit(nextId: 'md:d.md');
		Assert:isFalse(nav:canGoForward());
		Assert:areEqualString('md:d.md', nav:currentId);

		# RecentHistoryStore ignores nonexistent dirs and deduplicates valid ones
		local RecentHistoryStore is store: (appName: 'spectoolkit_test', fileName: 'recent_test.txt');
		Assert:isFalse(store:record(dirPath: '/nonexistent/path/xyz_123'));
		Assert:isTrue(store:record(dirPath: 'utilities/spectoolkit'));
		Assert:isTrue(store:record(dirPath: 'stdlib/src/base/core'));
		Assert:isTrue(store:record(dirPath: 'utilities/spectoolkit'));
		Assert:areEqualInt(2, store:entries:length());
		Assert:areEqualString(normalize(path: 'utilities/spectoolkit'), store:entries:get(index: 0));
	}

	## Verifies BrowserCoordinator navigation, search, link resolution, and pure BrowserView/MarkdownView layout.
	Function is testBrowserCoordinatorAndViews(){
		local BrowserCoordinator is vm: ();
		Assert:areEqualString(BrowserStrings:INITIAL_NAV_TITLE, vm:navTitle:current());
		Assert:isTrue(vm:openProjectSync(dirPath: 'stdlib/src/base/core'));
		Assert:isFalse(vm:indexingActive:current());
		Assert:isTrue(vm:canResolveLink(target: 'DOCS.md'));
		Assert:isFalse(vm:canResolveLink(target: 'DOES_NOT_EXIST.md'));

		vm:followLink(target: 'DOCS.md');
		Assert:isTrue(vm:canBack:current());
		Assert:areEqualString('base:core Symbol Guides', vm:navTitle:current());

		vm:goBack();
		Assert:isTrue(vm:canForward:current());
		Assert:areEqualString('base:core', vm:navTitle:current());

		vm:runSearch(query: 'sSplit');
		Assert:isTrue(vm:searchTargetIds:length() >= 1);
		vm:selectSearchResult(index: 0);
		Assert:isTrue(vm:pendingAnchor:current() != '' || vm:navTitle:current() != 'base:core');

		# MarkdownView renders and measures cleanly with nested lists and headings
		local String is lf: String:fromCodePoint(code: 10);
		local MarkdownView is mv: (
			markdown: TextEmitter(initial: "# Heading One{{lf}}- Item 1{{lf}}  - Subitem A{{lf}}{{lf}}## Target Section"),
			markdownTheme: MarkdownTheme(),
			scrollable: true
		);
		local Size is sz: mv:measure(c: Constraints(minW: 0, maxW: 600, minH: 0, maxH: 400));
		mv:arrange(bounds: Rect(x: 0, y: 0, width: sz:width, height: sz:height));
		Assert:isTrue(mv:scrollToAnchor(anchor: 'target-section'));

		# Pure BrowserView builds cleanly inside ThreadScope
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local SuitApp is app: BrowserView():build(vm: vm, scope: scope);
				Assert:areEqualString(BrowserStrings:APP_TITLE, app:title);
				vm:shutdown();
			}
		);
	}

	## Verifies DocSearchRanker weights exact/prefix matches, headline levels, function names,
	## and file term frequency, and orders DocIndex:search results by descending score.
	Function is testSearchRankingOrder(){
		local DocSearchRanker is r: ();
		Assert:isTrue(r:scoreField(haystack: 'navigateToId', lowToken: 'navigatetoid', baseWeight: 100) > r:scoreField(haystack: 'navigateToIdHelper', lowToken: 'navigatetoid', baseWeight: 100));
		Assert:isTrue(r:scoreField(haystack: 'navigateToIdHelper', lowToken: 'navigatetoid', baseWeight: 100) > r:scoreField(haystack: 'my_navigateToId', lowToken: 'navigatetoid', baseWeight: 100));
		Assert:isTrue(r:headingWeight(level: 1) > r:headingWeight(level: 2));
		Assert:isTrue(r:headingWeight(level: 2) > r:headingWeight(level: 3));
		Assert:isTrue(r:scoreTermFrequency(searchTextLower: 'spec spec spec', lowToken: 'spec') > r:scoreTermFrequency(searchTextLower: 'spec', lowToken: 'spec'));

		local DocIndex is idx: ();
		idx:indexDirectory(dir: 'utilities/spectoolkit');
		local Array of String is hits: idx:search(query: 'navigateToId', maxResults: 10);
		Assert:isTrue(hits:length() >= 2);
		# Top hit should be the exact method BrowserCoordinator:navigateToId
		Assert:isTrue(hits:get(index: 0):sContains(needle: 'navigateToId'));
		Assert:isTrue(hits:get(index: 1):sContains(needle: '#navigatetoid'));
	}

	## Verifies opening utilities/spectoolkit and rendering every guide, package, and .spec file.
	Function is testOpenSpecToolkitAllNodes(){
		local BrowserCoordinator is vm: ();
		Assert:isTrue(vm:openProjectSync(dirPath: 'utilities/spectoolkit'));
		local MarkdownView is mv: (
			markdown: vm:markdownText,
			markdownTheme: MarkdownTheme(),
			scrollable: true,
			canResolveLink: local Function of Boolean(String is target){ return vm:canResolveLink(target: target); },
			onLinkClick: local Function(String is target){ vm:followLink(target: target); }
		);
		local Array of TreeNode is roots: vm:docIndex:buildTreeNodes();
		local Int is ri: 0;
		while { ri < roots:length() } {
			local TreeNode is grp: roots:get(index: ri);
			local Int is ci: 0;
			while { ci < grp:children:length() } {
				local TreeNode is ch: grp:children:get(index: ci);
				vm:navigateToId(targetId: ch:id, recordHistory: true);
				local Size is sz: mv:measure(c: Constraints(minW: 0, maxW: 700, minH: 0, maxH: 500));
				mv:arrange(bounds: Rect(x: 0, y: 0, width: sz:width, height: sz:height));
				local Int is gi: 0;
				while { gi < ch:children:length() } {
					local TreeNode is sub: ch:children:get(index: gi);
					vm:navigateToId(targetId: sub:id, recordHistory: true);
					local Size is ssz: mv:measure(c: Constraints(minW: 0, maxW: 700, minH: 0, maxH: 500));
					mv:arrange(bounds: Rect(x: 0, y: 0, width: ssz:width, height: ssz:height));
					gi: gi + 1;
				}
				ci: ci + 1;
			}
			ri: ri + 1;
		}
		vm:shutdown();
	}

	## Verifies SettingsStore persists and reloads Light/Dark theme presets.
	Function is testSettingsStoreThemePersistence(){
		local String is tmpPath: '/tmp/spectoolkit_settings_test.json';
		local SettingsStore is store: (overridePath: tmpPath);
		store:saveThemePreset(preset: ThemePreset:DARK);
		local SettingsStore is reloadedDark: (overridePath: tmpPath);
		reloadedDark:loadThemePreset();
		Assert:areEqualString('dark', reloadedDark:themeName);

		store:saveThemePreset(preset: ThemePreset:LIGHT);
		local SettingsStore is reloadedLight: (overridePath: tmpPath);
		reloadedLight:loadThemePreset();
		Assert:areEqualString('light', reloadedLight:themeName);
	}

	## Verifies SettingsStore persists and reloads UI scale while preserving theme preset.
	Function is testSettingsStoreScalePersistence(){
		local String is tmpPath: '/tmp/spectoolkit_scale_test.json';
		local SettingsStore is store: (overridePath: tmpPath);
		store:saveThemePreset(preset: ThemePreset:DARK);
		store:saveUiScale(scale: 1.35);

		local SettingsStore is reloaded: (overridePath: tmpPath);
		reloaded:loadThemePreset();
		local Float is s: reloaded:loadUiScale();
		Assert:areEqualString('dark', reloaded:themeName);
		Assert:isTrue(s > 1.34 && s < 1.36);
	}

	## Verifies SearchHit context snippets, DocIndex:searchHits kinds, WelcomeView, SearchResultsTabView, and DocTabState.
	Function is testSearchHitsCardsTabsAndWelcome(){
		local DocSearchRanker is r: ();
		local Array of String is toks: Array(['loop']);
		local String is snip: r:extractContextSnippet(
			rawText: 'The standard library provides a clean loop construct for iterating arrays.',
			tokens: toks,
			wordsBefore: 2,
			wordsAfter: 3
		);
		Assert:isTrue(snip:sContains(needle: 'clean loop construct for iterating'));

		local DocIndex is idx: ();
		idx:indexDirectory(dir: 'utilities/spectoolkit');
		local Array of SearchHit is hits: idx:searchHits(query: 'navigateToId', maxResults: 10);
		Assert:isTrue(hits:length() >= 1);
		local SearchHit is topHit: hits:get(index: 0);
		Assert:isTrue(topHit:kind == SearchHitKind:METHOD);
		Assert:isTrue(topHit:iconSvg != '');
		Assert:isTrue(topHit:fullSnippet != '');
		Assert:isTrue(topHit:targetId:sContains(needle: '#navigatetoid'));

		# SearchResultsTabView and SearchCardFactory render and measure cleanly
		local Node is tabPage: SearchResultsTabView():build(
			query: 'navigateToId',
			hits: hits,
			onOpenHit: local Function(SearchHit is _h){}
		);
		local Size is tabSz: tabPage:measure(c: Constraints(minW: 0, maxW: 600, minH: 0, maxH: 400));
		Assert:isTrue(tabSz:width > 0);
		Assert:isTrue(tabSz:height > 0);

		# WelcomeView builds and measures cleanly with recent dirs
		local WelcomeView is wv: WelcomeView:build(
			recentDirs: Array(['utilities/spectoolkit']),
			onOpenProject: {},
			onPickRecent: local Function(String is _d){}
		);
		local Size is wSz: wv:rootNode:measure(c: Constraints(minW: 0, maxW: 800, minH: 0, maxH: 600));
		Assert:isTrue(wSz:width > 0);
		Assert:isTrue(wSz:height > 0);

		# DocTabState holds independent per-tab navigation state
		local DocTabState is dt: (kind: DocTabKind:DOC, title: 'README.md', currentDocDir: 'utilities/spectoolkit');
		dt:history:visit(nextId: 'md:utilities/spectoolkit/README.md');
		dt:history:visit(nextId: 'md:utilities/spectoolkit/DOCS.md');
		Assert:isTrue(dt:history:canGoBack());
		Assert:areEqualString('md:utilities/spectoolkit/README.md', dt:history:goBack());

		# Hoisted tab state in BrowserCoordinator
		local BrowserCoordinator is tabVm: ();
		Assert:isFalse(tabVm:hasTabs:current());
		Assert:isFalse(tabVm:hasSearchResults:current());
		Assert:isFalse(tabVm:searchExpanded:current());
		Assert:isTrue(tabVm:openProjectSync(dirPath: 'utilities/spectoolkit'));
		Assert:isTrue(tabVm:hasTabs:current());
		Assert:areEqualInt(1, tabVm:tabs:length());
		tabVm:runSearch(query: 'navigateToId');
		Assert:isTrue(tabVm:hasSearchResults:current());
		Assert:isTrue(tabVm:searchExpanded:current());
		tabVm:openSearchResultsTab();
		Assert:areEqualInt(2, tabVm:tabs:length());
		tabVm:closeTab(index: 1);
		Assert:areEqualInt(1, tabVm:tabs:length());
		tabVm:closeTab(index: 0);
		Assert:isTrue(tabVm:hasTabs:current());
		Assert:areEqualInt(1, tabVm:tabs:length());
		tabVm:closeProject();
		Assert:isFalse(tabVm:hasTabs:current());
		tabVm:shutdown();
	}

	## Verifies BrowserCoordinator search prep, tab deduplication, reordering, link resolution, and per-tab history.
	Function is testBrowserCoordinatorTabsLinksAndSearch(){
		local BrowserCoordinator is vm: ();
		Assert:isTrue(vm:openProjectSync(dirPath: 'utilities/spectoolkit'));
		Assert:areEqualInt(1, vm:tabs:length());

		# prepareSearch trims whitespace, clears on empty, and activates searchExpanded on query
		Assert:areEqualString('', vm:prepareSearch(query: '   '));
		Assert:isFalse(vm:searchingActive:current());
		Assert:areEqualString('BrowserView', vm:prepareSearch(query: '  BrowserView  '));
		Assert:isTrue(vm:searchingActive:current());
		Assert:isTrue(vm:searchExpanded:current());

		vm:runSearch(query: 'BrowserView');
		vm:onSearchInputChanged(text: '');
		Assert:isFalse(vm:hasSearchResults:current());
		Assert:isFalse(vm:searchExpanded:current());

		# openInNewTab opens a second tab and deduplicates repeated opens of the same target
		local String is docTarget: "md:{{normalize(path: 'utilities/spectoolkit/DOCS.md')}}";
		vm:openInNewTab(targetId: docTarget);
		Assert:areEqualInt(2, vm:tabs:length());
		Assert:areEqualInt(1, vm:activeTabIndex);
		Assert:areEqualString('spectoolkit Symbol Guides', vm:navTitle:current());

		# Opening same doc with #anchor reuses tab 1 and fires onTabScrollToAnchor
		scrolledIdx: -1;
		scrolledAnc: '';
		vm:bindHost(host: :);
		vm:openInNewTab(targetId: "{{docTarget}}#architecture");
		Assert:areEqualInt(2, vm:tabs:length());
		Assert:areEqualInt(1, scrolledIdx);
		Assert:areEqualString('architecture', scrolledAnc);

		# Reordering swaps tab 1 -> 0 and preserves activeTabIndex
		vm:reorderTab(fromIdx: 1, toIdx: 0);
		Assert:areEqualInt(0, vm:activeTabIndex);
		Assert:areEqualString('spectoolkit Symbol Guides', vm:tabs:get(index: 0):title);

		# Per-tab navigation history stays independent across tabs
		vm:selectTab(index: 1);
		Assert:areEqualString('SpecToolkit', vm:navTitle:current());
		Assert:isFalse(vm:canBack:current());
		vm:followLink(target: 'DOCS.md');
		Assert:isTrue(vm:canBack:current());
		vm:goBack();
		Assert:areEqualString('SpecToolkit', vm:navTitle:current());
		Assert:isTrue(vm:canForward:current());

		# External and missing links update statusText without mutating history
		vm:followLink(target: 'https://example.com');
		Assert:isTrue(vm:statusText:current():sContains(needle: 'External link:'));
		vm:followLink(target: 'NO_SUCH_FILE_XYZ.md');
		Assert:isTrue(vm:statusText:current():sContains(needle: 'Target not found:'));

		# Closing the last tab while a project is open re-opens the default README tab
		vm:closeTab(index: 1);
		Assert:areEqualInt(1, vm:tabs:length());
		vm:closeTab(index: 0);
		Assert:areEqualInt(1, vm:tabs:length());
		Assert:isTrue(vm:hasTabs:current());
		Assert:areEqualString('SpecToolkit', vm:tabs:get(index: 0):title);

		# Closing the project clears tabs/project state and returns to startup screen
		vm:closeProject();
		Assert:areEqualInt(0, vm:tabs:length());
		Assert:isFalse(vm:hasTabs:current());
		Assert:areEqualString('', vm:projectDir);

		vm:shutdown();
	}

	## Verifies DocIndex excludes `Class of SpecUnitTest` files from documentation indexing.
	Function is testDocIndexExcludesSpecUnitTest(){
		local DocIndex is idx: ();
		idx:indexDirectory(dir: 'utilities/spectoolkit');
		local Array of SearchHit is hits: idx:searchHits(query: 'testSettingsStoreScalePersistence', maxResults: 10);
		Assert:areEqualInt(0, hits:length());
	}

	## Verifies LintAnalysisCoordinator indexing, rule/file filtering, displayPath, and preview state.
	Function is testLintAnalysisCoordinatorAndFiltering(){
		local LintReport is rep: (rootDir: 'utilities/spectoolkit');
		local LintFileResult is f1: (path: 'utilities/spectoolkit/src/SpecToolkit.spec');
		local LintIssue is iss1: (line: 10, message: 'Warn msg', isWarning: true);
		iss1:ruleId: 'r1';
		iss1:ruleName: 'Rule One';
		local LintIssue is iss2: (line: 20, message: 'Notice msg', isWarning: false);
		iss2:ruleId: 'r2';
		iss2:ruleName: 'Rule Two';
		f1:issues:add(item: iss1);
		f1:issues:add(item: iss2);
		f1:warningCount: 1;
		f1:noticeCount: 1;
		local LintFileResult is f2: (path: 'utilities/spectoolkit/src/Broken.spec');
		f2:broken: true;
		f2:syntaxErrors:add(item: 'Unexpected token');
		rep:fileResults:add(item: f1);
		rep:fileResults:add(item: f2);
		rep:files: 1;
		rep:warnings: 1;
		rep:notices: 1;
		rep:broken: 1;

		local LintAnalysisCoordinator is lvm: (report: rep);
		Assert:areEqualString('src/SpecToolkit.spec', lvm:displayPath(fullPath: 'utilities/spectoolkit/src/SpecToolkit.spec'));
		Assert:areEqualInt(3, lvm:ruleNames:length());
		Assert:areEqualInt(2, lvm:fileDisplayNames:length());

		# All rules and files enabled -> 3 rows
		lvm:rebuildFiltered(ruleChecked: Array([true, true, true]), fileChecked: Array([true, true]));
		Assert:areEqualInt(3, lvm:tableRows:length());

		# Filter to only Rule One -> 1 row
		lvm:rebuildFiltered(ruleChecked: Array([true, false, false]), fileChecked: Array([true, true]));
		Assert:areEqualInt(1, lvm:tableRows:length());
		Assert:areEqualString(BrowserStrings:LINT_SEV_WARNING, lvm:tableRows:get(index: 0):get(index: 0));
		Assert:areEqualString('Rule One', lvm:tableRows:get(index: 0):get(index: 1));

		# Selecting row 0 loads source preview and returns line 10
		local Int is lineNum: lvm:selectRow(idx: 0);
		Assert:areEqualInt(10, lineNum);
		Assert:isTrue(lvm:hasPreview:current());
		Assert:isTrue(lvm:codeText:current():sContains(needle: 'Class is SpecToolkit'));
		lvm:closePreview();
		Assert:isFalse(lvm:hasPreview:current());
		Assert:areEqualString(BrowserStrings:LINT_TAB_TITLE, lvm:headerTitleText:current());
	}

	## Verifies TestRunnerCoordinator suite state, progress math, and doc extraction with directive filtering.
	Function is testTestRunnerCoordinatorStateAndDocs(){
		local Array of SpecUnitSuiteWork is suites: Array([
			SpecUnitSuiteWork(path: 'tests/TestSpecToolkit.spec', kind: SpecUnitProtocol:KIND_SUITE, expectedTests: 2),
			SpecUnitSuiteWork(path: 'tests/Other.spec', kind: SpecUnitProtocol:KIND_SUITE, expectedTests: 1)
		]);
		local TestRunnerCoordinator is tvm: (rootDir: 'utilities/spectoolkit', suites: suites);
		local Array of Array of String is rows: tvm:initialTableRows();
		Assert:areEqualInt(2, rows:length());
		Assert:areEqualString(BrowserStrings:UNIT_STATE_PENDING, rows:get(index: 0):get(index: 2));
		Assert:isFalse(tvm:isCompleted(idx: 0));

		local SpecUnitSuiteOutcome is out0: (path: 'tests/TestSpecToolkit.spec', passed: true, testsPassed: 2, testsFailed: 0);
		local Float is frac: tvm:recordOutcome(idx: 0, outcome: out0);
		Assert:isTrue(tvm:isCompleted(idx: 0));
		Assert:isTrue(frac > 0.49 && frac < 0.51);
		Assert:areEqualInt(BrowserStrings:TINT_PASS, tvm:tintKindFor(passed: true));
		Assert:areEqualInt(BrowserStrings:TINT_FAIL, tvm:tintKindFor(passed: false));
		Assert:areEqualString('testFoo', tvm:extractMethodName(caseName: 'TestSuite.testFoo'));
		Assert:areEqualString(BrowserStrings:UNIT_CASE_PASSED, tvm:caseBodyText(cr: SpecUnitCaseResult(name: 'a', passed: true, output: '')));
		Assert:areEqualString(BrowserStrings:UNIT_CASE_FAILED, tvm:caseBodyText(cr: SpecUnitCaseResult(name: 'a', passed: false, output: '')));

		# loadSuiteDocs filters out '#! specunit: suite' while retaining real class & method docs
		local SuiteDocSummary is docs: tvm:loadSuiteDocs(suitePath: 'tests/TestSpecToolkit.spec');
		Assert:isFalse(docs:classDoc:sContains(needle: 'specunit:'));
		Assert:isTrue(docs:classDoc:sContains(needle: 'Thorough unit'));
		Assert:isTrue(docs:methodDocs:get(key: 'testDocIndexExcludesSpecUnitTest', default: ''):sContains(needle: 'SpecUnitTest'));
	}

	## Verifies BrowserCoordinator lint/unit tab flows, stale-discovery guards, and theme/scale/emoji toggles.
	Function is testBrowserCoordinatorLintUnitAndPreferences(){
		local BrowserCoordinator is vm: ();
		Assert:isTrue(vm:openProjectSync(dirPath: 'utilities/spectoolkit'));

		# Lint flow: prepare -> apply -> open tab (deduplicates on second open)
		vm:prepareLint(dirPath: vm:projectDir);
		Assert:isTrue(vm:lintingActive:current());
		local LintReport is rep: (rootDir: vm:projectDir);
		rep:files: 3;
		rep:warnings: 1;
		rep:notices: 2;
		vm:applyCompletedLint(report: rep);
		Assert:isFalse(vm:lintingActive:current());
		Assert:areEqualString('1 warnings · 2 notices (3 files)', vm:lintSummary:current());
		vm:openLintAnalysisTab();
		local Int is tabsAfterLint: vm:tabs:length();
		vm:openLintAnalysisTab();
		Assert:areEqualInt(tabsAfterLint, vm:tabs:length());

		# Unit flow: prepare -> ignore stale dir -> apply matching dir -> open tab (deduplicates)
		vm:prepareUnitDiscovery(dirPath: vm:projectDir);
		Assert:areEqualString(BrowserStrings:UNIT_DISCOVERING, vm:unitSummary:current());
		vm:applyUnitDiscovery(dirPath: '/some/other/dir', suites: Array());
		Assert:areEqualString(BrowserStrings:UNIT_DISCOVERING, vm:unitSummary:current());
		vm:applyUnitDiscovery(dirPath: vm:projectDir, suites: Array([SpecUnitSuiteWork(path: 'tests/TestSpecToolkit.spec')]));
		Assert:areEqualInt(1, vm:unitSuites:length());
		vm:openTestRunnerTab();
		local Int is tabsAfterUnit: vm:tabs:length();
		vm:openTestRunnerTab();
		Assert:areEqualInt(tabsAfterUnit, vm:tabs:length());

		# Scale clamping & emoji toggle
		vm:applyUiScale(scale: 9.0);
		Assert:isTrue(vm:uiScale <= 2.5);
		vm:applyUiScale(scale: 0.1);
		Assert:isTrue(vm:uiScale >= 0.5);
		local Boolean is prevEmoji: vm:fullColorEmoji:current();
		vm:toggleFullColorEmoji();
		Assert:isTrue(vm:fullColorEmoji:current() != prevEmoji);

		# Closing project clears lint & unit state
		vm:closeProject();
		Assert:areEqualString(BrowserStrings:LINT_IDLE, vm:lintSummary:current());
		Assert:areEqualInt(0, vm:unitSuites:length());
		vm:shutdown();
	}

	## Verifies MultiCheckDropdown state mask and BrowserStrings formatting helpers.
	Function is testMultiCheckDropdownAndBrowserStrings(){
		local MultiCheckDropdown is dd: (allLabel: BrowserStrings:LINT_ALL_LINTERS, items: Array(['A', 'B']));
		Assert:isTrue(dd:isAllChecked());
		Assert:isTrue(dd:isItemChecked(itemIndex: 0));
		Assert:areEqualInt(2, dd:checkedItemMask():length());
		Assert:areEqualString('2 warnings · 3 notices (4 files)', BrowserStrings:formatLintTally(warnings: 2, notices: 3, files: 4, broken: 0));
		Assert:areEqualString('5 test suite(s) found', BrowserStrings:formatUnitFound(suites: 5));
		Assert:areEqualString('Running: 2 of 4 (1/1)', BrowserStrings:formatSuiteRunning(done: 2, total: 4, passed: 1, failed: 1));
		Assert:areEqualString('Passed 75%, 3/1', BrowserStrings:formatSuiteDone(passed: 3, failed: 1));
		Assert:areEqualString('None (3)', BrowserStrings:formatDropdownNone(total: 3));
		Assert:areEqualString('2/5 selected', BrowserStrings:formatDropdownCount(count: 2, total: 5));
	}

	## Verifies SpecUnitBatchRunner structured report parsing, escaping, protocol tags, and discovery.
	Function is testSpecUnitBatchRunnerStructuredReportAndDiscovery(){
		Assert:isTrue(SpecUnitProtocol:isDirectiveTag(trimmedLine: 'specunit: suite'));
		Assert:isTrue(SpecUnitProtocol:isDirectiveTag(trimmedLine: 'case: foo'));
		Assert:isFalse(SpecUnitProtocol:isDirectiveTag(trimmedLine: 'Regular doc comment'));

		local SpecUnitBatchRunner is runner: ();
		local SpecUnitSuiteOutcome is out: (path: 'tests/Demo.spec');
		local String is reportText: "CASE\t1\t12\tDemo.testOk\t\nCASE\t0\t5\tDemo.testFail\tline1\\nline2\\tcol\\\\end\nSUMMARY\t1\t1\t17\n";
		local Array of SpecUnitCaseResult is cases: runner:parseStructuredReport(reportText: reportText, outcome: out);
		Assert:areEqualInt(2, cases:length());
		Assert:areEqualInt(1, out:testsPassed);
		Assert:areEqualInt(1, out:testsFailed);
		Assert:isTrue(cases:get(index: 0):passed);
		Assert:areEqualString('Demo.testOk', cases:get(index: 0):name);
		Assert:isFalse(cases:get(index: 1):passed);
		Assert:areEqualString("line1\nline2\tcol\\end", cases:get(index: 1):output);

		local Array of SpecUnitSuiteWork is found: runner:discoverDefaultDirs(root: 'utilities/spectoolkit');
		Assert:isTrue(found:length() >= 1);
	}

	## Verifies LintAnalysisCoordinator builds 1-line context before/after fix previews and applies fixes.
	Function is testLintAnalysisFixPreviewAndApply(){
		local String is tmpFile: '/tmp/spectoolkit_lint_fix_vm.spec';
		local String is sample: "Class is FixDemo{\n\tInt is val: 1;\n\tFunction is bump(){\n\t\t:val: :val + 1;\n\t}\n}\n";
		fileWrite(path: tmpFile, content: sample);

		local LintFileResult is fr: LintRunner():lintFile(path: tmpFile);
		local LintReport is rep: (rootDir: '/tmp');
		rep:files: 1;
		rep:warnings: fr:warningCount;
		rep:notices: fr:noticeCount;
		rep:fileResults:add(item: fr);

		local LintAnalysisCoordinator is vm: (report: rep);
		vm:rebuildFiltered(ruleChecked: Array(), fileChecked: Array());
		Assert:isTrue(vm:tableRows:length() >= 1);

		local Int is lineNum: vm:selectRow(idx: 0);
		Assert:areEqualInt(4, lineNum);
		Assert:isTrue(vm:hasActiveFix());
		local String is beforeText: vm:fixBeforeText:current();
		local String is afterText: vm:fixAfterText:current();
		# 1 line above (Function is bump(){) and 1 line below (})
		Assert:isTrue(beforeText:sContains(needle: "Function is bump(){"));
		Assert:isTrue(beforeText:sContains(needle: ":val: :val + 1;"));
		Assert:isTrue(beforeText:sContains(needle: "\t}"));
		Assert:isTrue(afterText:sContains(needle: "Function is bump(){"));
		Assert:isTrue(afterText:sContains(needle: "\t\tval: :val + 1;"));

		Assert:isTrue(vm:applySelectedFix());
		local String is diskText: fileRead(path: tmpFile, default: '');
		Assert:isTrue(diskText:sContains(needle: "\t\tval: :val + 1;"));
	}

	## Verifies applyCompletedLint and applyUnitDiscovery refresh open LINT and TEST_RUNNER tabs.
	Function is testRealtimeLintAndUnitTabRefresh(){
		local BrowserCoordinator is bvm: ();
		bvm:bindHost(host: :);

		local LintReport is rep1: (rootDir: '/tmp');
		rep1:files: 1;
		rep1:warnings: 2;
		rep1:notices: 1;
		bvm:applyCompletedLint(report: rep1);
		bvm:openLintAnalysisTab();
		Assert:areEqualInt(1, bvm:tabs:length());
		Assert:areEqualInt(2, bvm:tabs:get(index: 0):lintReport:warnings);

		local LintReport is rep2: (rootDir: '/tmp');
		rep2:files: 1;
		rep2:warnings: 0;
		rep2:notices: 0;
		bvm:applyCompletedLint(report: rep2);
		Assert:areEqualInt(0, bvm:tabs:get(index: 0):lintReport:warnings);

		local Array of SpecUnitSuiteWork is suites1: Array([
			SpecUnitSuiteWork(filePath: '/tmp/TestA.spec', testDir: '/tmp', displayName: 'TestA.spec')
		]);
		bvm:prepareUnitDiscovery(dirPath: '/tmp');
		bvm:applyUnitDiscovery(dirPath: '/tmp', suites: suites1);
		bvm:openTestRunnerTab();
		Assert:areEqualInt(2, bvm:tabs:length());
		Assert:areEqualInt(1, bvm:tabs:get(index: 1):unitSuites:length());

		bvm:unitHasRun: true;
		local Array of SpecUnitSuiteWork is suites2: Array([
			SpecUnitSuiteWork(filePath: '/tmp/TestA.spec', testDir: '/tmp', displayName: 'TestA.spec'),
			SpecUnitSuiteWork(filePath: '/tmp/TestB.spec', testDir: '/tmp', displayName: 'TestB.spec')
		]);
		bvm:refreshUnitDiscovery(dirPath: '/tmp');
		bvm:applyUnitDiscovery(dirPath: '/tmp', suites: suites2);
		Assert:areEqualInt(2, bvm:tabs:get(index: 1):unitSuites:length());
		Assert:isTrue(bvm:unitAutoRunPending);
	}
}
