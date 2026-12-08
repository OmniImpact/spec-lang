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
		['specedit', 'util', [SpecEditStrings, SettingsCategory]],
		['specedit', 'viewmodel', [AboutViewModel, EditorViewModel]],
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

	Function is testEditorViewModelMultiTabLifecycle(){
		local EditorViewModel is vm: ();
		Assert:isFalse(vm:hasOpenDocument());
		Assert:areEqualInt(0, vm:documents:length());

		vm:newDocument();
		Assert:isTrue(vm:hasOpenDocument());
		Assert:areEqualInt(1, vm:documents:length());
		Assert:areEqualInt(0, vm:activeDocIdx);

		vm:model:undoHistory:cursor: 1;
		vm:onDocumentEdited(text: 'hello spec');
		Assert:isTrue(vm:model:dirty);
		Assert:areEqualString('hello spec', vm:model:text);

		vm:newDocument();
		Assert:areEqualInt(2, vm:documents:length());
		Assert:areEqualInt(1, vm:activeDocIdx);

		vm:reorderTab(fromIdx: 1, toIdx: 0);
		Assert:areEqualInt(0, vm:activeDocIdx);

		# Shortcut Ctrl+N opens a third tab
		Assert:isTrue(vm:handleShortcut(key: 110, ctrl: true, shift: false));
		Assert:areEqualInt(3, vm:documents:length());
	}

	Function is testAboutViewModelStats(){
		local AboutViewModel is avm: ();
		Assert:isFalse(avm:open:current());
		avm:requestOpen();
		Assert:isTrue(avm:open:current());
		Assert:isTrue(avm:processStatsText:current():contains(needle: 'PID '));
	}

	Function is testHeadlessEditorViewRenders(){
		local EditorViewModel is vm: ();
		local SuitApp is app: SuitApp(title: 'SpecEdit Test'):setRootView(view: EditorView(vm: vm));
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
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
		local EditorViewModel is vm: ();
		local EditorView is ev: (vm: vm);
		local SuitApp is app: SuitApp(title: 'SpecEdit Test'):setRootView(view: ev);
		Assert:isFalse(vm:fileTreeEnabled:current());

		# Open a document with repeated text
		vm:newDocument();
		vm:documentText:emit(value: "alpha beta\nAlpha gamma\nalpha_two beta");
		vm:onDocumentEdited(text: "alpha beta\nAlpha gamma\nalpha_two beta");

		# 1. Ctrl+F opens Find mode; Find -> Replace -> Replace All
		Assert:isTrue(vm:handleShortcut(key: 102, ctrl: true, shift: false));
		Assert:isTrue(ev:findReplaceBar:open);
		Assert:isFalse(ev:findReplaceBar:replaceMode);

		ev:findReplaceBar:findInput:setText(next: 'alpha');
		ev:findReplaceBar:refreshMatches(jumpToNearest: true);
		Assert:areEqualString('1 of 3', ev:findReplaceBar:countLabel:text);

		# Toggle Match Case -> 2 matches ('alpha' and 'alpha_two')
		ev:findReplaceBar:matchCase: true;
		ev:findReplaceBar:refreshMatches(jumpToNearest: true);
		Assert:areEqualString('1 of 2', ev:findReplaceBar:countLabel:text);

		# Toggle Whole Word -> 1 match ('alpha')
		ev:findReplaceBar:wholeWord: true;
		ev:findReplaceBar:refreshMatches(jumpToNearest: true);
		Assert:areEqualString('1 of 1', ev:findReplaceBar:countLabel:text);

		# Switch to Replace mode (Ctrl+R when in Find mode expands Replace row)
		Assert:isTrue(vm:handleShortcut(key: 114, ctrl: true, shift: false));
		Assert:isTrue(ev:findReplaceBar:open);
		Assert:isTrue(ev:findReplaceBar:replaceMode);

		ev:findReplaceBar:replaceInput:setText(next: 'omega');
		ev:findReplaceBar:replaceAll();
		Assert:isTrue(ev:editorBody:lineText(index: 0):startsWith(prefix: 'omega'));
		Assert:areEqualString('No results', ev:findReplaceBar:countLabel:text);

		# Ctrl+R again closes Replace panel
		Assert:isTrue(vm:handleShortcut(key: 114, ctrl: true, shift: false));
		Assert:isFalse(ev:findReplaceBar:open);

		# 2. File Search across files popover
		local String is tmpDir: '/tmp/specedit_search_test';
		makeDir(path: tmpDir);
		local String is sampleFile: "{{tmpDir}}/hello.spec";
		fileWriteResult(path: sampleFile, content: "first line\nsecond needle line\n"):isOk();
		ev:fileTree:setRootDir(dirPath: tmpDir);
		Assert:isTrue(vm:handleShortcut(key: 102, ctrl: true, shift: true));
		Assert:isTrue(ev:fileSearchView:popover:isOpen);
		ev:fileSearchView:queryInput:setText(next: 'needle');
		ev:fileSearchView:runSearch();
		Assert:isTrue(ev:fileSearchView:statusLabel:text:contains(needle: '1 match(es)'));
		ev:fileSearchView:close();
		Assert:isFalse(ev:fileSearchView:popover:isOpen);

		# 3. FileTreeView:matchDocumentPath defaults to Home when path is empty
		local FileTreeView is ft: ();
		ft:matchDocumentPath(filePath: '');
		Assert:isTrue(ft:rootDir != '');

		local Int is frames: app:runHeadless(durationMs: 30);
		Assert:isTrue(frames > 0);

		# 4. FileTreeView locationDropdown inside EditorView receives overlay/click events through Popover
		vm:toggleFileTree();
		app:runHeadless(durationMs: 30);
		local Int is ddX: ev:fileTree:locationDropdown:bounds:x + 10;
		local Int is ddY: ev:fileTree:locationDropdown:bounds:y + 10;
		ev:fileSearchView:popover:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: ddX, y: ddY));
		ev:fileSearchView:popover:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ddX, y: ddY));
		Assert:isTrue(ev:fileTree:locationDropdown:isOpen);

		# 5. Closing the last tab returns NavStack to Welcome (hiding workspace panels & file tree)
		Assert:areEqualString(SpecEditStrings:ROUTE_FILES, vm:activeRoute:current());
		vm:model:dirty: false;
		vm:closeTab(index: 0);
		app:runHeadless(durationMs: 30);
		Assert:isFalse(vm:hasOpenDocument());
		Assert:areEqualString(SpecEditStrings:ROUTE_WELCOME, vm:activeRoute:current());
		Assert:areEqualString(SpecEditStrings:ROUTE_WELCOME, ev:mainNav:route:current());

		# 6. EditorViewModel(files:) opens initial files and syncs EditorView on bind
		local EditorViewModel is initVm: (files: Array([sampleFile]));
		Assert:isTrue(initVm:hasOpenDocument());
		Assert:areEqualString(SpecEditStrings:ROUTE_FILES, initVm:activeRoute:current());
		local EditorView is initEv: (vm: initVm);
		local SuitApp is initApp: SuitApp(title: 'SpecEdit Test'):setRootView(view: initEv);
		Assert:areEqualInt(1, initVm:documents:length());
		Assert:areEqualString(SpecEditStrings:ROUTE_FILES, initEv:mainNav:route:current());
		Assert:isTrue(initApp:runHeadless(durationMs: 30) > 0);
	}
}
