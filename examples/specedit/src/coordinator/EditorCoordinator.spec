#! Package specedit:coordinator
#! Top-level CIMV Coordinator for SpecEdit: owns multi-document tabs, reactive Emitters, menus, and sub-coordinators.

Class of BaseCoordinator, IEditorCoordinator is EditorCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'sys', Time],
		['base', 'suit', [InputEvent, KeyCode, KeyMod, Theme]],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', [MenuEntry, UndoHistory]],
		['specedit', 'model', EditorModel],
		['specedit', 'coordinator', [
			AboutCoordinator, BaseCoordinator, ConflictCoordinator, EditorMenuController,
			FileDialogCoordinator, FileSearchCoordinator, FindReplaceCoordinator,
			SettingsCoordinator, SyntaxCoordinator, TabsCoordinator, UndoHistoryCoordinator
		]],
		['specedit', 'coordinator', 'interfaces', [
			IAboutCoordinator, IConflictCoordinator, IEditorCoordinator, IEditorHost, NoOpEditorHost,
			IFileDialogCoordinator, IFileSearchCoordinator, IFileStore, NoOpFileStore,
			IFindReplaceCoordinator, ISettingsCoordinator, ISettingsStore, NoOpSettingsStore,
			ISyntaxCoordinator, ITabsCoordinator, IUndoHistoryCoordinator
		]],
		['specedit', 'util', [SpecEditMenus, SpecEditNumerics, SpecEditStrings]]
	];

	EditorModel is model: ();
	Array of EditorModel is documents: Array();
	Array of UndoHistory is docHistories: Array();
	UndoHistory is activeUndoHistory: (maxSteps: SpecEditNumerics:UNDO_LIMIT_DEFAULT, useLineCol: true);
	Int is activeDocIdx: -1;
	IEditorHost is host: NoOpEditorHost();
	IFileStore is fileStore: NoOpFileStore();
	ISettingsStore is settingsStore: NoOpSettingsStore();
	Boolean is hasHost: false;

	TextEmitter is title: (initial: SpecEditStrings:APP_NAME);
	BoolEmitter is running: (initial: true);
	TextEmitter is activeRoute: (initial: SpecEditStrings:ROUTE_WELCOME);
	BoolEmitter is wrapEnabled: (initial: false);
	BoolEmitter is horizontalScroll: (initial: true);
	BoolEmitter is editorFocused: (initial: true);
	BoolEmitter is lineNumbersEnabled: (initial: false);
	BoolEmitter is monospaceEnabled: (initial: true);
	BoolEmitter is fileTreeEnabled: (initial: false);
	TextEmitter is documentText: (initial: '');
	TextEmitter is activeFilePath: (initial: '');
	TextEmitter is activeLanguage: (initial: '');
	TextEmitter is cursorStatus: (initial: '');

	TabsCoordinator is tabsVm: ();
	SyntaxCoordinator is syntaxVm: ();
	FileDialogCoordinator is fileDialogVm: ();
	FindReplaceCoordinator is findReplaceVm: ();
	FileSearchCoordinator is fileSearchVm: ();
	UndoHistoryCoordinator is undoHistoryVm: ();
	AboutCoordinator is aboutVm: ();
	ConflictCoordinator is conflictVm: ();
	SettingsCoordinator is settingsVm: ();
	String is watchedFilePath: '';
	Int is lastTreeMonitorMs: 0;
	Array of MenuEntry is menuBarMenus: Array();
	EditorMenuController is menuController: ();
	Time is monitorClock: ();

	## Initializes Coordinator state, loads user settings defaults, builds the menu toolbar,
	## and opens any initial [files] passed on startup.
	replace Function is init(
		Array of String is files: Array(),
		IFileStore is fileStore: NoOpFileStore(),
		ISettingsStore is settingsStore: NoOpSettingsStore()
	){
		:fileStore: fileStore;
		:settingsStore: settingsStore;
		model: EditorModel(documentName: SpecEditStrings:UNTITLED);
		documents: Array();
		docHistories: Array();
		activeUndoHistory: UndoHistory(maxSteps: SpecEditNumerics:UNDO_LIMIT_DEFAULT, useLineCol: true);
		activeDocIdx: -1;
		aboutVm: AboutCoordinator();
		conflictVm: ConflictCoordinator();
		settingsVm: SettingsCoordinator(store: settingsStore, fileStore: fileStore);
		tabsVm: TabsCoordinator(
			onSelect: selectTab,
			onReorder: reorderTab,
			onClose: closeTab,
			onContextMenu: showTabContextMenu
		);
		syntaxVm: SyntaxCoordinator(
			onLanguageSelected: local Function(String is langId){
				setDocumentLanguage(langId: langId);
				if { hasHost } then { host:onRequestUiRedraw(); }
			}
		);
		fileDialogVm: FileDialogCoordinator(
			onSelected: onFileDialogSelected
		);
		findReplaceVm: FindReplaceCoordinator();
		fileSearchVm: FileSearchCoordinator(
			fileStore: fileStore,
			activeFileProvider: activeFilePath:current,
			treeRootProvider: local Function of String(){
				if { hasHost } then { return host:activeFileTreeDir(); }
				''
			},
			onOpenResult: openFileSearchResult
		);
		undoHistoryVm: UndoHistoryCoordinator(
			onOpenChanged: local Function(Boolean is _open){ refreshMenuStates(); },
			onRestore: restoreUndoHistory,
			historyProvider: local Function of UndoHistory(){ activeUndoHistory }
		);
		settingsVm:bindUndoLimitHandler(onUndoLimitChange: applyUndoLimit);
		conflictVm:bindBannerActions(
			onReload: requestReloadConfirm,
			onOverwrite: requestOverwriteConfirm,
			onOpenNew: openConflictAsNewTab
		);
		# Seed editor toggles from persisted interface defaults so new sessions match user preferences.
		wrapEnabled: BoolEmitter(initial: settingsVm:model:defaultWrap);
		horizontalScroll: BoolEmitter(initial: !settingsVm:model:defaultWrap);
		editorFocused: BoolEmitter(initial: true);
		monospaceEnabled: BoolEmitter(initial: settingsVm:model:defaultMonospace);
		fileTreeEnabled: BoolEmitter(initial: false);
		title: TextEmitter(initial: computeTitle());
		menuBarMenus: buildMenuBarMenus();
		refreshMenuStates();
		if { files:length() > 0 } then {
			openFiles(paths: files);
		}
	}

	replace Function of TextEmitter is getActiveRoute(){ activeRoute }
	replace Function of BoolEmitter is getWrapEnabled(){ wrapEnabled }
	replace Function of BoolEmitter is getHorizontalScroll(){ horizontalScroll }
	replace Function of BoolEmitter is getEditorFocused(){ editorFocused }
	replace Function of BoolEmitter is getLineNumbersEnabled(){ lineNumbersEnabled }
	replace Function of BoolEmitter is getMonospaceEnabled(){ monospaceEnabled }
	replace Function of BoolEmitter is getFileTreeEnabled(){ fileTreeEnabled }
	replace Function of TextEmitter is getDocumentText(){ documentText }
	replace Function of TextEmitter is getActiveFilePath(){ activeFilePath }
	replace Function of TextEmitter is getActiveLanguage(){ activeLanguage }
	replace Function of TextEmitter is getCursorStatus(){ cursorStatus }
	replace Function of ITabsCoordinator is tabs(){ tabsVm }
	replace Function of ISyntaxCoordinator is syntax(){ syntaxVm }
	replace Function of IFileDialogCoordinator is fileDialog(){ fileDialogVm }
	replace Function of IFindReplaceCoordinator is findReplace(){ findReplaceVm }
	replace Function of IFileSearchCoordinator is fileSearch(){ fileSearchVm }
	replace Function of IUndoHistoryCoordinator is undoHistory(){ undoHistoryVm }
	replace Function of IAboutCoordinator is about(){ aboutVm }
	replace Function of IConflictCoordinator is conflict(){ conflictVm }
	replace Function of ISettingsCoordinator is settings(){ settingsVm }
	replace Function of Array of MenuEntry is topMenuBarMenus(){ menuBarMenus }

	replace Function is openFile(String is path){
		openFiles(paths: Array([path]));
	}

	## Returns `true` when at least one document tab is open and [activeDocIdx] is valid.
	##
	## @return: Whether an active document is currently open.
	Function of Boolean is hasOpenDocument(){
		return documents:length() > 0 && activeDocIdx >= 0 && activeDocIdx < documents:length();
	}

	local Function of String is computeTitle(){
		if { !hasOpenDocument() } then { return SpecEditStrings:APP_NAME; }
		local String is base: SpecEditStrings:baseTitle(documentName: model:documentName);
		return if({ model:dirty }, { SpecEditStrings:dirtyTitle(base: base) }, { base });
	}

	local Function of String is baseName(String is path){
		return SpecEditStrings:baseName(path: path, fallback: SpecEditStrings:UNTITLED);
	}

	local Function of Theme is buildTheme(ThemePreset is preset, Float is baseTextPt){
		local Theme is t: Theme:forPreset(preset: preset);
		t:sizes:baseTextPt: baseTextPt;
		t:sizes:uiScaleFactor: settingsVm:model:zoomFactor();
		return t;
	}

	replace Function of Theme is initialTheme(){
		buildTheme(preset: settingsVm:model:themePreset, baseTextPt: settingsVm:model:baseTextPt)
	}

	## Binds the [IEditorHost] contract implementation and pushes initial tab, tree, undo, and syntax state.
	replace Function is bindHost(IEditorHost is host){
		:host: host;
		hasHost: true;
		settingsVm:bindHandlers(
			onThemeChange: local Function(ThemePreset is preset, Float is baseTextPt){
				:host:onThemeChanged(theme: buildTheme(preset: preset, baseTextPt: baseTextPt), markDirty: false);
			},
			onZoomChange: local Function(Float is z){
				local Theme is zoomed: buildTheme(preset: settingsVm:model:themePreset, baseTextPt: settingsVm:model:baseTextPt);
				zoomed:sizes:uiScaleFactor: z;
				:host:onThemeChanged(theme: zoomed, markDirty: true);
			},
			onDocTextDeltaChange: local Function(Float is _d){
				:host:onRequestUiRedraw();
			},
			onPinnedChange: local Function(){
				:host:onFileTreeDirtyLayout();
				:host:onRequestUiRedraw();
			},
			onDefaultsChange: local Function(Boolean is mono, Boolean is wrap, Boolean is showTree){
				applyInterfaceDefaults(mono: mono, wrap: wrap, showTree: showTree);
				:host:onRequestUiRedraw();
			},
			onAddLocation: local Function(){ requestPinLocation(); },
			getActiveDir: local Function of String(){ :host:activeFileTreeDir() }
		);
		:host:bindFindReplace(frCoord: findReplaceVm);
		syncTabs();
		syncFileTreeDirtyPaths();
		:host:onUndoHistoryChanged(next: activeUndoHistory);
		:host:onUndoLimitChanged(limit: settingsVm:model:undoLimit);
		if { fileTreeEnabled:current() } then {
			:host:onMatchFileTreeToDocument(path: activeFilePath:current());
		}
		syncSyntaxState();
		refreshMenuStates();
	}

	local Function is syncFileTreeDirtyPaths(){
		if { !hasHost } then { return; }
		local Array of String is dirtyList: Array();
		documents:each(action: local Function(EditorModel is d){
			if { d:dirty && d:filePath != '' } then {
				dirtyList:add(item: d:filePath);
			}
		});
		host:onDirtyPathsChanged(paths: dirtyList);
	}

	local Function is syncTabs(){
		tabsVm:sync(documents: documents, activeIdx: activeDocIdx);
	}

	local Function is syncSyntaxState(){
		if { !hasOpenDocument() } then {
			activeLanguage:emit(value: '');
			syntaxVm:sync(hasOpenDoc: false, filePath: '', langOverride: '');
			return;
		}
		activeLanguage:emit(value: model:languageOverride);
		syntaxVm:sync(hasOpenDoc: true, filePath: model:filePath, langOverride: model:languageOverride);
	}

	Function is applyUndoLimit(Int is limit){
		activeUndoHistory:setLimit(maxSteps: limit);
		docHistories:each(action: local Function(UndoHistory is h){
			h:setLimit(maxSteps: limit);
		});
		if { hasHost } then {
			host:onUndoLimitChanged(limit: limit);
		}
		refreshMenuStates();
	}

	## Sets an explicit syntax language override for the active document.
	##
	## @param langId: Highlighter ID (e.g. `'spec'`, `'plain'`), or `''` for auto-detect.
	Function is setDocumentLanguage(String is langId){
		if { !hasOpenDocument() } then { return; }
		model:languageOverride: langId;
		syncSyntaxState();
	}

	## Opens the syntax-language picker context menu at ([x], [y]) in window coordinates.
	##
	## @param x: Pointer X coordinate.
	## @param y: Pointer Y coordinate.
	Function is showSyntaxMenu(Int is x, Int is y){
		if { !hasOpenDocument() || !hasHost } then { return; }
		local String is detectedName: syntaxVm:resolveDisplayName(langOverride: '', path: model:filePath);
		local String is curOverride: model:languageOverride;
		local Array of MenuEntry is items: Array();
		items:add(item: SpecEditMenus:radio(
			label: SpecEditStrings:SYNTAX_AUTO_PREFIX . detectedName . SpecEditStrings:SYNTAX_AUTO_SUFFIX,
			checked: (curOverride == ''),
			onSelect: local Function(){ setDocumentLanguage(langId: ''); }
		));
		items:add(item: SpecEditMenus:radio(
			label: SpecEditStrings:SYNTAX_PLAIN_LABEL,
			checked: (curOverride == SpecEditStrings:SYNTAX_PLAIN_ID),
			onSelect: local Function(){ setDocumentLanguage(langId: SpecEditStrings:SYNTAX_PLAIN_ID); }
		));
		local Array of String is regIds: syntaxVm:syntaxIds();
		local Array of String is regNames: syntaxVm:syntaxNames();
		times regIds:length() { (Int is i)
			local String is lid: regIds:get(index: i);
			items:add(item: SpecEditMenus:radio(
				label: regNames:get(index: i),
				checked: (curOverride == lid),
				onSelect: local Function(){ setDocumentLanguage(langId: lid); }
			));
		}
		host:onContextMenu(x: x, y: y, items: items);
	}

	local Function is activateDocument(Int is idx){
		if { idx < 0 || idx >= documents:length() } then { return; }
		activeDocIdx: idx;
		model: documents:get(index: idx);
		activeUndoHistory: docHistories:get(index: idx);
		activeUndoHistory:setLimit(maxSteps: settingsVm:model:undoLimit);
		if { hasHost } then {
			host:onUndoHistoryChanged(next: activeUndoHistory);
		}
		undoHistoryVm:refreshIfOpen();
		activeRoute:emit(value: SpecEditStrings:ROUTE_FILES);
		documentText:emit(value: model:text);
		activeFilePath:emit(value: model:filePath);
		cursorStatus:emit(value: SpecEditStrings:DEFAULT_CURSOR_STATUS);
		conflictVm:syncForDocument(doc: model);
		title:emit(value: computeTitle());
		syncSyntaxState();
		syncTabs();
		syncFileTreeDirtyPaths();
		if { settingsVm:model:defaultShowFileTree && !fileTreeEnabled:current() } then {
			setFileTreeEnabled(next: true);
		}
		refreshMenuStates();
		# Check for external disk edits immediately when a tab gains focus, and sync FileWatcher.
		syncFileWatcher();
		checkActiveFileChanges();
	}

	## Updates toolbar/menu item visibility and enabled flags to match the active document and selection.
	Function is refreshMenuStates(){
		local Boolean is hasDoc: hasOpenDocument();
		local Boolean is writable: hasDoc && !model:readOnly;
		local Boolean is hasUndo: if({ writable && hasHost }, { host:canUndo() }, { false });
		local Boolean is hasRedo: if({ writable && hasHost }, { host:canRedo() }, { false });
		local Boolean is hasSel: if({ hasDoc && hasHost }, { host:canCopy() }, { false });
		local Boolean is hasClip: if({ writable && hasHost }, { host:canPaste() }, { false });
		menuController:refresh(
			hasDoc: hasDoc,
			dirty: model:dirty,
			writable: writable,
			hasText: model:text:length() > 0,
			undoHistoryOpen: undoHistoryVm:open:current(),
			hasUndo: hasUndo,
			hasRedo: hasRedo,
			hasSel: hasSel,
			hasClip: hasClip
		);
	}

	local Function of Array of MenuEntry is buildMenuBarMenus(){
		menuController:buildMenus(
			undoHistoryOpen: undoHistoryVm:open:current(),
			wrapChecked: wrapEnabled:current(),
			lineNumsChecked: lineNumbersEnabled:current(),
			monoChecked: monospaceEnabled:current(),
			fileTreeChecked: fileTreeEnabled:current(),
			onNew: local Function(){ newDocument(); },
			onOpen: local Function(){ requestOpen(); },
			onSearchFiles: local Function(){ requestFileSearch(); },
			onSave: local Function(){ requestSave(); },
			onSaveAs: local Function(){ requestSaveAs(); },
			onSettings: local Function(){ settingsVm:openSettings(); },
			onQuit: local Function(){ requestQuit(); },
			onUndo: local Function(){ requestUndo(); },
			onRedo: local Function(){ requestRedo(); },
			onUndoHistory: local Function(){ requestUndoHistory(); },
			onCopy: local Function(){ requestCopy(); },
			onCut: local Function(){ requestCut(); },
			onPaste: local Function(){ requestPaste(); },
			onSelectAll: local Function(){ requestSelectAll(); },
			onFind: local Function(){ requestFind(); },
			onReplace: local Function(){ requestReplace(); },
			onToggleWrap: local Function(){ toggleWrap(); },
			onToggleLineNums: local Function(){ toggleLineNumbers(); },
			onToggleMono: local Function(){ toggleMonospace(); },
			onToggleFileTree: local Function(){ toggleFileTree(); },
			onAbout: local Function(){ requestAbout(); }
		)
	}

	## Opens a fresh untitled document tab and switches to the Files workspace route.
	replace Function is newDocument(){
		local EditorModel is doc: (documentName: SpecEditStrings:UNTITLED);
		documents:add(item: doc);
		docHistories:add(item: UndoHistory(maxSteps: settingsVm:model:undoLimit, useLineCol: true));
		activateDocument(idx: documents:length() - 1);
	}

	## Opens the file-chooser dialog in Open File mode.
	replace Function is requestOpen(){
		fileDialogVm:openForFiles();
	}

	## Opens the file-chooser dialog in folder-selection mode to pin a location in Settings.
	Function is requestPinLocation(){
		fileDialogVm:openForPinDir();
	}

	## Saves the active document to its existing path, or falls back to Save As when untitled.
	Function is requestSave(){
		if { !hasOpenDocument() } then { return; }
		if { model:filePath != '' } then {
			saveDocumentToPath(path: model:filePath);
			return;
		}
		requestSaveAs();
	}

	## Opens the file-chooser dialog in Save As mode with a suggested filename.
	Function is requestSaveAs(){
		if { !hasOpenDocument() } then { return; }
		local String is suggested: if({ model:filePath != '' }, { baseName(path: model:filePath) }, { '' });
		fileDialogVm:openForSave(suggested: suggested);
	}

	Function is cancelOpen(){
		fileDialogVm:cancel();
	}

	Function is onFileDialogSelected(Array of String is paths){
		if { paths:length() == 0 } then {
			fileDialogVm:pinMode: false;
			fileDialogVm:dirMode:emit(value: false);
			return;
		}
		if { fileDialogVm:pinMode } then {
			fileDialogVm:pinMode: false;
			fileDialogVm:dirMode:emit(value: false);
			settingsVm:pinPath(path: paths:get(index: 0));
			return;
		}
		if { fileDialogVm:saveMode:current() } then {
			saveDocumentToPath(path: paths:get(index: 0));
			return;
		}
		openFiles(paths: paths);
	}

	local Function is saveDocumentToPath(String is path){
		if { !hasOpenDocument() || path == '' } then { return; }
		local Boolean is ok: fileStore:writeText(path: path, content: model:text);
		if { ok } then {
			model:filePath: path;
			model:documentName: baseName(path: path);
			model:diskText: model:text;
			model:diskSize: fileStore:fileSize(path: path);
			model:dirty: false;
			model:savedCursor: activeUndoHistory:cursor;
			model:conflictPending: false;
			model:readOnly: false;
			conflictVm:clear();
			activeFilePath:emit(value: path);
			title:emit(value: computeTitle());
			syncSyntaxState();
			syncTabs();
			syncFileTreeDirtyPaths();
			refreshMenuStates();
		}
	}

	## Opens selected files into tabs (reusing already-open tabs or replacing an empty initial Untitled tab).
	replace Function is openFiles(Array of String is paths){
		fileDialogVm:open:emit(value: false);
		if { paths:length() == 0 } then { return; }
		paths:each(action: local Function(String is path){
			local Int is existingIdx: -1;
			local Int is k: 0;
			while { k < documents:length() && existingIdx < 0 } {
				if { documents:get(index: k):filePath == path } then {
					existingIdx: k;
				}
				k++;
			}

			if { existingIdx >= 0 } then {
				activateDocument(idx: existingIdx);
			} else {
				local String is content: fileStore:readText(path: path, default: '');
				local Boolean is reuseEmpty: (documents:length() == 1) && (model:filePath == '') && (model:text == '') && (!model:dirty);
				if { reuseEmpty } then {
					model:filePath: path;
					model:documentName: baseName(path: path);
					model:text: content;
					model:diskText: content;
					model:diskSize: fileStore:fileSize(path: path);
					model:dirty: false;
					model:conflictPending: false;
					model:readOnly: false;
					docHistories:set(index: 0, item: UndoHistory(maxSteps: settingsVm:model:undoLimit, useLineCol: true));
					activateDocument(idx: 0);
				} else {
					local EditorModel is doc: (documentName: baseName(path: path));
					doc:filePath: path;
					doc:text: content;
					doc:diskText: content;
					doc:diskSize: fileStore:fileSize(path: path);
					doc:dirty: false;
					doc:conflictPending: false;
					doc:readOnly: false;
					documents:add(item: doc);
					docHistories:add(item: UndoHistory(maxSteps: settingsVm:model:undoLimit, useLineCol: true));
					activateDocument(idx: documents:length() - 1);
				}
			}
		});
	}

	## Switches the active editor tab to [index].
	##
	## @param index: Zero-based tab index.
	Function is selectTab(Int is index){
		activateDocument(idx: index);
	}

	## Reorders an open tab from [fromIdx] to [toIdx] while preserving active-tab selection.
	##
	## @param fromIdx: Original tab index.
	## @param toIdx: Target tab index.
	Function is reorderTab(Int is fromIdx, Int is toIdx){
		local Int is n: documents:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local EditorModel is moved: documents:get(index: fromIdx);
		local UndoHistory is movedHist: docHistories:get(index: fromIdx);
		local Array of EditorModel is nextDocs: Array();
		local Array of UndoHistory is nextHists: Array();
		times n { (Int is i)
			if { i == toIdx && toIdx < fromIdx } then {
				nextDocs:add(item: moved);
				nextHists:add(item: movedHist);
			}
			if { i != fromIdx } then {
				nextDocs:add(item: documents:get(index: i));
				nextHists:add(item: docHistories:get(index: i));
			}
			if { i == toIdx && toIdx > fromIdx } then {
				nextDocs:add(item: moved);
				nextHists:add(item: movedHist);
			}
		}
		documents: nextDocs;
		docHistories: nextHists;
		activeDocIdx: match(when: [
			{ activeDocIdx == fromIdx }: { toIdx },
			{ fromIdx < activeDocIdx && activeDocIdx <= toIdx }: { activeDocIdx - 1 },
			{ toIdx <= activeDocIdx && activeDocIdx < fromIdx }: { activeDocIdx + 1 },
			else: { activeDocIdx }
		]);
		syncTabs();
	}

	local Function is performCloseTab(Int is index){
		if { index < 0 || index >= documents:length() } then { return; }
		if { documents:length() == 1 } then {
			performCloseAllTabs();
			return;
		}
		documents:removeAt(index: index);
		docHistories:removeAt(index: index);
		local Int is nextActive: activeDocIdx;
		if { index < activeDocIdx } then {
			nextActive: activeDocIdx - 1;
		}
		if { nextActive >= documents:length() } then {
			nextActive: documents:length() - 1;
		}
		activateDocument(idx: nextActive);
	}

	local Function is performCloseOtherTabs(Int is keepIndex){
		if { keepIndex < 0 || keepIndex >= documents:length() } then { return; }
		local EditorModel is kept: documents:get(index: keepIndex);
		local UndoHistory is keptHist: docHistories:get(index: keepIndex);
		documents: Array([kept]);
		docHistories: Array([keptHist]);
		activateDocument(idx: 0);
	}

	local Function is performCloseAllTabs(){
		documents: Array();
		docHistories: Array();
		activeDocIdx: -1;
		model: EditorModel(documentName: SpecEditStrings:UNTITLED);
		activeUndoHistory: UndoHistory(maxSteps: settingsVm:model:undoLimit, useLineCol: true);
		activeRoute:emit(value: SpecEditStrings:ROUTE_WELCOME);
		documentText:emit(value: '');
		activeFilePath:emit(value: '');
		cursorStatus:emit(value: '');
		conflictVm:clear();
		syncFileWatcher();
		title:emit(value: computeTitle());
		syncSyntaxState();
		syncTabs();
		syncFileTreeDirtyPaths();
		refreshMenuStates();
	}

	## Closes the tab at [index], prompting first if it has unsaved changes.
	##
	## @param index: Zero-based tab index to close.
	Function is closeTab(Int is index){
		if { index < 0 || index >= documents:length() } then { return; }
		local EditorModel is doc: documents:get(index: index);
		if { doc:dirty } then {
			conflictVm:requestUnsavedCloseConfirm(
				message: SpecEditStrings:UNSAVED_CLOSE_MSG_PREFIX . doc:documentName . SpecEditStrings:UNSAVED_CLOSE_MSG_SUFFIX,
				onConfirm: local Function(){ performCloseTab(index: index); }
			);
			return;
		}
		performCloseTab(index: index);
	}

	## Closes every open tab except [keepIndex], prompting first if any targeted tab is unsaved.
	##
	## @param keepIndex: Index of the tab to keep open.
	Function is closeOtherTabs(Int is keepIndex){
		if { keepIndex < 0 || keepIndex >= documents:length() } then { return; }
		local Boolean is anyDirty: false;
		times documents:length() { (Int is i)
			if { i != keepIndex && documents:get(index: i):dirty } then { anyDirty: true; }
		}
		if { anyDirty } then {
			conflictVm:requestUnsavedCloseConfirm(
				message: SpecEditStrings:UNSAVED_CLOSE_MULTI_MSG,
				onConfirm: local Function(){ performCloseOtherTabs(keepIndex: keepIndex); }
			);
			return;
		}
		performCloseOtherTabs(keepIndex: keepIndex);
	}

	## Closes all open tabs and returns to Welcome, prompting first if any tab has unsaved changes.
	Function is closeAllTabs(){
		local Boolean is anyDirty: false;
		documents:each(action: local Function(EditorModel is d){
			if { d:dirty } then { anyDirty: true; }
		});
		if { anyDirty } then {
			conflictVm:requestUnsavedCloseConfirm(
				message: SpecEditStrings:UNSAVED_CLOSE_MULTI_MSG,
				onConfirm: local Function(){ performCloseAllTabs(); }
			);
			return;
		}
		performCloseAllTabs();
	}

	## Opens the right-click context menu for the tab at [index] at ([x], [y]).
	##
	## @param index: Zero-based tab index.
	## @param x: Pointer X coordinate.
	## @param y: Pointer Y coordinate.
	Function is showTabContextMenu(Int is index, Int is x, Int is y){
		local Array of MenuEntry is items: Array([
			SpecEditMenus:closeOthers(enabled: documents:length() > 1, onSelect: local Function(){ closeOtherTabs(keepIndex: index); }),
			SpecEditMenus:closeAll(enabled: documents:length() > 0, onSelect: local Function(){ closeAllTabs(); })
		]);
		host:onContextMenu(x: x, y: y, items: items);
	}

	## Opens the editor body right-click context menu (Cut/Copy/Paste) at ([x], [y]).
	replace Function is showEditorContextMenu(Int is x, Int is y){
		local Boolean is hasDoc: hasOpenDocument();
		local Boolean is writable: hasDoc && !model:readOnly;
		local Boolean is hasSel: if({ hasDoc && hasHost }, { host:canCopy() }, { false });
		local Boolean is hasClip: if({ writable && hasHost }, { host:canPaste() }, { false });
		local Array of MenuEntry is items: Array([
			SpecEditMenus:cut(enabled: hasSel && writable, onSelect: local Function(){ requestCut(); }),
			SpecEditMenus:copy(enabled: hasSel, onSelect: local Function(){ requestCopy(); }),
			SpecEditMenus:paste(enabled: hasClip, onSelect: local Function(){ requestPaste(); })
		]);
		host:onContextMenu(x: x, y: y, items: items);
	}

	## Syncs edited buffer text from the editor view into the active [EditorModel] and marks it dirty.
	##
	## @param text: Updated full document text.
	replace Function is onDocumentEdited(String is text){
		if { !hasOpenDocument() || model:readOnly } then { return; }
		model:text: text;
		local String is normText: text:replaceAll(search: "\r\n", replacement: "\n");
		local String is normDisk: model:diskText:replaceAll(search: "\r\n", replacement: "\n");
		local Boolean is atSavedCursor: (model:savedCursor >= 0 && activeUndoHistory:cursor == model:savedCursor);
		local Boolean is nextDirty: (!atSavedCursor) && (normText != normDisk);
		if { nextDirty != model:dirty } then {
			model:dirty: nextDirty;
			title:emit(value: computeTitle());
			syncTabs();
			syncFileTreeDirtyPaths();
		}
		refreshMenuStates();
		undoHistoryVm:refreshIfOpen();
		findReplaceVm:refreshIfOpen();
	}

	## Checks whether the active file has changed on disk; locks it read-only and shows the conflict banner if so.
	Function is checkActiveFileChanges(){
		if { !hasOpenDocument() || model:filePath == '' || model:conflictPending } then { return; }
		if { !fileStore:exists(path: model:filePath) } then { return; }
		local String is diskNow: fileStore:readText(path: model:filePath, default: model:diskText);
		if { diskNow != model:diskText } then {
			conflictVm:triggerConflict(doc: model);
			refreshMenuStates();
		}
	}

	## Starts or updates the file watch on the active document's path for external changes.
	Function is syncFileWatcher(){
		if { !hasOpenDocument() || model:filePath == '' } then {
			if { fileStore:isWatching() } then { fileStore:stopWatch(); }
			watchedFilePath: '';
			return;
		}
		if { model:filePath != watchedFilePath || !fileStore:isWatching() } then {
			watchedFilePath: model:filePath;
			fileStore:watchFile(
				path: model:filePath,
				debounceMs: 80,
				onChanged: local Function(){ checkActiveFileChanges(); }
			);
		}
	}

	## Polls [fileStore] for native disk-change events, plus fallback/tree monitoring.
	##
	## @param nowMs: Current monotonic clock in milliseconds.
	Function is stepFileMonitor(Int is nowMs){
		if { fileStore:isWatching() } then {
			fileStore:pollWatch(timeoutMs: 0);
		}
		if { conflictVm:shouldPollMonitor(nowMs: nowMs) } then {
			checkActiveFileChanges();
		}
		if { hasHost && fileTreeEnabled:current() && (nowMs - lastTreeMonitorMs >= SpecEditNumerics:TREE_MONITOR_INTERVAL_MS) } then {
			lastTreeMonitorMs: nowMs;
			host:onFileTreeRefresh();
		}
	}

	## Opens a confirmation alert dialog before reloading from disk over unsaved changes.
	replace Function is requestReloadConfirm(){
		if { !hasOpenDocument() } then { return; }
		conflictVm:requestReloadConfirm(docName: model:documentName, onConfirm: local Function(){ reloadActiveFromDisk(); });
	}

	## Opens a confirmation alert dialog before overwriting external disk changes.
	replace Function is requestOverwriteConfirm(){
		if { !hasOpenDocument() } then { return; }
		conflictVm:requestOverwriteConfirm(docName: model:documentName, onConfirm: local Function(){ overwriteDiskFromActive(); });
	}

	local Function is reloadActiveFromDisk(){
		if { !hasOpenDocument() || model:filePath == '' } then { return; }
		local String is diskNow: fileStore:readText(path: model:filePath, default: model:diskText);
		model:text: diskNow;
		model:diskText: diskNow;
		model:diskSize: fileStore:fileSize(path: model:filePath);
		model:dirty: false;
		model:savedCursor: 0;
		model:conflictPending: false;
		model:readOnly: false;
		documentText:emit(value: diskNow);
		conflictVm:clear();
		syncFileWatcher();
		title:emit(value: computeTitle());
		syncTabs();
		syncFileTreeDirtyPaths();
		refreshMenuStates();
	}

	local Function is overwriteDiskFromActive(){
		if { !hasOpenDocument() || model:filePath == '' } then { return; }
		saveDocumentToPath(path: model:filePath);
	}

	## Copies the active document into a new background tab, reloads the existing tab from disk, and notifies the user.
	replace Function is openConflictAsNewTab(){
		if { !hasOpenDocument() } then { return; }
		local String is origName: model:documentName;
		local EditorModel is copyDoc: (documentName: origName . SpecEditStrings:COPY_SUFFIX);
		copyDoc:text: model:text;
		copyDoc:dirty: true;
		copyDoc:languageOverride: model:languageOverride;
		documents:add(item: copyDoc);
		docHistories:add(item: UndoHistory(maxSteps: settingsVm:model:undoLimit, useLineCol: true));
		reloadActiveFromDisk();
		conflictVm:showBackgroundCopyNotice(docName: origName);
	}

	Function is requestUndo(){
		if { hasHost } then { host:onUndo(); }
		undoHistoryVm:refreshIfOpen();
		refreshMenuStates();
	}

	Function is requestRedo(){
		if { hasHost } then { host:onRedo(); }
		undoHistoryVm:refreshIfOpen();
		refreshMenuStates();
	}

	Function is requestUndoHistory(){
		undoHistoryVm:toggle();
	}

	Function is restoreUndoHistory(Int is index){
		if { !hasOpenDocument() || !hasHost || model:readOnly } then { return; }
		host:onRestoreHistoryIndex(index: index);
		refreshMenuStates();
	}

	## Invokes the bound editor copy action.
	Function is requestCopy(){
		if { hasHost } then { host:onCopy(); }
	}

	## Invokes the bound editor cut action.
	Function is requestCut(){
		if { hasHost } then { host:onCut(); }
	}

	## Invokes the bound editor paste action.
	Function is requestPaste(){
		if { hasHost } then { host:onPaste(); }
	}

	## Invokes the bound editor select-all action.
	Function is requestSelectAll(){
		if { hasHost } then { host:onSelectAll(); }
	}

	## Opens or toggles the in-editor Find panel.
	Function is requestFind(){
		if { !hasOpenDocument() } then { return; }
		findReplaceVm:openFind();
	}

	## Opens or toggles the in-editor Find & Replace panel.
	Function is requestReplace(){
		if { !hasOpenDocument() } then { return; }
		findReplaceVm:openReplace();
	}

	## Jumps to the next in-editor search match.
	Function is requestFindNext(){
		if { hasOpenDocument() } then { findReplaceVm:findNext(); }
	}

	## Jumps to the previous in-editor search match.
	Function is requestFindPrev(){
		if { hasOpenDocument() } then { findReplaceVm:findPrev(); }
	}

	## Opens or toggles the Find Across Files popover.
	Function is requestFileSearch(){
		fileSearchVm:toggle();
	}

	local Function of Boolean is closeSearchOverlays(){
		if { fileSearchVm:open:current() } then {
			fileSearchVm:close();
			return true;
		}
		if { findReplaceVm:open:current() } then {
			findReplaceVm:close();
			return true;
		}
		return false;
	}

	## Opens [path] from a File Search result and jumps to ([line], [col]).
	Function is openFileSearchResult(String is path, Int is line, Int is col, Int is length){
		openFiles(paths: Array([path]));
		if { hasHost } then {
			host:onJumpToLocation(line: line, col: col, length: length);
		}
	}

	## Toggles word wrapping in the editor and updates the View menu checkmark.
	Function is toggleWrap(){
		local Boolean is next: !wrapEnabled:current();
		wrapEnabled:emit(value: next);
		horizontalScroll:emit(value: !next);
		menuController:wrapItem:checked: next;
	}

	## Toggles gutter line numbers and updates the View menu checkmark.
	Function is toggleLineNumbers(){
		local Boolean is next: !lineNumbersEnabled:current();
		lineNumbersEnabled:emit(value: next);
		menuController:lineNumsItem:checked: next;
	}

	## Toggles monospace font mode and updates the View menu checkmark.
	Function is toggleMonospace(){
		local Boolean is next: !monospaceEnabled:current();
		monospaceEnabled:emit(value: next);
		menuController:monospaceItem:checked: next;
	}

	local Function is setFileTreeEnabled(Boolean is next){
		local Boolean is wasOpen: fileTreeEnabled:current();
		fileTreeEnabled:emit(value: next);
		menuController:fileTreeItem:checked: next;
		# Match the file tree root to the active document only on the off -> on transition.
		if { !wasOpen && next && hasHost } then {
			host:onMatchFileTreeToDocument(path: activeFilePath:current());
		}
	}

	## Applies persisted Interface defaults to the active editor toggles and menu checkmarks.
	##
	## @param mono: Default monospace font flag.
	## @param wrap: Default word-wrap flag.
	## @param showTree: Default file-tree sidebar visibility flag.
	Function is applyInterfaceDefaults(Boolean is mono, Boolean is wrap, Boolean is showTree){
		monospaceEnabled:emit(value: mono);
		menuController:monospaceItem:checked: mono;
		wrapEnabled:emit(value: wrap);
		horizontalScroll:emit(value: !wrap);
		menuController:wrapItem:checked: wrap;
		setFileTreeEnabled(next: showTree);
	}

	## Toggles the workspace file-tree sidebar visibility and updates the View menu checkmark.
	Function is toggleFileTree(){
		setFileTreeEnabled(next: !fileTreeEnabled:current());
	}

	## Refreshes process stats and opens the About dialog.
	Function is requestAbout(){
		aboutVm:requestOpen();
	}

	## Handles OS window close requests; returns `true` to close immediately, or `false` to hold for confirmation.
	Function of Boolean is requestWindowClose(){
		local Int is dirtyCount: 0;
		local String is firstDirtyName: '';
		documents:each(action: local Function(EditorModel is d){
			if { d:dirty } then {
				dirtyCount++;
				if { firstDirtyName == '' } then { firstDirtyName: d:documentName; }
			}
		});
		if { dirtyCount == 0 } then { return true; }
		local String is msg: if({ dirtyCount == 1 }, {
			SpecEditStrings:UNSAVED_CLOSE_MSG_PREFIX . firstDirtyName . SpecEditStrings:UNSAVED_CLOSE_MSG_SUFFIX
		}, {
			SpecEditStrings:UNSAVED_CLOSE_MULTI_MSG
		});
		conflictVm:requestUnsavedCloseConfirm(
			message: msg,
			onConfirm: local Function(){ running:emit(value: false); }
		);
		return false;
	}

	## Command invoked by menu/keyboard bindings to exit the application.
	Function is requestQuit(){
		if { requestWindowClose() } then {
			running:emit(value: false);
		}
	}

	## Handles raw key events forwarded from the view shell.
	Function of Boolean is onKeyEvent(Int is key, Boolean is pressed, Int is mods){
		if { !pressed } then { return false; }
		local Boolean is shift: KeyMod:hasShift(mods: mods);
		local Boolean is ctrl: KeyMod:hasCtrl(mods: mods);
		if { key == KeyCode:ESC } then {
			if { closeSearchOverlays() } then { return true; }
		}
		if { key == SpecEditNumerics:KEY_F3 && hasOpenDocument() } then {
			if { shift } then { findReplaceVm:findPrev(); } else { findReplaceVm:findNext(); }
			return true;
		}
		return handleShortcut(key: key, ctrl: ctrl, shift: shift);
	}

	## Routes application input events through shortcut handling and UI fallback dispatch.
	replace Function is onAppInput(InputEvent is ev){
		local Boolean is handled: false;
		match ev when [
			InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
				handled: onKeyEvent(key: key, pressed: pressed, mods: mods);
			},
			else: {}
		]
		if { !handled && hasHost } then {
			handled: host:onDispatchUiEvent(ev: ev);
		}
		if { handled } then {
			if { hasHost } then { host:onMarkInputHandled(); }
			refreshMenuStates();
			if { hasHost } then { host:onRequestUiRedraw(); }
		}
	}

	## Advances background file monitoring and viewport state before each UI frame.
	replace Function is onAppBeforeRender(Int is w, Int is h, Float is _scale){
		if { !running:current() } then {
			if { hasHost } then { host:onRequestStop(); }
			return;
		}
		stepFileMonitor(nowMs: monitorClock:nowMs());
		if { hasHost } then { host:onViewportResized(w: w, h: h); }
	}

	## Handles system-wide keyboard shortcuts across Welcome and Files containers.
	Function of Boolean is handleShortcut(Int is key, Boolean is ctrl, Boolean is shift){
		if { !ctrl } then { return false; }
		if { key == 102 || key == 70 } then {
			if { shift } then {
				requestFileSearch();
			} else {
				requestFind();
			}
			return true;
		}
		if { key == 114 || key == 82 } then { requestReplace(); return true; }
		if { key == 110 || key == 78 } then { newDocument(); return true; }
		if { key == 111 || key == 79 } then { requestOpen(); return true; }
		if { key == 115 || key == 83 } then {
			if { shift } then { requestSaveAs(); } else { requestSave(); }
			return true;
		}
		if { key == 119 || key == 87 } then {
			if { hasOpenDocument() } then { closeTab(index: activeDocIdx); }
			return true;
		}
		if { key == 113 || key == 81 } then { requestQuit(); return true; }
		return false;
	}
}
