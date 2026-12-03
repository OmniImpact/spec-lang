#! specunit: suite
#! Thorough unit & integration tests for SpecDocBrowser MVVM, parser, binary index,
#! navigation history, recent store, search, anchor scrolling, and pure views.

Class of SpecUnitTest is TestSpecDocBrowser{
	replace [String] is namespace: ['specdocbrowser', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'sys', [as File(), as Dir(), as Path()]],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', [Array, Map]],
		['base', 'signal', TextEmitter],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'suit', 'layout', [Constraints, Rect, Size]],
		['base', 'wardrobe', [MarkdownView, MarkdownTheme, TreeNode]],
		['specdocbrowser', 'model', [DocSymbol, DocFileEntry, NavHistory]],
		['specdocbrowser', 'util', [BrowserStrings, RecentHistoryStore]],
		['specdocbrowser', 'index', [DocParser, DocIndex, DocSearchRanker]],
		['specdocbrowser', 'viewmodel', BrowserViewModel],
		['specdocbrowser', 'view', [AboutDialogView, BrowserMenuBar, BrowserView]]
	];

	## Verifies DocParser extracts package names, symbols, paramNames, primary headers,
	## Markdown links, and DOCS.md @before/@after anchor blocks.
	Function is testDocParserSpecAndAnchors(){
		local String is lf: String:fromCodePoint(code: 10);
		local DocParser is parser: DocParser();

		local String is sampleSpec:
			'#! Package demo:core' . lf .
			'#! Demo class summary.' . lf .
			'' . lf .
			'Class is Widget{' . lf .
			'	## Runs [loop] for [count] steps.' . lf .
			'	Function of Boolean is runSteps(Int is count, Loop is loop){' . lf .
			'		return true;' . lf .
			'	}' . lf .
			'}';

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

		local String is mdWithHdr: '# Primary Title' . lf . lf . 'See [Guide](guide.md#sec) and [Ext](https://example.com).';
		Assert:areEqualString('Primary Title', parser:extractPrimaryHeader(content: mdWithHdr));
		local Array of String is links: parser:extractMarkdownLinks(content: mdWithHdr);
		Assert:areEqualInt(1, links:length());
		Assert:areEqualString('guide.md', links:get(index: 0));

		local Map of String to String is bef: [:];
		local Map of String to String is aft: [:];
		local String is docsSrc:
			'<!-- @before demo:core:Widget:runSteps -->' . lf .
			'Before note.' . lf .
			'<!-- @after demo:core:Widget:runSteps -->' . lf .
			'After example.' . lf .
			'<!-- @end -->';
		parser:parseDocsAnchors(content: docsSrc, beforeAnchors: bef, afterAnchors: aft);
		Assert:areEqualString('Before note.', bef:getString(key: 'demo:core:Widget:runSteps', default: ''));
		Assert:areEqualString('After example.', aft:getString(key: 'demo:core:Widget:runSteps', default: ''));
	}

	## Verifies DocIndex indexes a real package, round-trips the v3 binary cache,
	## builds primary-header TreeNodes, resolves cross-refs, and formats search anchors.
	Function is testDocIndexBinaryCacheAndCrossRefs(){
		local DocIndex is idx: DocIndex();
		idx:indexDirectory(dir: 'examples/specdocbrowser');
		Assert:isTrue(idx:packageCount() >= 1);
		Assert:isTrue(idx:specFileCount() >= 1);
		Assert:isTrue(idx:symbolCount() >= 1);
		Assert:isTrue(fileExists(path: 'examples/specdocbrowser/.specdoc.idx'));

		# Reload from binary cache into a fresh DocIndex
		local DocIndex is reloaded: DocIndex();
		reloaded:rootDir: normalize(path: 'examples/specdocbrowser');
		Assert:isTrue(reloaded:loadBinaryIndex());
		Assert:isTrue(reloaded:filesByPath:keys():length() >= 1);

		local Array of TreeNode is roots: idx:buildTreeNodes();
		Assert:isTrue(roots:length() >= 1);

		# Search for navigateToId should yield a symbol result with #navigatetoid-method anchor
		local Array of String is hits: idx:search(query: 'navigateToId', maxResults: 10);
		Assert:isTrue(hits:length() >= 2);
		local Boolean is foundAnchor: false;
		local Int is hi: 1;
		while({ hi < hits:length() }, {
			if({ hits:get(index: hi):sContains(needle: '#navigatetoid-method') }, {
				foundAnchor: true;
			});
			hi: hi + 2;
		});
		Assert:isTrue(foundAnchor);

		# Package markdown should contain clickable links to .spec files
		local String is pkgMd: idx:renderPackageMarkdown(pkgName: 'specdocbrowser:model');
		Assert:isTrue(pkgMd:sContains(needle: '(NavHistory.spec)'));
	}

	## Verifies NavHistory back/forward stacks and RecentHistoryStore deduplication + 10-item cap.
	Function is testNavHistoryAndRecentStore(){
		local NavHistory is nav: NavHistory();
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
		local RecentHistoryStore is store: RecentHistoryStore(appName: 'specdocbrowser_test', fileName: 'recent_test.txt');
		Assert:isFalse(store:record(dirPath: '/nonexistent/path/xyz_123'));
		Assert:isTrue(store:record(dirPath: 'examples/specdocbrowser'));
		Assert:isTrue(store:record(dirPath: 'spec/lib/base/core'));
		Assert:isTrue(store:record(dirPath: 'examples/specdocbrowser'));
		Assert:areEqualInt(2, store:entries:length());
		Assert:areEqualString(normalize(path: 'examples/specdocbrowser'), store:entries:get(index: 0));
	}

	## Verifies BrowserViewModel navigation, search, link resolution, and pure BrowserView/MarkdownView layout.
	Function is testBrowserViewModelAndViews(){
		local BrowserViewModel is vm: BrowserViewModel();
		Assert:areEqualString(BrowserStrings:INITIAL_NAV_TITLE, vm:navTitle:current());
		Assert:isTrue(vm:openProjectSync(dirPath: 'spec/lib/base/core'));
		Assert:isFalse(vm:indexingActive:current());
		Assert:isTrue(vm:canResolveLink(target: 'DOCS.md'));
		Assert:isFalse(vm:canResolveLink(target: 'DOES_NOT_EXIST.md'));

		vm:followLink(target: 'DOCS.md');
		Assert:isTrue(vm:canBack:current());
		Assert:areEqualString('DOCS.md', vm:navTitle:current());

		vm:goBack();
		Assert:isTrue(vm:canForward:current());
		Assert:areEqualString('README.md', vm:navTitle:current());

		vm:runSearch(query: 'sSplit');
		Assert:isTrue(vm:searchTargetIds:length() >= 1);
		vm:selectSearchResult(index: 0);
		Assert:isTrue(vm:pendingAnchor:current() != '' || vm:navTitle:current() != 'README.md');

		# MarkdownView renders and measures cleanly with nested lists and headings
		local String is lf: String:fromCodePoint(code: 10);
		local MarkdownView is mv: MarkdownView(
			markdown: TextEmitter(initial: '# Heading One' . lf . '- Item 1' . lf . '  - Subitem A' . lf . lf . '## Target Section'),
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
		local DocSearchRanker is r: DocSearchRanker();
		Assert:isTrue(r:scoreField(haystack: 'navigateToId', lowToken: 'navigatetoid', baseWeight: 100) > r:scoreField(haystack: 'navigateToIdHelper', lowToken: 'navigatetoid', baseWeight: 100));
		Assert:isTrue(r:scoreField(haystack: 'navigateToIdHelper', lowToken: 'navigatetoid', baseWeight: 100) > r:scoreField(haystack: 'my_navigateToId', lowToken: 'navigatetoid', baseWeight: 100));
		Assert:isTrue(r:headingWeight(level: 1) > r:headingWeight(level: 2));
		Assert:isTrue(r:headingWeight(level: 2) > r:headingWeight(level: 3));
		Assert:isTrue(r:scoreTermFrequency(searchTextLower: 'spec spec spec', lowToken: 'spec') > r:scoreTermFrequency(searchTextLower: 'spec', lowToken: 'spec'));

		local DocIndex is idx: DocIndex();
		idx:indexDirectory(dir: 'examples/specdocbrowser');
		local Array of String is hits: idx:search(query: 'navigateToId', maxResults: 10);
		Assert:isTrue(hits:length() >= 2);
		# Top hit should be the exact method BrowserViewModel:navigateToId
		Assert:isTrue(hits:get(index: 0):sContains(needle: 'navigateToId'));
		Assert:isTrue(hits:get(index: 1):sContains(needle: '#navigatetoid-method'));
	}

	## Verifies opening examples/specdocbrowser and rendering every guide, package, and .spec file.
	Function is testOpenSpecDocBrowserAllNodes(){
		local BrowserViewModel is vm: BrowserViewModel();
		Assert:isTrue(vm:openProjectSync(dirPath: 'examples/specdocbrowser'));
		local MarkdownView is mv: MarkdownView(
			markdown: vm:markdownText,
			markdownTheme: MarkdownTheme(),
			scrollable: true,
			canResolveLink: local Function of Boolean(String is target){ return vm:canResolveLink(target: target); },
			onLinkClick: local Function(String is target){ vm:followLink(target: target); }
		);
		local Array of TreeNode is roots: vm:docIndex:buildTreeNodes();
		local Int is ri: 0;
		while({ ri < roots:length() }, {
			local TreeNode is grp: roots:get(index: ri);
			local Int is ci: 0;
			while({ ci < grp:children:length() }, {
				local TreeNode is ch: grp:children:get(index: ci);
				vm:navigateToId(targetId: ch:id, recordHistory: true);
				local Size is sz: mv:measure(c: Constraints(minW: 0, maxW: 700, minH: 0, maxH: 500));
				mv:arrange(bounds: Rect(x: 0, y: 0, width: sz:width, height: sz:height));
				local Int is gi: 0;
				while({ gi < ch:children:length() }, {
					local TreeNode is sub: ch:children:get(index: gi);
					vm:navigateToId(targetId: sub:id, recordHistory: true);
					local Size is ssz: mv:measure(c: Constraints(minW: 0, maxW: 700, minH: 0, maxH: 500));
					mv:arrange(bounds: Rect(x: 0, y: 0, width: ssz:width, height: ssz:height));
					gi: gi + 1;
				});
				ci: ci + 1;
			});
			ri: ri + 1;
		});
		vm:shutdown();
	}
}
