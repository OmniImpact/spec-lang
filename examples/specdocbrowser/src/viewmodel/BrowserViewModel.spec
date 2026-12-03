#! Package specdocbrowser:viewmodel
#! MVVM ViewModel for [SpecDocBrowser], managing [DocIndex], [NavHistory], [RecentHistoryStore],
#! search queries, link resolution, and reactive UI state emitters without widget dependencies.

Class is BrowserViewModel{
	replace [String] is namespace: ['specdocbrowser', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'sys', [as File(), as Path(), as Dir()]],
		['base', 'struct', Array],
		['base', 'signal', [TextEmitter, BoolEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', Theme],
		['base', 'wardrobe', TreeNode],
		['specdocbrowser', 'model', NavHistory],
		['specdocbrowser', 'util', [BrowserStrings, RecentHistoryStore]],
		['specdocbrowser', 'index', DocIndex]
	];

	DocIndex is docIndex: DocIndex();
	NavHistory is history: NavHistory();
	RecentHistoryStore is recentStore: RecentHistoryStore();
	Theme is theme: Theme();
	String is currentDocDir: '.';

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

	Array of String is searchLabels: Array();
	Array of String is searchTargetIds: Array();

	Function is onTreeUpdated: local Function(Array of TreeNode is _roots){};
	Function is onSearchUpdated: local Function(Array of String is _labels, Boolean is _hasQuery){};
	Function is onRecentUpdated: local Function(Array of String is _dirs){};
	Function is onScrollToAnchor: local Function(String is _anchor){};
	Function is onRedraw: local Function(){};
	Function is onShutdown: local Function(){};

	replace Function is init(){
		:theme:applyPreset(preset: ThemePreset:LIGHT);
		:markdownText:emit(value: BrowserStrings:welcomeMarkdown());
		:recentStore:load();
	}

	## Applies a [ThemePreset] to [theme] and requests a redraw.
	Function is applyThemePreset(ThemePreset is preset){
		:theme:applyPreset(preset: preset);
		local Function is cb: :onRedraw;
		cb();
	}

	local Function is syncNavFlags(){
		:canBack:emit(value: :history:canGoBack());
		:canForward:emit(value: :history:canGoForward());
	}

	local Function is notifyRedraw(){
		local Function is cb: :onRedraw;
		cb();
	}

	## Navigates to [targetId] (`md:...`, `pkg:...`, or `spec:...`, optionally with `#anchor`).
	##
	## @param targetId: Target node or link identifier.
	## @param recordHistory: `true` to push the previous location onto [history].
	Function is navigateToId(String is targetId, Boolean is recordHistory: true){
		if({ targetId == '' || targetId:sStartsWith(prefix: 'group:') }, { return; });

		local Int is hashIdx: targetId:sFind(needle: '#');
		local String is baseId: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: 0, end: hashIdx) }, { targetId });
		local String is frag: if({ hashIdx >= 0 }, { targetId:sliceRunes(start: hashIdx + 1, end: targetId:runeCount()):trim() }, { '' });

		if({ baseId == :history:currentId && frag != '' }, {
			local Function is scb: :onScrollToAnchor;
			scb(frag);
			:statusText:emit(value: 'Jumped to #' . frag);
			:notifyRedraw();
			return;
		});

		if({ frag != '' }, {
			:pendingAnchor:emit(value: frag);
		});

		if({ recordHistory }, {
			:history:visit(nextId: baseId);
		}, {
			:history:currentId: baseId;
		});
		:syncNavFlags();

		local String is lf: String:fromCodePoint(code: 10);

		if({ baseId:sStartsWith(prefix: 'md:') }, {
			local String is filePath: normalize(path: baseId:sliceRunes(start: 3, end: baseId:runeCount()));
			:currentDocDir: dirname(path: filePath);
			if({ :currentDocDir == '' }, { :currentDocDir: '.'; });
			:navTitle:emit(value: basename(path: filePath));
			:statusText:emit(value: filePath);
			if({ fileExists(path: filePath) }, {
				local String is content: fileRead(
					path: filePath,
					default: '# Error' . lf . lf . 'Could not read `' . filePath . '`.',
					onSuccess: {},
					onError: {}
				);
				:markdownText:emit(value: content);
			}, {
				:markdownText:emit(value: '# File Not Found' . lf . lf . 'Could not find `' . filePath . '`.');
			});
			:notifyRedraw();
			return;
		});

		if({ baseId:sStartsWith(prefix: 'pkg:') }, {
			local String is pkgName: baseId:sliceRunes(start: 4, end: baseId:runeCount());
			local String is pkgDir: :docIndex:packageDir(pkgName: pkgName);
			if({ pkgDir != '' }, { :currentDocDir: pkgDir; });
			:navTitle:emit(value: pkgName);
			:statusText:emit(value: 'Package: ' . pkgName);
			:markdownText:emit(value: :docIndex:renderPackageMarkdown(pkgName: pkgName));
			:notifyRedraw();
			return;
		});

		if({ baseId:sStartsWith(prefix: 'spec:') }, {
			local String is specPath: normalize(path: baseId:sliceRunes(start: 5, end: baseId:runeCount()));
			:currentDocDir: dirname(path: specPath);
			if({ :currentDocDir == '' }, { :currentDocDir: '.'; });
			:navTitle:emit(value: stem(path: specPath));
			:statusText:emit(value: specPath);
			:markdownText:emit(value: :docIndex:renderSpecFileMarkdown(filePath: specPath));
			:notifyRedraw();
			return;
		});
	}

	## Navigates backward in [history].
	Function is goBack(){
		local String is prevId: :history:goBack();
		if({ prevId != '' }, {
			:navigateToId(targetId: prevId, recordHistory: false);
		});
	}

	## Navigates forward in [history].
	Function is goForward(){
		local String is nextId: :history:goForward();
		if({ nextId != '' }, {
			:navigateToId(targetId: nextId, recordHistory: false);
		});
	}

	## Prepares state for opening [dirPath], returning the normalized directory path (or `''` if invalid).
	Function of String is prepareOpenDirectory(String is dirPath){
		local String is normDir: normalize(path: dirPath);
		if({ normDir == '' || !isDir(path: normDir) }, {
			:statusText:emit(value: 'Directory not found: ' . dirPath);
			:notifyRedraw();
			return '';
		});

		:docIndex:stopWatcher();
		:history:clear();
		:syncNavFlags();
		:currentDocDir: normDir;

		if({ :recentStore:record(dirPath: normDir) }, {
			local Function is rcb: :onRecentUpdated;
			rcb(:recentStore:entries);
		});

		:indexingActive:emit(value: true);
		:indexSummary:emit(value: 'Indexing...');
		:navigateToId(targetId: 'md:' . join(a: normDir, b: 'README.md'), recordHistory: false);
		return normDir;
	}

	## Applies a completed [DocIndex] (from background or sync indexing) and starts the live [FileWatcher].
	Function is applyCompletedIndex(DocIndex is completed){
		:docIndex: completed;
		:indexingActive:emit(value: false);
		:indexSummary:emit(value: BrowserStrings:formatIndexSummary(
			packages: :docIndex:packageCount(),
			specs: :docIndex:specFileCount(),
			symbols: :docIndex:symbolCount()
		));
		local Function is tcb: :onTreeUpdated;
		tcb(:docIndex:buildTreeNodes());

		:docIndex:startWatcher(onUpdated: local Function(String is changedPath){
			local Function is wTcb: :onTreeUpdated;
			wTcb(:docIndex:buildTreeNodes());
			:indexSummary:emit(value: BrowserStrings:formatIndexSummary(
				packages: :docIndex:packageCount(),
				specs: :docIndex:specFileCount(),
				symbols: :docIndex:symbolCount()
			));
			if({ :history:currentId != '' }, {
				:navigateToId(targetId: :history:currentId, recordHistory: false);
			});
			:statusText:emit(value: 'Updated: ' . changedPath);
			:notifyRedraw();
		});
		:notifyRedraw();
	}

	## Synchronously opens and indexes [dirPath] (used in tests and headless verification).
	Function of Boolean is openProjectSync(String is dirPath){
		local String is normDir: :prepareOpenDirectory(dirPath: dirPath);
		if({ normDir == '' }, { return false; });
		local DocIndex is idx: DocIndex();
		idx:indexDirectory(dir: normDir);
		:applyCompletedIndex(completed: idx);
		return true;
	}

	## Applies search results computed on a background thread and re-enables the search input.
	Function is applySearchResults(Array of String is labels, Array of String is targetIds, Boolean is hasQuery){
		:searchingActive:emit(value: false);
		:searchLabels: labels;
		:searchTargetIds: targetIds;
		local Function is scb: :onSearchUpdated;
		scb(:searchLabels, hasQuery);
		:notifyRedraw();
	}

	## Executes a symbol/doc search for [query] synchronously and notifies [onSearchUpdated].
	Function is runSearch(String is query){
		:searchLabels:clear();
		:searchTargetIds:clear();
		local String is q: query:trim();
		if({ q == '' }, {
			local Function is scb: :onSearchUpdated;
			scb(:searchLabels, false);
			:notifyRedraw();
			return;
		});

		local Array of String is hits: :docIndex:search(query: q, maxResults: 40);
		if({ hits:length() < 2 }, {
			:searchLabels:add(item: '(No matches)');
			:searchTargetIds:add(item: '');
		}, {
			local Int is i: 0;
			while({ i + 1 < hits:length() }, {
				:searchLabels:add(item: hits:get(index: i));
				:searchTargetIds:add(item: hits:get(index: i + 1));
				i: i + 2;
			});
		});
		local Function is scb: :onSearchUpdated;
		scb(:searchLabels, true);
		:notifyRedraw();
	}

	## Selects search result at [index], navigating to its target and scrolling to its anchor if present.
	Function is selectSearchResult(Int is index){
		if({ index >= 0 && index < :searchTargetIds:length() }, {
			local String is tid: :searchTargetIds:get(index: index);
			if({ tid != '' }, {
				:navigateToId(targetId: tid, recordHistory: true);
			});
		});
	}

	## Returns `true` when [target] resolves to an existing file or directory relative to [currentDocDir].
	Function of Boolean is canResolveLink(String is target){
		local String is t: target:trim();
		if({ t == '' }, { return false; });
		if({ t:sStartsWith(prefix: 'http://') || t:sStartsWith(prefix: 'https://') }, { return false; });
		local Int is hashIdx: t:sFind(needle: '#');
		local String is rel: if({ hashIdx >= 0 }, { t:sliceRunes(start: 0, end: hashIdx):trim() }, { t });
		if({ rel == '' }, { return false; });
		local String is baseDir: if({ :currentDocDir != '' }, { :currentDocDir }, { '.' });
		local String is resolved: if({ isAbsolute(path: rel) }, {
			normalize(path: rel)
		}, {
			normalize(path: join(a: baseDir, b: rel))
		});
		if({ isDir(path: resolved) }, {
			resolved: join(a: resolved, b: 'README.md');
		});
		return fileExists(path: resolved);
	}

	## Follows a Markdown link [target], handling `#anchor` jumps and relative `.md` / `.spec` navigation.
	Function is followLink(String is target){
		local String is t: target:trim();
		if({ t == '' }, { return; });
		if({ t:sStartsWith(prefix: 'http://') || t:sStartsWith(prefix: 'https://') }, {
			:statusText:emit(value: 'External link: ' . t);
			:notifyRedraw();
			return;
		});

		local Int is hashIdx: t:sFind(needle: '#');
		local String is rel: if({ hashIdx >= 0 }, { t:sliceRunes(start: 0, end: hashIdx):trim() }, { t });
		local String is frag: if({ hashIdx >= 0 }, { t:sliceRunes(start: hashIdx + 1, end: t:runeCount()):trim() }, { '' });

		if({ rel == '' }, {
			if({ frag != '' }, {
				local Function is scb: :onScrollToAnchor;
				scb(frag);
				:statusText:emit(value: 'Jumped to #' . frag);
			});
			:notifyRedraw();
			return;
		});

		local String is baseDir: if({ :currentDocDir != '' }, { :currentDocDir }, { '.' });
		local String is resolved: if({ isAbsolute(path: rel) }, {
			normalize(path: rel)
		}, {
			normalize(path: join(a: baseDir, b: rel))
		});

		if({ isDir(path: resolved) }, {
			resolved: join(a: resolved, b: 'README.md');
		});

		if({ fileExists(path: resolved) }, {
			local String is prefix: if({ resolved:sEndsWith(suffix: '.spec') }, { 'spec:' }, { 'md:' });
			local String is fullId: if({ frag != '' }, { prefix . resolved . '#' . frag }, { prefix . resolved });
			:navigateToId(targetId: fullId, recordHistory: true);
		}, {
			:statusText:emit(value: 'Target not found: ' . resolved);
			:notifyRedraw();
		});
	}

	## Polls the active [FileWatcher] for incremental disk changes.
	Function is pollWatcher(){
		:docIndex:pollWatcher();
	}

	## Stops the active [FileWatcher] and background workers.
	Function is shutdown(){
		:docIndex:stopWatcher();
		local Function is scb: :onShutdown;
		scb();
	}
}
