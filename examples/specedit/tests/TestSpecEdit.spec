#! specunit: suite

Class of SpecUnitTest is TestSpecEdit{
	replace [String] is namespace: ['specedit', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'suit', [SuitApp, InputEvent, Theme]],
		['base', 'suit', 'layout', [Column, Constraints, Rect, Row]],
		['base', 'scrap', MenuEntry],
		['base', 'stitch', [MenuBar, Panel]],
		['base', 'sys', [as Dir(), as File()]],
		['base', 'wardrobe', [FileTreeView, TreeNode, TreeView]],
		['specedit', 'util', [EditorHostAdapter, FileStoreAdapter, SettingsCategory, SpecEditStrings]],
		['specedit', 'coordinator', [AboutCoordinator, EditorCoordinator]],
		['specedit', 'view', EditorView]
	];

	replace [Str] is testGroup: ['examples', 'specedit'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testStringsAndCategories(){
		Assert:areEqualString('appearance', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:APPEARANCE));
		Assert:areEqualString('locations', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:LOCATIONS));
		Assert:areEqualString('interface', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:INTERFACE));
		Assert:areEqualInt(2, SpecEditStrings:settingsCategoryIndex(routeName: 'interface'));
		Assert:areEqualString('SpecEdit.spec', SpecEditStrings:baseName(path: '/home/user/SpecEdit.spec', fallback: 'Untitled'));
		Assert:areEqualString('Untitled', SpecEditStrings:baseName(path: '', fallback: 'Untitled'));
	}

	Function is testEditorCoordinatorMultiTabLifecycle(){
		local EditorCoordinator is coord: (fileStore: FileStoreAdapter());
		Assert:isFalse(coord:hasOpenDocument());
		Assert:areEqualInt(0, coord:documents:length());

		coord:newDocument();
		Assert:isTrue(coord:hasOpenDocument());
		Assert:areEqualInt(1, coord:documents:length());
		Assert:areEqualInt(0, coord:activeDocIdx);

		coord:onDocumentEdited(text: 'hello spec');
		Assert:isTrue(coord:model:dirty);
		Assert:areEqualString('hello spec', coord:model:text);

		coord:newDocument();
		Assert:areEqualInt(2, coord:documents:length());
		Assert:areEqualInt(1, coord:activeDocIdx);

		coord:reorderTab(fromIdx: 1, toIdx: 0);
		Assert:areEqualInt(0, coord:activeDocIdx);

		# Shortcut Ctrl+N opens a third tab
		Assert:isTrue(coord:handleShortcut(key: 110, ctrl: true, shift: false));
		Assert:areEqualInt(3, coord:documents:length());
	}

	Function is testAboutCoordinatorStats(){
		local AboutCoordinator is ac: ();
		Assert:isFalse(ac:open:current());
		ac:requestOpen();
		Assert:isTrue(ac:open:current());
		Assert:isTrue(ac:processStatsText:current():contains(needle: 'PID '));
	}

	Function is testHeadlessEditorViewRenders(){
		local EditorCoordinator is coord: (fileStore: FileStoreAdapter());
		local SuitApp is app: SuitApp(title: 'SpecEdit Test'):setRootView(view: EditorView(coord: coord));
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}

	Function is testFileTreeMatchesOnlyOnOpen(){
		local EditorCoordinator is coord: (fileStore: FileStoreAdapter());
		coord:settingsVm:model:defaultShowFileTree: false;
		coord:fileTreeEnabled:emit(value: false);
		local SpyTreeHost is spy: ();
		coord:bindHost(host: spy);
		coord:newDocument();
		coord:newDocument();

		# Ensure file tree starts closed regardless of persisted user settings.
		if { coord:fileTreeEnabled:current() } then { coord:toggleFileTree(); }
		spy:matchCount: 0;
		Assert:isFalse(coord:fileTreeEnabled:current());
		Assert:areEqualInt(0, spy:matchCount);
		coord:toggleFileTree();
		Assert:isTrue(coord:fileTreeEnabled:current());
		Assert:areEqualInt(1, spy:matchCount);

		# While already open, switching tabs or opening another tab does NOT jump the file tree.
		coord:selectTab(index: 0);
		coord:newDocument();
		Assert:areEqualInt(1, spy:matchCount);

		# Closing the file tree does not match; re-opening matches once more.
		coord:toggleFileTree();
		Assert:isFalse(coord:fileTreeEnabled:current());
		Assert:areEqualInt(1, spy:matchCount);
		coord:toggleFileTree();
		Assert:isTrue(coord:fileTreeEnabled:current());
		Assert:areEqualInt(2, spy:matchCount);
	}

	Function is testScrollViewClipsHoverAndMenuClicks(){
		local Theme is theme: ();
		local Array of MenuEntry is fileItems: Array();
		fileItems:add(item: MenuEntry(label: 'New', onSelect: local Function(){}));
		local Array of MenuEntry is menus: Array();
		menus:add(item: MenuEntry(label: 'File', children: fileItems));
		local MenuBar is menuBar: (menus: menus, useOsMenuBar: false, drawChrome: true);

		local Array of TreeNode is nodes: Array();
		local Int is i: 0;
		while { i < 20 } {
			nodes:add(item: TreeNode(id: 'n{i}', label: 'very_long_filename_that_overflows_horizontally_{i}.spec'));
			i: i + 1;
		}

		local TreeView is treeView: ();
		treeView:setRoots(roots: nodes);
		local Panel is leftPane: (child: treeView, widthPt: 140.0, heightPt: 140.0);
		local Panel is rightPane: (widthPt: 260.0, heightPt: 140.0);

		local Row is bodyRow: (children: Array([leftPane as Node, rightPane as Node]));
		local Column is root: (children: Array([menuBar as Node, bodyRow as Node]));

		root:applyTheme(theme: theme);
		root:measure(c: Constraints(minW: 400, maxW: 400, minH: 200, maxH: 200));
		root:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 200));

		# 1. Moving mouse over the right pane (inside wide TreeBody bounds, outside treeView:bodyScroll viewport) must not hover TreeBody
		local Int is insideY: treeView:bodyScroll:bounds:y + 10;
		root:onEvent(ev: InputEvent:PointerMotion(x: 250, y: insideY));
		Assert:areEqualInt(-1, treeView:bodyNode:hoverIdx);

		# Moving inside treeView:bodyScroll hovers a row, then moving to right pane clears hover
		root:onEvent(ev: InputEvent:PointerMotion(x: 30, y: insideY));
		Assert:isTrue(treeView:bodyNode:hoverIdx >= 0);
		root:onEvent(ev: InputEvent:PointerMotion(x: 250, y: insideY));
		Assert:areEqualInt(-1, treeView:bodyNode:hoverIdx);

		# 2. Scroll down so TreeBody:bounds:y extends upward over MenuBar, then click the File menu
		treeView:bodyScroll:scrollTo(y: 40, animate: false);
		root:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 200));

		local Int is menuClickX: 20;
		local Int is menuClickY: menuBar:bounds:y + (menuBar:bounds:height / 2);
		root:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: menuClickX, y: menuClickY));
		root:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: menuClickX, y: menuClickY));
		Assert:areEqualInt(0, menuBar:openIndex);
		Assert:areEqualString('', treeView:bodyNode:selectedId);
	}

	Function is testFindReplaceAndFileSearchAndTreeMatch(){
		local EditorCoordinator is coord: (fileStore: FileStoreAdapter());
		local EditorView is ev: (coord: coord);
		local SuitApp is app: SuitApp(title: 'SpecEdit Test'):setRootView(view: ev);
		coord:bindHost(host: EditorHostAdapter(
			app: app,
			root: ev:getRootNode(),
			editorBody: ev:getEditorBody(),
			fileTree: ev:getFileTree(),
			ctxMenu: ev:getContextMenu(),
			menuController: ev:getMenuController(),
			onKeyInput: coord:onKeyInput,
			onInputHandled: coord:onInputHandled
		));
		Assert:isFalse(coord:fileTreeEnabled:current());

		# Open a document with repeated text
		coord:newDocument();
		coord:documentText:emit(value: "alpha beta\nAlpha gamma\nalpha_two beta");
		coord:onDocumentEdited(text: "alpha beta\nAlpha gamma\nalpha_two beta");

		# 1. Ctrl+F opens Find mode; Find -> Replace -> Replace All
		Assert:isTrue(coord:handleShortcut(key: 102, ctrl: true, shift: false));
		Assert:isTrue(coord:findReplaceVm:open:current());
		Assert:isFalse(coord:findReplaceVm:replaceMode:current());

		coord:findReplaceVm:onFindQueryChanged(query: 'alpha');
		Assert:areEqualString('1 of 3', coord:findReplaceVm:countText:current());

		# Toggle Match Case -> 2 matches ('alpha' and 'alpha_two')
		coord:findReplaceVm:toggleMatchCase();
		Assert:areEqualString('1 of 2', coord:findReplaceVm:countText:current());

		# Toggle Whole Word -> 1 match ('alpha')
		coord:findReplaceVm:toggleWholeWord();
		Assert:areEqualString('1 of 1', coord:findReplaceVm:countText:current());

		# Switch to Replace mode (Ctrl+R when in Find mode expands Replace row)
		Assert:isTrue(coord:handleShortcut(key: 114, ctrl: true, shift: false));
		Assert:isTrue(coord:findReplaceVm:open:current());
		Assert:isTrue(coord:findReplaceVm:replaceMode:current());

		coord:findReplaceVm:onReplaceQueryChanged(replacement: 'omega');
		coord:findReplaceVm:replaceAll();
		Assert:isTrue(coord:model:text:startsWith(prefix: 'omega'));
		Assert:areEqualString('No results', coord:findReplaceVm:countText:current());

		# Ctrl+R again closes Replace panel
		Assert:isTrue(coord:handleShortcut(key: 114, ctrl: true, shift: false));
		Assert:isFalse(coord:findReplaceVm:open:current());

		# 2. File Search across files popover
		local String is tmpDir: '/tmp/specedit_search_test';
		makeDir(path: tmpDir);
		local String is sampleFile: "{{tmpDir}}/hello.spec";
		fileWriteResult(path: sampleFile, content: "first line\nsecond needle line\n"):isOk();
		Assert:isTrue(coord:handleShortcut(key: 102, ctrl: true, shift: true));
		Assert:isTrue(coord:fileSearchVm:open:current());
		coord:fileSearchVm:syncLocations(activeFilePath: sampleFile, treeRootDir: tmpDir);
		coord:fileSearchVm:onQueryChanged(query: 'needle');
		coord:fileSearchVm:runSearch();
		coord:fileSearchVm:stepSearch(budgetMs: 0);
		Assert:isFalse(coord:fileSearchVm:searching:current());
		Assert:isTrue(coord:fileSearchVm:statusText:current():contains(needle: '1 match(es)'));
		local [Array of String] is rows: coord:fileSearchVm:resultRows:current();
		Assert:areEqualInt(expected: 1, actual: rows:length());
		Assert:areEqualString(expected: 'hello.spec', actual: rows:get(index: 0):get(index: 0));
		Assert:areEqualString(expected: '2', actual: rows:get(index: 0):get(index: 1));
		Assert:areEqualString(expected: 'second needle line', actual: rows:get(index: 0):get(index: 2));
		coord:fileSearchVm:selectResult(idx: 0);
		Assert:isTrue(coord:fileSearchVm:open:current());
		if { coord:findReplaceVm:open:current() } then { coord:findReplaceVm:close(); }
		Assert:isFalse(coord:onKeyInput(key: 256, pressed: true, ctrl: false, shift: false, isEscape: true));
		Assert:isTrue(coord:fileSearchVm:open:current());
		Assert:areEqualInt(expected: 1, actual: coord:searchHighlightLine);
		coord:cursorStatus:emit(value: 'Ln 1, Col 1');
		Assert:areEqualInt(expected: -1, actual: coord:searchHighlightLine);
		coord:fileSearchVm:close();
		Assert:isFalse(coord:fileSearchVm:open:current());

		# 3. FileTreeView:matchDocumentPath defaults to Home when path is empty
		local FileTreeView is ft: ();
		ft:matchDocumentPath(filePath: '');
		Assert:isTrue(ft:rootDir != '');

		local Int is frames: app:runHeadless(durationMs: 30);
		Assert:isTrue(frames > 0);

		# 4. Closing all tabs returns active route to Welcome
		Assert:areEqualString(SpecEditStrings:ROUTE_FILES, coord:activeRoute:current());
		while { coord:hasOpenDocument() } {
			coord:model:dirty: false;
			coord:closeTab(index: coord:activeDocIdx);
		}
		app:runHeadless(durationMs: 30);
		Assert:isFalse(coord:hasOpenDocument());
		Assert:areEqualString(SpecEditStrings:ROUTE_WELCOME, coord:activeRoute:current());

		# 5. EditorCoordinator(files:) opens initial files and renders headlessly
		local EditorCoordinator is initCoord: (files: Array([sampleFile]), fileStore: FileStoreAdapter());
		Assert:isTrue(initCoord:hasOpenDocument());
		Assert:areEqualString(SpecEditStrings:ROUTE_FILES, initCoord:activeRoute:current());
		local EditorView is initEv: (coord: initCoord);
		local SuitApp is initApp: SuitApp(title: 'SpecEdit Test'):setRootView(view: initEv);
		Assert:areEqualInt(1, initCoord:documents:length());
		Assert:areEqualString(SpecEditStrings:ROUTE_FILES, initCoord:activeRoute:current());
		Assert:isTrue(initApp:runHeadless(durationMs: 30) > 0);
	}
}

Class of NoOpEditorHost is SpyTreeHost{
	replace [String] is namespace: ['specedit', 'tests'];

	merge [[String]] is using: [
		['specedit', 'coordinator', 'interfaces', NoOpEditorHost]
	];

	Int is matchCount: 0;

	replace Function is onMatchFileTreeToDocument(String is _path){
		matchCount++;
	}
}
