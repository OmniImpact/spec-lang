#! Package specedit:view
#! Pure declarative CIMV View for SpecEdit built on [SuitView], [base:stitch], and [base:wardrobe].

Class of SuitView is EditorView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'suit', ISuitDialog],
		['base', 'stitch', [Bar, MenuBar, MenuContext, ScrollView, SelectDropdown, SuitView, TabContainer, Tooltip]],
		['base', 'wardrobe', [AboutDialog, CodeEditorView, FileTreeView]],
		['base', 'wardrobe', 'file', FileDialog],
		['specedit', 'util', [EditorMenuController, SpecEditNumerics, SpecEditStrings]],
		['specedit', 'view', [ConflictAlertDialogView, ConflictBannerView, FileSearchPopoverView, FindReplaceBarView, UndoHistoryPopoverView, WelcomeView]],
		['specedit', 'view', 'settings', SettingsDialogView],
		['specedit', 'coordinator', 'interfaces', IEditorCoordinator]
	];

	IEditorCoordinator is coord;
	local Column is rootNode: ();
	local CodeEditorView is editorBodyNode: ();
	local FileTreeView is fileTreeNode: ();
	local MenuBar is topMenuBar: ();
	local MenuContext is ctxMenuNode: ();
	local EditorMenuController is menuCtrl: ();

	replace Function is init(IEditorCoordinator is coord){
		:coord: coord;
	}

	## Returns the root [Column] built by [onCreate].
	Function of Column is getRootNode(){ rootNode }

	## Returns the [CodeEditorView] built by [onCreate].
	Function of CodeEditorView is getEditorBody(){ editorBodyNode }

	## Returns the [FileTreeView] built by [onCreate].
	Function of FileTreeView is getFileTree(){ fileTreeNode }

	## Returns the [MenuBar] built by [onCreate].
	Function of MenuBar is getMenuBar(){ topMenuBar }

	## Returns the [MenuContext] built by [onCreate].
	Function of MenuContext is getContextMenu(){ ctxMenuNode }

	## Returns the [EditorMenuController] built by [onCreate].
	Function of EditorMenuController is getMenuController(){ menuCtrl }

	replace Function of Array of ISuitDialog is dialogs(){
		Array([
			AboutDialog(open: coord:about():getOpen()) as ISuitDialog,
			SettingsDialogView(coord: coord:settings()) as ISuitDialog,
			ConflictAlertDialogView(coord: coord:conflict()) as ISuitDialog,
			FileDialog(
				open: coord:fileDialog():getOpen(),
				saveMode: coord:fileDialog():getSaveMode(),
				directoryMode: coord:fileDialog():getDirectoryMode(),
				dialogTitle: coord:fileDialog():getTitle(),
				suggestedName: coord:fileDialog():getSuggestedName(),
				allowMultiple: coord:fileDialog():isAllowMultiple(),
				onSelect: coord:fileDialog():onSelected,
				onCancel: coord:fileDialog():cancel
			) as ISuitDialog
		])
	}

	local Function of TabContainer is buildTabContainer(CodeEditorView is editorBody){
		TabContainer(
			titlesEmitter: coord:tabs():getTabTitles(),
			selectedIndex: coord:tabs():getSelectedIndex(),
			pages: Array([
				Column(
					flexFlags: Array([false, true, false]),
					children: Array([
						ConflictBannerView:build(coord: coord:conflict()),
						UndoHistoryPopoverView:build(
							coord: coord:undoHistory(),
							anchor: ScrollView(
								child: editorBody,
								horizontal: coord:getHorizontalScroll(),
								compact: true,
								showEndCaps: true,
								showJumpButtons: true
							)
						),
						FindReplaceBarView:build(coord: coord:findReplace())
					])
				)
			]),
			draggable: true,
			closable: true,
			useBackgroundSurface: true,
			contentPaddingPt: 0.0,
			onTabChange: coord:tabs():selectTab,
			onReorder: coord:tabs():reorderTab,
			onRightClickTab: coord:tabs():showTabContextMenu,
			onCloseTab: coord:tabs():closeTab
		)
	}

	local Function of MenuBar is buildTopMenuBar(){
		local EditorMenuController is mc: ();
		menuCtrl: mc;
		return MenuBar(
			menus: mc:buildMenus(
				undoHistoryOpen: coord:undoHistory():getOpen():current(),
				wrapChecked: coord:getWrapEnabled():current(),
				lineNumsChecked: coord:getLineNumbersEnabled():current(),
				monoChecked: coord:getMonospaceEnabled():current(),
				fileTreeChecked: coord:getFileTreeEnabled():current(),
				onNew: coord:newDocument,
				onOpen: coord:requestOpen,
				onSearchFiles: coord:requestFileSearch,
				onSave: coord:requestSave,
				onSaveAs: coord:requestSaveAs,
				onSettings: coord:settings():openSettings,
				onQuit: coord:requestQuit,
				onUndo: coord:requestUndo,
				onRedo: coord:requestRedo,
				onUndoHistory: coord:requestUndoHistory,
				onCopy: coord:requestCopy,
				onCut: coord:requestCut,
				onPaste: coord:requestPaste,
				onSelectAll: coord:requestSelectAll,
				onFind: coord:requestFind,
				onReplace: coord:requestReplace,
				onToggleWrap: coord:toggleWrap,
				onToggleLineNums: coord:toggleLineNumbers,
				onToggleMono: coord:toggleMonospace,
				onToggleFileTree: coord:toggleFileTree,
				onAbout: coord:about():requestOpen
			),
			useOsMenuBar: true,
			drawChrome: true
		);
	}

	replace Function of Node is onCreate(){
		local CodeEditorView is editorBody: (
			text: coord:getDocumentText(),
			filePath: coord:getActiveFilePath(),
			language: coord:getActiveLanguage(),
			wrap: coord:getWrapEnabled(),
			lineNumbers: coord:getLineNumbersEnabled(),
			monospace: coord:getMonospaceEnabled(),
			readOnly: coord:conflict():getReadOnlyMode(),
			showBackground: BoolEmitter(initial: false),
			cursorStatus: coord:getCursorStatus(),
			focused: coord:getEditorFocused(),
			docTextDeltaPt: coord:settings():getDocTextDeltaPt(),
			onTextChange: coord:onDocumentEdited,
			onRightClickMenu: coord:showEditorContextMenu,
			defaultContextMenu: false
		);
		local FileTreeView is fileTree: (
			minWidthPt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
			onOpenFile: coord:openFile
		);
		local MenuBar is topBar: buildTopMenuBar();
		local Tooltip is tipOverlay: ();
		local MenuContext is ctxMenu: ();
		ctxMenu:registerShared();

		local Column is root: (
			gapPt: 0.0,
			flexFlags: Array([false, true, false, false, false]),
			children: Array([
				topBar,
				NavStack(
					route: coord:getActiveRoute(),
					routes: Array([
						NavRoute(name: SpecEditStrings:ROUTE_WELCOME, child: WelcomeView():build(coord: coord)),
						NavRoute(
							name: SpecEditStrings:ROUTE_FILES,
							child: FileSearchPopoverView:build(
								coord: coord:fileSearch(),
								anchor: GridFlexH(
									panels: Array([
										GridFlexPanel(
											child: fileTree,
											sizePt: SpecEditNumerics:FILE_TREE_WIDTH_PT,
											minSizePt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
											maxSizePt: SpecEditNumerics:FILE_TREE_MAX_WIDTH_PT,
											flex: false,
											visible: coord:getFileTreeEnabled()
										),
										GridFlexPanel(
											child: buildTabContainer(editorBody: editorBody),
											minSizePt: SpecEditNumerics:EDITOR_MIN_WIDTH_PT,
											flex: true
										)
									]),
									spacingPt: SpecEditNumerics:SPLIT_SPACING_PT,
									movable: true
								)
							)
						)
					])
				),
				Bar(
					leftText: coord:getCursorStatus(),
					rightWidgets: Array([
						SelectDropdown(
							compact: true,
							optionsEmitter: coord:syntax():getOptions(),
							selectedIndex: coord:syntax():getSelectedIndex(),
							visible: coord:syntax():getVisible(),
							onSelect: coord:syntax():selectByIndex
						)
					])
				),
				tipOverlay,
				ctxMenu
			])
		);
		tipOverlay:setTarget(root: root);
		root:setScale(scale: Scale(factor: 1.0));

		rootNode: root;
		editorBodyNode: editorBody;
		fileTreeNode: fileTree;
		topMenuBar: topBar;
		ctxMenuNode: ctxMenu;

		root
	}
}
