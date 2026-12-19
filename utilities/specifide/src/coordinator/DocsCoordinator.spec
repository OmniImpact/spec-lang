#! Package specifide:coordinator
#! Feature coordinator indexing project docs asynchronously and driving `DocsToolView` + `DocsPageView`.

## Implements [IDocsCoordinator] over [DocIndexer] with background indexing and navigation history.
Class of IDocsCoordinator is DocsCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'sys', SpinLock],
		['base', 'wardrobe', TreeNode],
		['specifide', 'coordinator', 'interfaces', [IDocsCoordinator, IIdeHost, NoOpIdeHost]],
		['specifide', 'model', DocSearchHit],
		['specifide', 'util', DocIndexer]
	];

	local IIdeHost is host: NoOpIdeHost();
	local Function is spawnTask: local Function(Function is _task){};
	local Boolean is hasSpawner: false;
	local Function(String) is onOpenDocsTabCb: local Function(String is _title){};
	local SpinLock is lock: ();
	local Int is runGen: 0;
	local Array of DocIndexer is readyIndexQueue: Array();
	local Array of Int is readyGenQueue: Array();

	local String is projectDir: '';
	local DocIndexer is indexer: ();
	local Array of TreeNode is roots: Array();
	local Array of DocSearchHit is currentHits: Array();
	local Array of String is history: Array();
	local Int is historyIdx: -1;

	local BoolEmitter is indexingEm: (initial: false);
	local TextEmitter is statusEm: (initial: 'Open a project to browse documentation.');
	local IntEmitter is revEm: (initial: 0);
	local TextEmitter is queryEm: (initial: '');
	local BoolEmitter is hasQueryEm: (initial: false);
	local ListEmitter of Array of String is searchRowsEm: (initial: []);
	local TextEmitter is docTitleEm: (initial: 'Docs');
	local TextEmitter is docMdEm: (initial: "# Documentation Browser\n\nSelect a guide, package, or type from the **Docs** panel to inspect documentation.");
	local BoolEmitter is canBackEm: (initial: false);
	local BoolEmitter is canForwardEm: (initial: false);

	## Initializes [DocsCoordinator] with [host], [spawnTask], [enableWorker], and [onOpenDocsTab].
	replace Function is init(
		IIdeHost is host: NoOpIdeHost(),
		Function is spawnTask: local Function(Function is _task){},
		Boolean is enableWorker: false,
		Function(String) is onOpenDocsTab: local Function(String is _title){}
	){
		:host: host;
		:spawnTask: spawnTask;
		hasSpawner: enableWorker;
		onOpenDocsTabCb: onOpenDocsTab;
	}

	## Invalidates in-flight indexing jobs and clears callbacks during teardown.
	Function is destroy(){
		lock:lock();
		runGen: runGen + 1;
		readyIndexQueue: Array();
		readyGenQueue: Array();
		lock:unlock();
		host: NoOpIdeHost();
		onOpenDocsTabCb: local Function(String is _title){};
	}

	## Updates the active project directory, clears stale state, and triggers indexing.
	Function is setProjectDir(String is dirPath){
		if { projectDir == dirPath } then { return; }
		projectDir: dirPath;
		indexer: DocIndexer();
		roots: Array();
		currentHits: Array();
		history: Array();
		historyIdx: -1;
		canBackEm:emit(value: false);
		canForwardEm:emit(value: false);
		searchRowsEm:emit(value: []);
		revEm:emit(value: revEm:current() + 1);
		if { dirPath == '' } then {
			statusEm:emit(value: 'Open a project to browse documentation.');
			return;
		}
		refreshIndex();
	}

	replace Function of BoolEmitter is indexing(){ return indexingEm; }
	replace Function of TextEmitter is statusText(){ return statusEm; }
	replace Function of IntEmitter is treeRevision(){ return revEm; }
	replace Function of Array of TreeNode is treeRoots(){ return roots; }
	replace Function of TextEmitter is searchQuery(){ return queryEm; }
	replace Function of BoolEmitter is hasSearchQuery(){ return hasQueryEm; }
	replace Function of ListEmitter of Array of String is searchRows(){ return searchRowsEm; }
	replace Function of TextEmitter is activeDocTitle(){ return docTitleEm; }
	replace Function of TextEmitter is activeDocMarkdown(){ return docMdEm; }
	replace Function of BoolEmitter is canBack(){ return canBackEm; }
	replace Function of BoolEmitter is canForward(){ return canForwardEm; }

	replace Function is refreshIndex(){
		if { projectDir == '' } then { return; }
		lock:lock();
		runGen: runGen + 1;
		local Int is myGen: runGen;
		lock:unlock();
		indexingEm:emit(value: true);
		statusEm:emit(value: 'Indexing docs...');
		host:requestUiRedraw();
		if { !hasSpawner } then { return; }
		local String is rootCopy: projectDir;
		local >>DocsCoordinator<< is selfQ: ();
		selfQ:push(item: :);
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local DocsCoordinator is selfRef: selfQ:pop(default: DocsCoordinator());
			local DocIndexer is nextIdx: ();
			nextIdx:indexDirectory(dirPath: rootCopy);
			selfRef:finishIndexWorker(gen: myGen, nextIdx: nextIdx);
		});
	}

	local Function is finishIndexWorker(Int is gen, DocIndexer is nextIdx){
		lock:lock();
		if { runGen == gen } then {
			readyIndexQueue:add(item: nextIdx);
			readyGenQueue:add(item: gen);
		}
		lock:unlock();
		host:requestUiRedraw();
	}

	## Drains completed background index builds onto the UI thread.
	Function is pollResults(){
		local Array of DocIndexer is done: Array();
		local Array of Int is gens: Array();
		lock:lock();
		local Int is activeGen: runGen;
		times readyIndexQueue:length() { (Int is i)
			done:add(item: readyIndexQueue:get(index: i));
			gens:add(item: readyGenQueue:get(index: i, default: -1));
		}
		readyIndexQueue:clear();
		readyGenQueue:clear();
		lock:unlock();
		if { done:length() == 0 } then { return; }
		times done:length() { (Int is i)
			if { gens:get(index: i, default: -1) == activeGen } then {
				indexer: done:get(index: i);
				roots: indexer:buildTreeRoots();
				indexingEm:emit(value: false);
				statusEm:emit(value: "{{indexer:fileCount()}} files · {{indexer:packageCount()}} packages");
				revEm:emit(value: revEm:current() + 1);
				applySearch(query: queryEm:current());
				host:requestUiRedraw();
			}
		}
	}

	local Function is applySearch(String is query){
		currentHits: indexer:search(query: query);
		local [Array of String] is rows: [];
		times currentHits:length() { (Int is i)
			local DocSearchHit is h: currentHits:get(index: i);
			rows:push(item: Array([h:kindLabel, h:title, h:subtitle]));
		}
		searchRowsEm:emit(value: rows);
	}

	replace Function is setSearchQuery(String is query){
		queryEm:emit(value: query);
		hasQueryEm:emit(value: query:trim() != '');
		applySearch(query: query);
		host:requestUiRedraw();
	}

	local Function is syncNavEmitters(){
		canBackEm:emit(value: historyIdx > 0);
		canForwardEm:emit(value: historyIdx >= 0 && historyIdx < history:length() - 1);
	}

	local Function is showTarget(String is targetId, Boolean is pushHistory){
		if { targetId == '' || targetId:startsWith(prefix: 'group:') } then { return; }
		if { pushHistory } then {
			while { history:length() > historyIdx + 1 } {
				history:removeAt(index: history:length() - 1);
			}
			history:add(item: targetId);
			historyIdx: history:length() - 1;
		}
		local String is title: indexer:titleForTarget(targetId: targetId);
		docTitleEm:emit(value: title);
		docMdEm:emit(value: indexer:renderTarget(targetId: targetId));
		syncNavEmitters();
		local Function(String) is openCb: onOpenDocsTabCb;
		openCb(title);
		host:requestUiRedraw();
	}

	replace Function is openTreeNode(TreeNode is node){
		showTarget(targetId: node:id, pushHistory: true);
	}

	replace Function is openSearchHitAt(Int is index){
		if { index < 0 || index >= currentHits:length() } then { return; }
		showTarget(targetId: currentHits:get(index: index):targetId, pushHistory: true);
	}

	replace Function is goBack(){
		if { historyIdx <= 0 } then { return; }
		historyIdx: historyIdx - 1;
		showTarget(targetId: history:get(index: historyIdx), pushHistory: false);
	}

	replace Function is goForward(){
		if { historyIdx < 0 || historyIdx >= history:length() - 1 } then { return; }
		historyIdx: historyIdx + 1;
		showTarget(targetId: history:get(index: historyIdx), pushHistory: false);
	}

	replace Function is followLink(String is target){
		if { indexer:canResolve(targetId: target) } then {
			showTarget(targetId: target, pushHistory: true);
		}
	}

	replace Function of Boolean is canResolveLink(String is target){
		return indexer:canResolve(targetId: target);
	}
}
