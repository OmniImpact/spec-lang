#! Package specedit:view
#! Pure declarative MVVM View for SpecEdit built on [SuitView], [base:stitch], and [base:wardrobe].

Class of SuitView is EditorView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'fabric', Color],
		['base', 'suit', [SuitApp, InputEvent, Theme]],
		['base', 'scrap', [Dialog, MenuEntry, UndoHistory]],
		['base', 'stitch', [Bar, MenuBar, MenuContext, ScrollView, SelectDropdown, SuitView, TabContainer, Tooltip]],
		['base', 'wardrobe', [CodeEditorView, FileTreeView]],
		['base', 'wardrobe', 'file', FileDialog],
		['specedit', 'util', [SpecEditNumerics, SpecEditStrings]],
		['specedit', 'view', [AboutDialogView, ConflictAlertDialogView, ConflictBannerView, EditorHostAdapter, FileSearchPopoverView, FindReplaceBarView, UndoHistoryPopoverView, WelcomeView]],
		['specedit', 'view', 'settings', SettingsDialogView],
		['specedit', 'viewmodel', FindReplaceViewModel],
		['specedit', 'viewmodel', 'interfaces', IEditorViewModel]
	];

	IEditorViewModel is vm;
	SuitApp is attachedApp: ();

	CodeEditorView is editorBody: ();
	FileTreeView is fileTree: ();
	NavStack is mainNav: ();
	FindReplaceBarView is findReplaceBar;
	FileSearchPopoverView is fileSearchView;

	replace Function is init(IEditorViewModel is vm){
		:vm: vm;
		findReplaceBar: FindReplaceBarView(vm: vm:findReplace());
		fileSearchView: FileSearchPopoverView(vm: vm:fileSearch(), anchor: editorBody);
	}

	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
	}

	replace Function of Array of Dialog is dialogs(){
		local Array of Dialog is out: Array();
		out:add(item: AboutDialogView(vm: vm:aboutViewModel()));
		out:add(item: SettingsDialogView(vm: vm:settingsViewModel()));
		out:add(item: ConflictAlertDialogView(vm: vm:conflictViewModel()));
		out:add(item: FileDialog(
			open: vm:fileDialog():getOpen(),
			saveMode: vm:fileDialog():getSaveMode(),
			directoryMode: vm:fileDialog():getDirectoryMode(),
			dialogTitle: vm:fileDialog():getTitle(),
			suggestedName: vm:fileDialog():getSuggestedName(),
			allowMultiple: vm:fileDialog():isAllowMultiple(),
			onSelect: local Function(Array of String is paths){ vm:fileDialog():onSelected(paths: paths); },
			onCancel: local Function(){ vm:fileDialog():cancel(); }
		));
		out
	}

	local Function of TabContainer is buildTabContainer(){
		TabContainer(
			titlesEmitter: vm:tabs():getTabTitles(),
			selectedIndex: vm:tabs():getSelectedIndex(),
			pages: Array([
				Column(
					flexFlags: Array([false, true, false]),
					children: Array([
						ConflictBannerView:build(
							vm: vm:conflictViewModel(),
							onReload: local Function(){ vm:requestReloadConfirm(); },
							onOverwrite: local Function(){ vm:requestOverwriteConfirm(); },
							onOpenNew: local Function(){ vm:openConflictAsNewTab(); }
						),
						UndoHistoryPopoverView(
							vm: vm:undoHistory(),
							anchor: ScrollView(
								child: editorBody,
								horizontal: vm:getHorizontalScroll(),
								compact: true,
								showEndCaps: true,
								showJumpButtons: true
							)
						):popover,
						findReplaceBar:container
					])
				)
			]),
			draggable: true,
			closable: true,
			useBackgroundSurface: true,
			contentPaddingPt: 0.0,
			onTabChange: local Function(Int is idx){ vm:tabs():selectTab(index: idx); },
			onReorder: local Function(Int is fromIdx, Int is toIdx){ vm:tabs():reorderTab(fromIdx: fromIdx, toIdx: toIdx); },
			onRightClickTab: local Function(Int is idx, Int is x, Int is y){ vm:tabs():showTabContextMenu(index: idx, x: x, y: y); },
			onCloseTab: local Function(Int is idx){ vm:tabs():closeTab(index: idx); }
		)
	}

	local Function of EditorHostAdapter is buildHostAdapter(MenuContext is ctxMenu, Column is root){
		EditorHostAdapter(
			dirtyPathsChangedFn: local Function(Array of String is paths){ fileTree:setDirtyPaths(paths: paths); },
			fileTreeRefreshFn: local Function(){ fileTree:refreshOpenNodes(); },
			matchFileTreeFn: local Function(String is path){ fileTree:matchDocumentPath(filePath: path); },
			undoHistoryChangedFn: local Function(UndoHistory is next){ editorBody:setUndoHistory(next: next); },
			undoLimitChangedFn: local Function(Int is limit){ editorBody:setUndoLimit(maxSteps: limit); },
			restoreHistoryIndexFn: local Function(Int is index){ editorBody:restoreHistoryIndex(index: index); },
			bindFindReplaceFn: local Function(FindReplaceViewModel is frVm){
				frVm:bindTarget(
					isWritable: local Function of Boolean(){ !vm:conflictViewModel():readOnlyMode:current() },
					lineCount: local Function of Int(){ editorBody:lineCount() },
					lineText: local Function of String(Int is idx){ editorBody:lineText(index: idx) },
					cursorLine: local Function of Int(){ editorBody:getCursorLine() },
					cursorCol: local Function of Int(){ editorBody:getCursorCol() },
					isDarkTheme: local Function of Boolean(){
						editorBody:activeTheme:panel:background:fill:baseColorA():luminance() <= 0.5
					},
					clearHighlights: local Function(){ editorBody:clearInlineHighlights(); },
					addHighlight: local Function(Int is sl, Int is sc, Int is el, Int is ec, Color is c){
						editorBody:addInlineHighlight(startLine: sl, startCol: sc, endLine: el, endCol: ec, color: c);
					},
					selectRange: local Function(Int is sl, Int is sc, Int is el, Int is ec){
						editorBody:selectRange(startLine: sl, startCol: sc, endLine: el, endCol: ec);
					},
					replaceRange: local Function(Int is sl, Int is sc, Int is el, Int is ec, String is rep){
						editorBody:replaceRange(startLine: sl, startCol: sc, endLine: el, endCol: ec, replacement: rep);
					},
					focusEditor: local Function(Boolean is f){ editorBody:setFocused(next: f); }
				);
			},
			contextMenuFn: local Function(Int is x, Int is y, Array of MenuEntry is items){ ctxMenu:open(x: x, y: y, items: items); },
			undoFn: local Function(){ editorBody:undo(); },
			redoFn: local Function(){ editorBody:redo(); },
			copyFn: local Function(){ editorBody:copySelection(); },
			cutFn: local Function(){ editorBody:cutSelection(); },
			pasteFn: local Function(){ editorBody:pasteText(); },
			selectAllFn: local Function(){ editorBody:selectAll(); },
			jumpToLocationFn: local Function(Int is line, Int is col, Int is length){
				editorBody:selectRange(startLine: line, startCol: col, endLine: line, endCol: col + length);
				editorBody:setFocused(next: true);
			},
			themeChangedFn: local Function(Theme is theme, Boolean is markDirty){
				attachedApp:setTheme(theme: theme, markLayoutDirty: markDirty);
			},
			fileTreeDirtyLayoutFn: local Function(){ fileTree:markLayoutDirty(); },
			activeFileTreeDirFn: local Function of String(){ fileTree:rootDir },
			dispatchUiEventFn: local Function of Boolean(InputEvent is ev){ root:onOverlayEvent(ev: ev) || root:onEvent(ev: ev) },
			markInputHandledFn: local Function(){ attachedApp:markInputHandled(); },
			viewportResizedFn: local Function(Int is w, Int is h){ ctxMenu:viewportW: w; ctxMenu:viewportH: h; },
			requestUiRedrawFn: local Function(){ attachedApp:requestUiRedraw(); },
			requestStopFn: local Function(){ attachedApp:stop(); },
			canUndoFn: local Function of Boolean(){ editorBody:canUndo() },
			canRedoFn: local Function of Boolean(){ editorBody:canRedo() },
			canCopyFn: local Function of Boolean(){ editorBody:hasSelectedText() },
			canPasteFn: local Function of Boolean(){ editorBody:hasClipboardText() }
		)
	}

	replace Function of Node is onCreate(){
		editorBody: CodeEditorView(
			text: vm:getDocumentText(),
			filePath: vm:getActiveFilePath(),
			language: vm:getActiveLanguage(),
			wrap: vm:getWrapEnabled(),
			lineNumbers: vm:getLineNumbersEnabled(),
			monospace: vm:getMonospaceEnabled(),
			readOnly: vm:conflictViewModel():readOnlyMode,
			showBackground: BoolEmitter(initial: false),
			cursorStatus: vm:getCursorStatus(),
			focused: vm:getEditorFocused(),
			docTextDeltaPt: vm:settingsViewModel():docTextDeltaPt,
			onTextChange: local Function(String is next){ vm:onDocumentEdited(text: next); },
			onRightClickMenu: local Function(Int is x, Int is y){ vm:showEditorContextMenu(x: x, y: y); },
			defaultContextMenu: false
		);
		findReplaceBar: FindReplaceBarView(vm: vm:findReplace());
		fileTree: FileTreeView(
			minWidthPt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
			onOpenFile: local Function(String is path){ vm:openFiles(paths: Array([path])); }
		);
		fileSearchView: FileSearchPopoverView(
			vm: vm:fileSearch(),
			anchor: GridFlexH(
				panels: Array([
					GridFlexPanel(
						child: fileTree,
						sizePt: SpecEditNumerics:FILE_TREE_WIDTH_PT,
						minSizePt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
						maxSizePt: SpecEditNumerics:FILE_TREE_MAX_WIDTH_PT,
						flex: false,
						visible: vm:getFileTreeEnabled()
					),
					GridFlexPanel(
						child: buildTabContainer(),
						minSizePt: SpecEditNumerics:EDITOR_MIN_WIDTH_PT,
						flex: true
					)
				]),
				spacingPt: SpecEditNumerics:SPLIT_SPACING_PT,
				movable: true
			)
		);
		mainNav: NavStack(
			route: vm:getActiveRoute(),
			routes: Array([
				NavRoute(name: SpecEditStrings:ROUTE_WELCOME, child: WelcomeView():build(vm: vm)),
				NavRoute(name: SpecEditStrings:ROUTE_FILES, child: fileSearchView:popover)
			])
		);

		local MenuBar is topBar: (menus: vm:topMenuBarMenus(), useOsMenuBar: true, drawChrome: true);
		local Tooltip is tipOverlay: ();
		local MenuContext is ctxMenu: ();
		ctxMenu:registerShared();

		local Column is root: (
			gapPt: 0.0,
			flexFlags: Array([false, true, false, false, false]),
			children: Array([
				topBar,
				mainNav,
				Bar(
					leftText: vm:getCursorStatus(),
					rightWidgets: Array([
						SelectDropdown(
							compact: true,
							optionsEmitter: vm:syntax():getOptions(),
							selectedIndex: vm:syntax():getSelectedIndex(),
							visible: vm:syntax():getVisible(),
							onSelect: local Function(Int is idx){ vm:syntax():selectByIndex(idx: idx); }
						)
					])
				),
				tipOverlay,
				ctxMenu
			])
		);
		tipOverlay:setTarget(root: root);
		root:setScale(scale: Scale(factor: 1.0));

		attachedApp:setTheme(theme: vm:initialTheme());
		attachedApp:setMenuBar(menuBar: topBar);
		vm:bindHost(host: buildHostAdapter(ctxMenu: ctxMenu, root: root));
		attachedApp:onInput: local Function(InputEvent is ev){ vm:onAppInput(ev: ev); };
		attachedApp:onBeforeRenderUi: local Function(Int is w, Int is h, Float is _scale){ vm:onAppBeforeRender(w: w, h: h); };

		root
	}
}
