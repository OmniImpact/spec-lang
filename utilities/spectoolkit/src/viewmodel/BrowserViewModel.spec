#! Package spectoolkit:viewmodel
#! MVVM ViewModel for [SpecToolkit], managing [DocIndex], [NavHistory], [RecentHistoryStore],
#! search queries, link resolution, and reactive UI state emitters without widget dependencies.

Class is BrowserViewModel{
	replace [String] is namespace: ['spectoolkit', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'sys', [as File(), as Path(), as Dir()]],
		['base', 'struct', Array],
		['base', 'signal', [TextEmitter, BoolEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', Theme],
		['base', 'tooling', 'lint', LintReport],
		['base', 'tooling', 'unit', SpecUnitSuiteWork],
		['spectoolkit', 'model', [DocTabKind, DocTabState, NavHistory, SearchHit]],
		['spectoolkit', 'util', [BrowserStrings, RecentHistoryStore, SettingsStore]],
		['spectoolkit', 'index', DocIndex],
		['spectoolkit', 'viewmodel', BrowserHost]
	];

	DocIndex is docIndex: DocIndex();
	NavHistory is history: NavHistory();
	RecentHistoryStore is recentStore: RecentHistoryStore();
	SettingsStore is settingsStore: SettingsStore();
	Theme is theme: Theme();
	String is currentDocDir: '.';
	String is projectDir: '';

	TextEmitter is markdownText: TextEmitter(initial: '');
	TextEmitter is navTitle: TextEmitter(initial: BrowserStrings:INITIAL_NAV_TITLE);
	TextEmitter is indexSummary: TextEmitter(initial: BrowserStrings:INITIAL_INDEX_SUMMARY);
	TextEmitter is statusText: TextEmitter(initial: BrowserStrings:INITIAL_STATUS);
	TextEmitter is pendingAnchor: TextEmitter(initial: '');

	BoolEmitter is dirDialogOpen: BoolEmitter(initial: false);
	BoolEmitter is aboutDialogOpen: BoolEmitter(initial: false);
	BoolEmitter is indexingActive: BoolEmitter(initial: false);
	BoolEmitter is searchingActive: BoolEmitter(initial: false);
	BoolEmitter is canBack: BoolEmitter(initial: false);
	BoolEmitter is canForward: BoolEmitter(initial: false);
	BoolEmitter is hasTabs: BoolEmitter(initial: false);
	BoolEmitter is hasSearchResults: BoolEmitter(initial: false);
	BoolEmitter is searchExpanded: BoolEmitter(initial: false);
	BoolEmitter is fullColorEmoji: BoolEmitter(initial: false);
	BoolEmitter is lintingActive: BoolEmitter(initial: false);
	BoolEmitter is hasLintReport: BoolEmitter(initial: false);
	TextEmitter is lintSummary: TextEmitter(initial: BrowserStrings:LINT_IDLE);
	LintReport is lintReport: LintReport();
	Array of Array of String is lintBreakdownRows: Array();
	Function is onLintBreakdownChange: local Function(){};
	Function is onProjectFilesChanged: local Function(String is _path){};
	Function is onRequestLint: local Function(String is _dir){};
	Function is onRequestUnitDiscovery: local Function(String is _dir){};
	Boolean is pendingLintRefresh: false;
	Boolean is pendingUnitRefresh: false;
	BoolEmitter is unitRunning: BoolEmitter(initial: false);
	Boolean is unitDiscoveringActive: false;
	BoolEmitter is hasUnitSuites: BoolEmitter(initial: false);
	TextEmitter is unitSummary: TextEmitter(initial: BrowserStrings:UNIT_IDLE);
	String is unitRootDir: '';
	Array of SpecUnitSuiteWork is unitSuites: Array();
	Boolean is unitHasRun: false;
	Boolean is unitAutoRunPending: false;
	Float is uiScale: 1.0;

	Array of DocTabState is tabs: Array();
	Int is activeTabIndex: -1;
	Array of String is searchLabels: Array();
	Array of String is searchTargetIds: Array();
	Array of SearchHit is searchHits: Array();
	String is lastSearchQuery: '';

	BrowserHost is host: BrowserHost();

	replace Function is init(){
		theme:applyPreset(preset: settingsStore:loadThemePreset());
		uiScale: settingsStore:loadUiScale();
		theme:sizes:uiScaleFactor: uiScale;
		markdownText:emit(value: BrowserStrings:welcomeMarkdown());
		recentStore:load();
	}

	## Binds the [BrowserHost] contract implementation.
	Function is bindHost(BrowserHost is host){
		:host: host;
	}

	## Returns `true` when the active persisted theme preset is Dark.
	Function of Boolean is isDarkTheme(){
		return settingsStore:themeName == 'dark';
	}

	## Applies a [ThemePreset] to [theme], persists it, and requests a redraw.
	Function is applyThemePreset(ThemePreset is preset){
		theme:applyPreset(preset: preset);
		settingsStore:saveThemePreset(preset: preset);
		host:onRedraw();
	}

	## Applies a UI [scale] multiplier (`0.70`..`1.50`) to [theme], persists it, and requests a redraw.
	Function is applyUiScale(Float is scale){
		uiScale: if({ scale >= 0.5 && scale <= 2.5 }, { scale }, { 1.0 });
		theme:sizes:uiScaleFactor: uiScale;
		settingsStore:saveUiScale(scale: uiScale);
		host:onRedraw();
	}

	## Toggles full-color emoji rendering (disables foreground tinting on color emojis) and requests a redraw.
	Function is toggleFullColorEmoji(){
		fullColorEmoji:emit(value: !fullColorEmoji:current());
		host:onRedraw();
	}

	local Function is syncNavFlags(){
		canBack:emit(value: history:canGoBack());
		canForward:emit(value: history:canGoForward());
	}

	local Function is notifyRedraw(){
		host:onRedraw();
	}

	## Navigates to [targetId] (`md:...`, `pkg:...`, or `spec:...`, optionally with `#anchor`).
	##
	## @param targetId: Target node or link identifier.
	## @param recordHistory: `true` to push the previous location onto [history].
	Function is navigateToId(String is targetId, Boolean is recordHistory: true){
		if { targetId == '' || targetId:sStartsWith(prefix: 'group:') } then { return; }

		local Int is hashIdx: targetId:sFind(needle: '#');
		local String is baseId: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: 0, end: hashIdx) }, { targetId });
		local String is frag: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: hashIdx + 1, end: targetId:runeCount()):trim() }, { '' });

		if { baseId == history:currentId && frag != '' } then {
			host:onScrollToAnchor(anchor: frag);
			statusText:emit(value: "Jumped to #{{frag}}");
			notifyRedraw();
			return;
		}

		if { frag != '' } then {
			pendingAnchor:emit(value: frag);
		}

		if { recordHistory } then {
			history:visit(nextId: baseId);
		} else {
			history:currentId: baseId;
		}
		syncNavFlags();

		local String is lf: String:fromCodePoint(code: 10);

		if { baseId:sStartsWith(prefix: 'md:') } then {
			local String is filePath: normalize(path: baseId:sliceRunes(start: 3, end: baseId:runeCount()));
			currentDocDir: dirname(path: filePath);
			if { currentDocDir == '' } then { currentDocDir: '.'; }
			navTitle:emit(value: basename(path: filePath));
			statusText:emit(value: filePath);
			if { fileExists(path: filePath) } then {
				local String is content: fileRead(
					path: filePath,
					default: "# Error{{lf}}{{lf}}Could not read `{{filePath}}`.",
					onSuccess: {},
					onError: {}
				);
				markdownText:emit(value: content);
			} else {
				markdownText:emit(value: "# File Not Found{{lf}}{{lf}}Could not find `{{filePath}}`.");
			}
			notifyRedraw();
			return;
		}

		if { baseId:sStartsWith(prefix: 'pkg:') } then {
			local String is pkgName: baseId:sliceRunes(start: 4, end: baseId:runeCount());
			local String is pkgDir: docIndex:packageDir(pkgName: pkgName);
			if { pkgDir != '' } then { currentDocDir: pkgDir; }
			navTitle:emit(value: pkgName);
			statusText:emit(value: "Package: {{pkgName}}");
			markdownText:emit(value: docIndex:renderPackageMarkdown(pkgName: pkgName));
			notifyRedraw();
			return;
		}

		if { baseId:sStartsWith(prefix: 'spec:') } then {
			local String is specPath: normalize(path: baseId:sliceRunes(start: 5, end: baseId:runeCount()));
			currentDocDir: dirname(path: specPath);
			if { currentDocDir == '' } then { currentDocDir: '.'; }
			navTitle:emit(value: stem(path: specPath));
			statusText:emit(value: specPath);
			markdownText:emit(value: docIndex:renderSpecFileMarkdown(filePath: specPath));
			notifyRedraw();
			return;
		}
	}

	## Syncs navBar emitters ([navTitle], [canBack], [canForward], [statusText], [hasTabs]) to the active tab.
	Function is syncActiveTabNav(){
		local Boolean is anyTabs: tabs:length() > 0;
		hasTabs:emit(value: anyTabs);
		if { anyTabs && activeTabIndex >= 0 && activeTabIndex < tabs:length() } then {
			local DocTabState is st: tabs:get(index: activeTabIndex);
			navTitle:emit(value: st:title);
			if { st:kind == DocTabKind:DOC } then {
				currentDocDir: st:currentDocDir;
				canBack:emit(value: st:history:canGoBack());
				canForward:emit(value: st:history:canGoForward());
				if { st:history:currentId != '' } then {
					statusText:emit(value: st:history:currentId);
				}
			} else {
				canBack:emit(value: false);
				canForward:emit(value: false);
				statusText:emit(value: "Search: {{st:searchQuery}}");
			}
		} else {
			canBack:emit(value: false);
			canForward:emit(value: false);
			navTitle:emit(value: BrowserStrings:INITIAL_NAV_TITLE);
		}
	}

	## Navigates tab [tabIdx] to [targetId], updating its [NavHistory], content emitter, and title.
	Function is navigateTab(Int is tabIdx, String is targetId, Boolean is recordHistory: true){
		if { tabIdx < 0 || tabIdx >= tabs:length() } then { return; }
		if { targetId == '' || targetId:sStartsWith(prefix: 'group:') } then { return; }
		local DocTabState is st: tabs:get(index: tabIdx);
		if { st:kind != DocTabKind:DOC } then { return; }

		local Int is hashIdx: targetId:sFind(needle: '#');
		local String is baseId: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: 0, end: hashIdx) }, { targetId });
		local String is frag: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: hashIdx + 1, end: targetId:runeCount()):trim() }, { '' });

		if { baseId == st:history:currentId && frag != '' } then {
			host:onTabScrollToAnchor(tabIdx: tabIdx, anchor: frag);
			statusText:emit(value: "Jumped to #{{frag}}");
			notifyRedraw();
			return;
		}

		if { frag != '' } then {
			st:pendingAnchor:emit(value: frag);
			pendingAnchor:emit(value: frag);
		}

		if { recordHistory } then {
			st:history:visit(nextId: baseId);
		} else {
			st:history:currentId: baseId;
		}

		st:title: titleForTarget(targetId: baseId);
		st:currentDocDir: docDirForTarget(targetId: baseId, fallbackDir: st:currentDocDir);
		local String is content: renderTargetMarkdown(targetId: baseId);
		st:markdown:emit(value: content);
		markdownText:emit(value: content);

		host:onTabTitleChanged(tabIdx: tabIdx, title: st:title);
		syncActiveTabNav();
		notifyRedraw();
	}

	## Opens [targetId] in a new doc tab (or selects an existing tab showing the same document).
	Function is openInNewTab(String is targetId){
		if { targetId == '' || targetId:sStartsWith(prefix: 'group:') } then { return; }
		local Int is hashIdx: targetId:sFind(needle: '#');
		local String is baseId: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: 0, end: hashIdx) }, { targetId });
		local String is frag: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: hashIdx + 1, end: targetId:runeCount()):trim() }, { '' });

		local Int is existing: -1;
		local Int is i: 0;
		while { i < tabs:length() } {
			local DocTabState is est: tabs:get(index: i);
			if { est:kind == DocTabKind:DOC && est:history:currentId == baseId } then {
				existing: i;
			}
			i: i + 1;
		}
		if { existing >= 0 } then {
			activeTabIndex: existing;
			host:onTabsChanged(tabs: tabs, selectIdx: existing);
			if { frag != '' } then {
				host:onTabScrollToAnchor(tabIdx: existing, anchor: frag);
			}
			syncActiveTabNav();
			notifyRedraw();
			return;
		}

		local DocTabState is st: DocTabState(
			kind: DocTabKind:DOC,
			title: titleForTarget(targetId: baseId),
			currentDocDir: docDirForTarget(targetId: baseId, fallbackDir: currentDocDir)
		);
		tabs:add(item: st);
		local Int is newIdx: tabs:length() - 1;
		activeTabIndex: newIdx;
		navigateTab(tabIdx: newIdx, targetId: targetId, recordHistory: true);
		host:onTabsChanged(tabs: tabs, selectIdx: newIdx);
		syncActiveTabNav();
		notifyRedraw();
	}

	## Opens a new tab displaying full search result cards for the current [searchHits].
	Function is openSearchResultsTab(){
		if { searchHits:length() == 0 && lastSearchQuery == '' } then { return; }
		local Array of SearchHit is hitsCopy: Array();
		local Int is i: 0;
		while { i < searchHits:length() } {
			hitsCopy:add(item: searchHits:get(index: i));
			i: i + 1;
		}
		local DocTabState is st: DocTabState(
			kind: DocTabKind:SEARCH,
			title: "Search: {{lastSearchQuery}}",
			searchQuery: lastSearchQuery,
			searchHits: hitsCopy
		);
		tabs:add(item: st);
		activeTabIndex: tabs:length() - 1;
		host:onTabsChanged(tabs: tabs, selectIdx: activeTabIndex);
		syncActiveTabNav();
		notifyRedraw();
	}

	## Marks background linting as active for [dirPath].
	Function is prepareLint(String is dirPath){
		if { dirPath == '' } then { return; }
		lintingActive:emit(value: true);
		hasLintReport:emit(value: false);
		lintBreakdownRows:clear();
		local Function is cb: onLintBreakdownChange;
		cb();
		lintSummary:emit(value: BrowserStrings:LINT_RUNNING);
		notifyRedraw();
	}

	## Applies a completed [LintReport] computed on the background worker thread.
	Function is applyCompletedLint(LintReport is report){
		lintReport: report;
		lintingActive:emit(value: false);
		hasLintReport:emit(value: true);
		lintBreakdownRows: Array([
			Array([BrowserStrings:LINT_BREAKDOWN_WARNINGS, "{{report:warnings}}"]),
			Array([BrowserStrings:LINT_BREAKDOWN_NOTICES, "{{report:notices}}"]),
			Array([BrowserStrings:LINT_BREAKDOWN_BROKEN, "{{report:broken}}"]),
			Array([BrowserStrings:LINT_BREAKDOWN_FILES, "{{report:files}}"])
		]);
		local Function is cb: onLintBreakdownChange;
		cb();
		lintSummary:emit(value: BrowserStrings:formatLintTally(
			warnings: report:warnings,
			notices: report:notices,
			files: report:files,
			broken: report:broken
		));
		local Boolean is lintTabUpdated: false;
		local Int is ti: 0;
		while { ti < tabs:length() } {
			if { tabs:get(index: ti):kind == DocTabKind:LINT } then {
				tabs:set(index: ti, item: DocTabState(
					kind: DocTabKind:LINT,
					title: BrowserStrings:LINT_TAB_TITLE,
					lintReport: report
				));
				lintTabUpdated: true;
			}
			ti: ti + 1;
		}
		if { lintTabUpdated } then {
			host:onTabsChanged(tabs: tabs, selectIdx: activeTabIndex);
			syncActiveTabNav();
		}
		if { pendingLintRefresh && docIndex:rootDir != '' } then {
			pendingLintRefresh: false;
			local String is nextLintDir: docIndex:rootDir;
			prepareLint(dirPath: nextLintDir);
			local Function is rcb: onRequestLint;
			rcb(nextLintDir);
		}
		notifyRedraw();
	}

	## Opens or focuses the full Spec Lint analysis tab for the current [lintReport].
	Function is openLintAnalysisTab(){
		if { !hasLintReport:current() } then { return; }
		local Int is existing: -1;
		local Int is i: 0;
		while { i < tabs:length() } {
			if { tabs:get(index: i):kind == DocTabKind:LINT } then {
				existing: i;
			}
			i: i + 1;
		}
		local DocTabState is st: DocTabState(
			kind: DocTabKind:LINT,
			title: BrowserStrings:LINT_TAB_TITLE,
			lintReport: lintReport
		);
		if { existing >= 0 } then {
			tabs:set(index: existing, item: st);
			activeTabIndex: existing;
		} else {
			tabs:add(item: st);
			activeTabIndex: tabs:length() - 1;
		}
		host:onTabsChanged(tabs: tabs, selectIdx: activeTabIndex);
		syncActiveTabNav();
		notifyRedraw();
	}

	## Records discovered test suites for [dirPath] and updates the Code sidebar tally.
	Function is prepareUnitDiscovery(String is dirPath){
		if { dirPath == '' } then { return; }
		unitRootDir: dirPath;
		unitSuites: Array();
		unitHasRun: false;
		unitAutoRunPending: false;
		unitDiscoveringActive: true;
		pendingUnitRefresh: false;
		hasUnitSuites:emit(value: false);
		unitSummary:emit(value: BrowserStrings:UNIT_DISCOVERING);
		notifyRedraw();
	}

	## Triggers background unit test discovery for [dirPath] while keeping existing suites visible.
	Function is refreshUnitDiscovery(String is dirPath){
		if { dirPath == '' } then { return; }
		unitRootDir: dirPath;
		unitDiscoveringActive: true;
	}

	## Applies discovered [suites] for the active project.
	Function is applyUnitDiscovery(String is dirPath, Array of SpecUnitSuiteWork is suites){
		if { dirPath != unitRootDir } then { return; }
		unitDiscoveringActive: false;
		unitSuites: suites;
		local Boolean is anySuites: suites:length() > 0;
		hasUnitSuites:emit(value: anySuites);
		unitSummary:emit(value: if({ anySuites }, {
			BrowserStrings:formatUnitFound(suites: suites:length())
		}, {
			BrowserStrings:UNIT_NO_TESTS
		}));
		local Boolean is testTabUpdated: false;
		local Int is ti: 0;
		while { ti < tabs:length() } {
			if { tabs:get(index: ti):kind == DocTabKind:TEST_RUNNER } then {
				tabs:set(index: ti, item: DocTabState(
					kind: DocTabKind:TEST_RUNNER,
					title: BrowserStrings:UNIT_TAB_TITLE,
					projectRoot: unitRootDir,
					unitSuites: suites
				));
				testTabUpdated: true;
			}
			ti: ti + 1;
		}
		if { testTabUpdated } then {
			if { unitHasRun && anySuites && !unitRunning:current() } then {
				unitAutoRunPending: true;
			}
			host:onTabsChanged(tabs: tabs, selectIdx: activeTabIndex);
			syncActiveTabNav();
		}
		if { pendingUnitRefresh && docIndex:rootDir != '' && !unitRunning:current() } then {
			pendingUnitRefresh: false;
			local String is nextUnitDir: docIndex:rootDir;
			refreshUnitDiscovery(dirPath: nextUnitDir);
			local Function is ucb: onRequestUnitDiscovery;
			ucb(nextUnitDir);
		}
		notifyRedraw();
	}

	## Opens or focuses the SpecUnit Test Runner tab for the discovered suites.
	Function is openTestRunnerTab(){
		if { !hasUnitSuites:current() } then { return; }
		local Int is existing: -1;
		local Int is i: 0;
		while { i < tabs:length() } {
			if { tabs:get(index: i):kind == DocTabKind:TEST_RUNNER } then {
				existing: i;
			}
			i: i + 1;
		}
		if { existing >= 0 } then {
			activeTabIndex: existing;
		} else {
			local DocTabState is st: DocTabState(
				kind: DocTabKind:TEST_RUNNER,
				title: BrowserStrings:UNIT_TAB_TITLE,
				projectRoot: unitRootDir,
				unitSuites: unitSuites
			);
			tabs:add(item: st);
			activeTabIndex: tabs:length() - 1;
		}
		host:onTabsChanged(tabs: tabs, selectIdx: activeTabIndex);
		syncActiveTabNav();
		notifyRedraw();
	}

	## Selects tab at [index] and updates active navigation state.
	Function is selectTab(Int is index){
		if { index >= 0 && index < tabs:length() } then {
			activeTabIndex: index;
			syncActiveTabNav();
			notifyRedraw();
		}
	}

	## Closes the tab at [index], adjusting [activeTabIndex] and notifying [onTabsChanged].
	Function is closeTab(Int is index){
		if { index < 0 || index >= tabs:length() } then { return; }
		tabs:removeAt(index: index);
		if { tabs:length() == 0 && projectDir != '' } then {
			local String is readmeId: "md:{{join(a: projectDir, b: 'README.md')}}";
			openInNewTab(targetId: readmeId);
			return;
		}
		if { index < activeTabIndex } then {
			activeTabIndex: activeTabIndex - 1;
		}
		if { activeTabIndex >= tabs:length() } then {
			activeTabIndex: tabs:length() - 1;
		}
		if { activeTabIndex < 0 && tabs:length() > 0 } then {
			activeTabIndex: 0;
		}
		host:onTabsChanged(tabs: tabs, selectIdx: activeTabIndex);
		syncActiveTabNav();
		notifyRedraw();
	}

	## Reorders a tab from [fromIdx] to [toIdx] to match [TabContainer] drag reordering.
	Function is reorderTab(Int is fromIdx, Int is toIdx){
		if { fromIdx < 0 || fromIdx >= tabs:length() || toIdx < 0 || toIdx >= tabs:length() || fromIdx == toIdx } then { return; }
		local DocTabState is mvSt: tabs:get(index: fromIdx);
		if { fromIdx < toIdx } then {
			local Int is k: fromIdx;
			while { k < toIdx } {
				tabs:set(index: k, item: tabs:get(index: k + 1));
				k: k + 1;
			}
		} else {
			local Int is k: fromIdx;
			while { k > toIdx } {
				tabs:set(index: k, item: tabs:get(index: k - 1));
				k: k - 1;
			}
		}
		tabs:set(index: toIdx, item: mvSt);
		activeTabIndex: toIdx;
		syncActiveTabNav();
		notifyRedraw();
	}

	## Clears all open tabs (used when switching projects).
	Function is clearTabs(){
		tabs:clear();
		activeTabIndex: -1;
		host:onTabsChanged(tabs: tabs, selectIdx: -1);
		syncActiveTabNav();
	}

	## Follows a Markdown link [target] inside [tab], handling `#anchor` jumps and relative file navigation.
	Function is followLinkInTab(DocTabState is tab, String is target){
		local String is t: target:trim();
		if { t == '' } then { return; }
		if { t:sStartsWith(prefix: 'http://') || t:sStartsWith(prefix: 'https://') } then {
			statusText:emit(value: "External link: {{t}}");
			notifyRedraw();
			return;
		}
		local String is res: resolveLinkFromDir(target: t, baseDir: tab:currentDocDir);
		if { res == '' } then {
			statusText:emit(value: "Target not found: {{t}}");
			notifyRedraw();
			return;
		}
		local Int is tabIdx: activeTabIndex;
		if { tabIdx < 0 || tabIdx >= tabs:length() } then { return; }
		if { res:sStartsWith(prefix: '#') } then {
			local String is a: res:sliceRunes(start: 1, end: res:runeCount());
			host:onTabScrollToAnchor(tabIdx: tabIdx, anchor: a);
			statusText:emit(value: "Jumped to #{{a}}");
			notifyRedraw();
		} else {
			navigateTab(tabIdx: tabIdx, targetId: res, recordHistory: true);
		}
	}

	## Navigates backward in the active tab's history (or fallback [history]).
	Function is goBack(){
		if { activeTabIndex >= 0 && activeTabIndex < tabs:length() } then {
			local DocTabState is st: tabs:get(index: activeTabIndex);
			if { st:kind == DocTabKind:DOC } then {
				local String is prevId: st:history:goBack();
				if { prevId != '' } then {
					navigateTab(tabIdx: activeTabIndex, targetId: prevId, recordHistory: false);
				}
			}
			return;
		}
		local String is prevId: history:goBack();
		if { prevId != '' } then {
			navigateToId(targetId: prevId, recordHistory: false);
		}
	}

	## Navigates forward in the active tab's history (or fallback [history]).
	Function is goForward(){
		if { activeTabIndex >= 0 && activeTabIndex < tabs:length() } then {
			local DocTabState is st: tabs:get(index: activeTabIndex);
			if { st:kind == DocTabKind:DOC } then {
				local String is nextId: st:history:goForward();
				if { nextId != '' } then {
					navigateTab(tabIdx: activeTabIndex, targetId: nextId, recordHistory: false);
				}
			}
			return;
		}
		local String is nextId: history:goForward();
		if { nextId != '' } then {
			navigateToId(targetId: nextId, recordHistory: false);
		}
	}

	## Prepares state for opening [dirPath], returning the normalized directory path (or `''` if invalid).
	Function of String is prepareOpenDirectory(String is dirPath){
		local String is normDir: normalize(path: dirPath);
		if { normDir == '' || !isDir(path: normDir) } then {
			statusText:emit(value: "Directory not found: {{dirPath}}");
			notifyRedraw();
			return '';
		}

		docIndex:stopWatcher();
		history:clear();
		clearTabs();
		syncNavFlags();
		projectDir: normDir;
		currentDocDir: normDir;

		if { recentStore:record(dirPath: normDir) } then {
			host:onRecentUpdated(dirs: recentStore:entries);
		}

		indexingActive:emit(value: true);
		indexSummary:emit(value: 'Indexing...');
		local String is readmeId: "md:{{join(a: normDir, b: 'README.md')}}";
		navigateToId(targetId: readmeId, recordHistory: false);
		openInNewTab(targetId: readmeId);
		return normDir;
	}

	## Closes the currently open project, clears tabs/index state, and returns to the startup screen.
	Function is closeProject(){
		docIndex:stopWatcher();
		docIndex: DocIndex();
		projectDir: '';
		currentDocDir: '.';
		lastSearchQuery: '';
		searchHits:clear();
		searchLabels:clear();
		searchTargetIds:clear();
		history:clear();
		clearTabs();
		indexingActive:emit(value: false);
		searchingActive:emit(value: false);
		hasSearchResults:emit(value: false);
		searchExpanded:emit(value: false);
		lintingActive:emit(value: false);
		hasLintReport:emit(value: false);
		lintReport: LintReport();
		lintBreakdownRows:clear();
		local Function is cb: onLintBreakdownChange;
		cb();
		lintSummary:emit(value: BrowserStrings:LINT_IDLE);
		unitRunning:emit(value: false);
		hasUnitSuites:emit(value: false);
		unitRootDir: '';
		unitSuites: Array();
		unitSummary:emit(value: BrowserStrings:UNIT_IDLE);
		indexSummary:emit(value: BrowserStrings:INITIAL_INDEX_SUMMARY);
		navTitle:emit(value: BrowserStrings:INITIAL_NAV_TITLE);
		statusText:emit(value: BrowserStrings:INITIAL_STATUS);
		markdownText:emit(value: BrowserStrings:welcomeMarkdown());
		syncNavFlags();
		host:onTreeUpdated(roots: Array());
		host:onSearchUpdated(hits: Array(), hasQuery: false);
		notifyRedraw();
	}

	## Applies a completed [DocIndex] (from background or sync indexing) and starts the live [FileWatcher].
	Function is applyCompletedIndex(DocIndex is completed){
		docIndex: completed;
		indexingActive:emit(value: false);
		indexSummary:emit(value: BrowserStrings:formatIndexSummary(
			packages: docIndex:packageCount(),
			specs: docIndex:specFileCount(),
			symbols: docIndex:symbolCount()
		));
		host:onTreeUpdated(roots: docIndex:buildTreeNodes());

		docIndex:startWatcher(onUpdated: local Function(String is changedPath){
			host:onTreeUpdated(roots: docIndex:buildTreeNodes());
			indexSummary:emit(value: BrowserStrings:formatIndexSummary(
				packages: docIndex:packageCount(),
				specs: docIndex:specFileCount(),
				symbols: docIndex:symbolCount()
			));
			if { history:currentId != '' } then {
				navigateToId(targetId: history:currentId, recordHistory: false);
			}
			statusText:emit(value: "Updated: {{changedPath}}");
			local Function is fcb: onProjectFilesChanged;
			fcb(changedPath);
			notifyRedraw();
		});
		notifyRedraw();
	}

	## Synchronously opens and indexes [dirPath] (used in tests and headless verification).
	Function of Boolean is openProjectSync(String is dirPath){
		local String is normDir: prepareOpenDirectory(dirPath: dirPath);
		if { normDir == '' } then { return false; }
		local DocIndex is idx: DocIndex();
		idx:indexDirectory(dir: normDir);
		applyCompletedIndex(completed: idx);
		return true;
	}

	## Applies search results computed on a background thread and re-enables the search input.
	Function is applySearchResults(Array of SearchHit is hits, String is query, Boolean is hasQuery){
		searchingActive:emit(value: false);
		lastSearchQuery: query;
		searchHits: hits;
		searchLabels:clear();
		searchTargetIds:clear();
		local Int is i: 0;
		while { i < hits:length() } {
			local SearchHit is h: hits:get(index: i);
			searchLabels:add(item: h:title);
			searchTargetIds:add(item: h:targetId);
			i: i + 1;
		}
		hasSearchResults:emit(value: hasQuery && hits:length() > 0);
		searchExpanded:emit(value: hasQuery);
		host:onSearchUpdated(hits: searchHits, hasQuery: hasQuery);
		notifyRedraw();
	}

	## Prepares a submitted search query: trims, clears on empty, or marks searching active and returns the query.
	Function of String is prepareSearch(String is query){
		local String is q: query:trim();
		if { q == '' } then {
			runSearch(query: '');
			return '';
		}
		searchingActive:emit(value: true);
		searchExpanded:emit(value: true);
		return q;
	}

	## Handles live search input changes, clearing results when the input is emptied while idle.
	Function is onSearchInputChanged(String is text){
		if { text:trim() == '' && !searchingActive:current() } then {
			runSearch(query: '');
		}
	}

	## Executes a symbol/doc search for [query] synchronously and notifies [BrowserHost:onSearchUpdated].
	Function is runSearch(String is query){
		searchingActive:emit(value: false);
		searchLabels:clear();
		searchTargetIds:clear();
		searchHits:clear();
		local String is q: query:trim();
		lastSearchQuery: q;
		if { q == '' } then {
			hasSearchResults:emit(value: false);
			searchExpanded:emit(value: false);
			host:onSearchUpdated(hits: searchHits, hasQuery: false);
			notifyRedraw();
			return;
		}

		local Array of SearchHit is hits: docIndex:searchHits(query: q, maxResults: 40);
		searchHits: hits;
		local Int is i: 0;
		while { i < hits:length() } {
			local SearchHit is h: hits:get(index: i);
			searchLabels:add(item: h:title);
			searchTargetIds:add(item: h:targetId);
			i: i + 1;
		}
		hasSearchResults:emit(value: hits:length() > 0);
		searchExpanded:emit(value: true);
		host:onSearchUpdated(hits: searchHits, hasQuery: true);
		notifyRedraw();
	}

	## Returns a short display title for [targetId] (used for tab labels and nav headers).
	Function of String is titleForTarget(String is targetId){
		local Int is hashIdx: targetId:sFind(needle: '#');
		local String is baseId: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: 0, end: hashIdx) }, { targetId });
		if { baseId:sStartsWith(prefix: 'md:') } then {
			local String is filePath: normalize(path: baseId:sliceRunes(start: 3, end: baseId:runeCount()));
			return docIndex:mdTitleForPath(filePath: filePath);
		}
		if { baseId:sStartsWith(prefix: 'pkg:') } then {
			return baseId:sliceRunes(start: 4, end: baseId:runeCount());
		}
		if { baseId:sStartsWith(prefix: 'spec:') } then {
			local String is specPath: normalize(path: baseId:sliceRunes(start: 5, end: baseId:runeCount()));
			return stem(path: specPath);
		}
		return BrowserStrings:INITIAL_NAV_TITLE;
	}

	## Returns the directory path associated with [targetId] for resolving relative links.
	Function of String is docDirForTarget(String is targetId, String is fallbackDir){
		local Int is hashIdx: targetId:sFind(needle: '#');
		local String is baseId: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: 0, end: hashIdx) }, { targetId });
		if { baseId:sStartsWith(prefix: 'md:') } then {
			local String is filePath: normalize(path: baseId:sliceRunes(start: 3, end: baseId:runeCount()));
			local String is d: dirname(path: filePath);
			return if({ d == '' }, { '.' }, { d });
		}
		if { baseId:sStartsWith(prefix: 'pkg:') } then {
			local String is pkgName: baseId:sliceRunes(start: 4, end: baseId:runeCount());
			local String is pkgDir: docIndex:packageDir(pkgName: pkgName);
			return if({ pkgDir != '' }, { pkgDir }, { fallbackDir });
		}
		if { baseId:sStartsWith(prefix: 'spec:') } then {
			local String is specPath: normalize(path: baseId:sliceRunes(start: 5, end: baseId:runeCount()));
			local String is d: dirname(path: specPath);
			return if({ d == '' }, { '.' }, { d });
		}
		return fallbackDir;
	}

	## Renders the Markdown content for [targetId].
	Function of String is renderTargetMarkdown(String is targetId){
		local Int is hashIdx: targetId:sFind(needle: '#');
		local String is baseId: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: 0, end: hashIdx) }, { targetId });
		local String is lf: String:fromCodePoint(code: 10);
		if { baseId:sStartsWith(prefix: 'md:') } then {
			local String is filePath: normalize(path: baseId:sliceRunes(start: 3, end: baseId:runeCount()));
			if { fileExists(path: filePath) } then {
				return fileRead(
					path: filePath,
					default: "# Error{{lf}}{{lf}}Could not read `{{filePath}}`.",
					onSuccess: {},
					onError: {}
				);
			}
			return "# File Not Found{{lf}}{{lf}}Could not find `{{filePath}}`.";
		}
		if { baseId:sStartsWith(prefix: 'pkg:') } then {
			local String is pkgName: baseId:sliceRunes(start: 4, end: baseId:runeCount());
			return docIndex:renderPackageMarkdown(pkgName: pkgName);
		}
		if { baseId:sStartsWith(prefix: 'spec:') } then {
			local String is specPath: normalize(path: baseId:sliceRunes(start: 5, end: baseId:runeCount()));
			return docIndex:renderSpecFileMarkdown(filePath: specPath);
		}
		return '';
	}

	## Resolves [target] relative to [baseDir] into `'#frag'`, `'md:...'`, `'spec:...'`, or `''` if unresolvable.
	Function of String is resolveLinkFromDir(String is target, String is baseDir){
		local String is t: target:trim();
		if { t == '' } then { return ''; }
		if { t:sStartsWith(prefix: 'http://') || t:sStartsWith(prefix: 'https://') } then { return ''; }
		local Int is hashIdx: t:sFind(needle: '#');
		local String is rel: if({ hashIdx >= 0 }, { t:sliceRunes(start: 0, end: hashIdx):trim() }, { t });
		local String is frag: if({ hashIdx >= 0 }, { t:sliceRunes(start: hashIdx + 1, end: t:runeCount()):trim() }, { '' });
		if { rel == '' } then {
			return if({ frag != '' }, { "#{{frag}}" }, { '' });
		}
		local String is effDir: if({ baseDir != '' }, { baseDir }, { '.' });
		local String is resolved: if({ isAbsolute(path: rel) }, {
			normalize(path: rel)
		}, {
			normalize(path: join(a: effDir, b: rel))
		});
		if { isDir(path: resolved) } then {
			resolved: join(a: resolved, b: 'README.md');
		}
		if { !fileExists(path: resolved) } then { return ''; }
		local String is prefix: if({ resolved:sEndsWith(suffix: '.spec') }, { 'spec:' }, { 'md:' });
		return if({ frag != '' }, { "{{prefix}}{{resolved}}#{{frag}}" }, { prefix . resolved });
	}

	## Returns `true` when [target] resolves relative to [baseDir] (including `#anchor` jumps).
	Function of Boolean is canResolveLinkFromDir(String is target, String is baseDir){
		return resolveLinkFromDir(target: target, baseDir: baseDir) != '';
	}

	## Selects search result at [index], navigating to its target and scrolling to its anchor if present.
	Function is selectSearchResult(Int is index){
		if { index >= 0 && index < searchTargetIds:length() } then {
			local String is tid: searchTargetIds:get(index: index);
			if { tid != '' } then {
				navigateToId(targetId: tid, recordHistory: true);
			}
		}
	}

	## Returns `true` when [target] resolves to an existing file or directory relative to [currentDocDir].
	Function of Boolean is canResolveLink(String is target){
		local String is t: target:trim();
		if { t == '' } then { return false; }
		if { t:sStartsWith(prefix: 'http://') || t:sStartsWith(prefix: 'https://') } then { return false; }
		local Int is hashIdx: t:sFind(needle: '#');
		local String is rel: if({ hashIdx >= 0 }, { t:sliceRunes(start: 0, end: hashIdx):trim() }, { t });
		if { rel == '' } then { return false; }
		local String is baseDir: if({ currentDocDir != '' }, { currentDocDir }, { '.' });
		local String is resolved: if({ isAbsolute(path: rel) }, {
			normalize(path: rel)
		}, {
			normalize(path: join(a: baseDir, b: rel))
		});
		if { isDir(path: resolved) } then {
			resolved: join(a: resolved, b: 'README.md');
		}
		return fileExists(path: resolved);
	}

	## Follows a Markdown link [target], handling `#anchor` jumps and relative `.md` / `.spec` navigation.
	Function is followLink(String is target){
		if { activeTabIndex >= 0 && activeTabIndex < tabs:length() } then {
			local DocTabState is st: tabs:get(index: activeTabIndex);
			if { st:kind == DocTabKind:DOC } then {
				followLinkInTab(tab: st, target: target);
				return;
			}
		}
		local String is t: target:trim();
		if { t == '' } then { return; }
		if { t:sStartsWith(prefix: 'http://') || t:sStartsWith(prefix: 'https://') } then {
			statusText:emit(value: "External link: {{t}}");
			notifyRedraw();
			return;
		}

		local Int is hashIdx: t:sFind(needle: '#');
		local String is rel: if({ hashIdx >= 0 }, { t:sliceRunes(start: 0, end: hashIdx):trim() }, { t });
		local String is frag: if({ hashIdx >= 0 }, { t:sliceRunes(start: hashIdx + 1, end: t:runeCount()):trim() }, { '' });

		if { rel == '' } then {
			if { frag != '' } then {
				host:onScrollToAnchor(anchor: frag);
				statusText:emit(value: "Jumped to #{{frag}}");
			}
			notifyRedraw();
			return;
		}

		local String is baseDir: if({ currentDocDir != '' }, { currentDocDir }, { '.' });
		local String is resolved: if({ isAbsolute(path: rel) }, {
			normalize(path: rel)
		}, {
			normalize(path: join(a: baseDir, b: rel))
		});

		if { isDir(path: resolved) } then {
			resolved: join(a: resolved, b: 'README.md');
		}

		if { fileExists(path: resolved) } then {
			local String is prefix: if({ resolved:sEndsWith(suffix: '.spec') }, { 'spec:' }, { 'md:' });
			local String is fullId: if({ frag != '' }, { "{{prefix}}{{resolved}}#{{frag}}" }, { prefix . resolved });
			navigateToId(targetId: fullId, recordHistory: true);
		} else {
			statusText:emit(value: "Target not found: {{resolved}}");
			notifyRedraw();
		}
	}

	## Polls the active [FileWatcher] for incremental disk changes.
	Function is pollWatcher(){
		docIndex:pollWatcher();
	}

	## Stops the active [FileWatcher] and background workers.
	Function is shutdown(){
		docIndex:stopWatcher();
		host:onShutdown();
	}
}
