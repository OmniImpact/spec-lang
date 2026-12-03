#! specunit: suite

Class of SpecUnitTest is TestSpecEdit{
	replace [String] is namespace: ['specedit', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'suit', [SuitApp, InputEvent, Theme]],
		['base', 'suit', 'layout', [Column, Constraints, Node, Rect, Row, Size]],
		['base', 'scrap', [MenuBar, MenuEntry, Panel, ScrollView]],
		['base', 'wardrobe', [TreeNode, TreeView]],
		['specedit', 'model', [EditorModel, SettingsModel]],
		['specedit', 'util', [SpecEditStrings, SettingsCategory]],
		['specedit', 'viewmodel', [AboutViewModel, EditorViewModel]],
		['specedit', 'view', EditorView]
	];

	Function is testStringsAndCategories(){
		Assert:areEqualString('appearance', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:APPEARANCE));
		Assert:areEqualString('locations', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:LOCATIONS));
		Assert:areEqualString('interface', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:INTERFACE));
		Assert:areEqualInt(2, SpecEditStrings:settingsCategoryIndex(routeName: 'interface'));
		Assert:areEqualString('SpecEdit.spec', SpecEditStrings:baseName(path: '/home/user/SpecEdit.spec', fallback: 'Untitled'));
		Assert:areEqualString('Untitled', SpecEditStrings:baseName(path: '', fallback: 'Untitled'));
	}

	Function is testEditorViewModelMultiTabLifecycle(){
		local EditorViewModel is vm: EditorViewModel();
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
		local AboutViewModel is avm: AboutViewModel();
		Assert:isFalse(avm:open:current());
		avm:requestOpen();
		Assert:isTrue(avm:open:current());
		Assert:isTrue(avm:processStatsText:current():contains(needle: 'PID '));
	}

	Function is testHeadlessEditorViewRenders(){
		local EditorViewModel is vm: EditorViewModel();
		local SuitApp is app: EditorView(vm: vm):build();
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}

	Function is testScrollViewClipsHoverAndMenuClicks(){
		local Theme is theme: Theme();
		local Array of MenuEntry is fileItems: Array();
		fileItems:add(item: MenuEntry(label: 'New', onSelect: local Function(){}));
		local Array of MenuEntry is menus: Array();
		menus:add(item: MenuEntry(label: 'File', children: fileItems));
		local MenuBar is menuBar: MenuBar(menus: menus, useOsMenuBar: false, drawChrome: true);

		local Array of TreeNode is nodes: Array();
		local Int is i: 0;
		while({ i < 20 }, {
			nodes:add(item: TreeNode(id: 'n{i}', label: 'very_long_filename_that_overflows_horizontally_{i}.spec'));
			i: i + 1;
		});

		local TreeView is treeView: TreeView();
		treeView:setRoots(roots: nodes);
		local Panel is leftPane: Panel(child: treeView, widthPt: 140.0, heightPt: 140.0);
		local Panel is rightPane: Panel(widthPt: 260.0, heightPt: 140.0);

		local Row is bodyRow: Row();
		bodyRow:addChild(child: leftPane);
		bodyRow:addChild(child: rightPane);

		local Column is root: Column();
		root:addChild(child: menuBar);
		root:addChild(child: bodyRow);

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
}
