#! Package specedit:viewmodel
#! Pure ViewModel for SpecEdit: owns multi-document tabs, reactive Emitters, ToolbarConfig, context menus, and commands.

Class of BaseViewModel is EditorViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'sys', [as File(), as Process(), Dir, FileWatcher, FileWatchEvent]],
		['base', 'scrap', [MenuEntry, MenuEntryKind, TextEditOp, UndoHistory]],
		['specedit', 'model', EditorModel],
		['specedit', 'viewmodel', [AboutViewModel, ConflictViewModel, SettingsViewModel]],
		['specedit', 'util', [SpecEditMenus, EditorIcons]]
	];

	EditorModel is model: EditorModel();
	Array of EditorModel is documents: Array();
	Int is activeDocIdx: -1;
	Function is onTabsChanged: local Function(Array of String is _labels, Int is _selectedIdx){};
	Function is onDirtyPathsChanged: local Function(Array of String is _paths){};
	Function is onFileTreeRefresh: local Function(){};
	Function is onUndoHistoryChanged: local Function(UndoHistory is _next){};
	Function is onUndoLimitChanged: local Function(Int is _limit){};
	Function is onRestoreHistoryIndex: local Function(Int is _idx){};
	Function of String is syntaxNameProvider: local Function of String(String is _langOverride, String is _path){ SpecEditStrings:SYNTAX_PLAIN_LABEL };
	Function of Array of String is syntaxIdsProvider: local Function of Array of String(){ Array() };
	Function of Array of String is syntaxNamesProvider: local Function of Array of String(){ Array() };
	Boolean is hasEditorHost: false;
	Boolean is hasFileTreeHost: false;
	EditorIcons is icons: EditorIcons();
	Function is onContextMenu: local Function(Int is _x, Int is _y, Array of MenuEntry is _items){};

	TextEmitter is title: TextEmitter(initial: SpecEditStrings:APP_NAME);
	BoolEmitter is running: BoolEmitter(initial: true);
	TextEmitter is activeRoute: TextEmitter(initial: SpecEditStrings:ROUTE_WELCOME);
	BoolEmitter is fileDialogOpen: BoolEmitter(initial: false);
	BoolEmitter is fileDialogSaveMode: BoolEmitter(initial: false);
	BoolEmitter is fileDialogDirMode: BoolEmitter(initial: false);
	Boolean is fileDialogPinMode: false;
	TextEmitter is fileDialogTitle: TextEmitter(initial: SpecEditStrings:FILE_DIALOG_TITLE);
	TextEmitter is fileDialogSuggestedName: TextEmitter(initial: '');
	BoolEmitter is aboutOpen: BoolEmitter(initial: false);
	BoolEmitter is wrapEnabled: BoolEmitter(initial: false);
	BoolEmitter is lineNumbersEnabled: BoolEmitter(initial: false);
	BoolEmitter is monospaceEnabled: BoolEmitter(initial: true);
	BoolEmitter is fileTreeEnabled: BoolEmitter(initial: false);
	TextEmitter is documentText: TextEmitter(initial: '');
	TextEmitter is activeFilePath: TextEmitter(initial: '');
	TextEmitter is activeLanguage: TextEmitter(initial: '');
	TextEmitter is cursorStatus: TextEmitter(initial: '');
	TextEmitter is syntaxStatus: TextEmitter(initial: '');
	Float is windowWidthPt: 800.0;
	Float is windowHeightPt: 600.0;
	AboutViewModel is aboutVm: AboutViewModel();
	ConflictViewModel is conflictVm: ConflictViewModel();
	SettingsViewModel is settingsVm: SettingsViewModel();
	FileWatcher is fileWatcher: FileWatcher();
	String is watchedFilePath: '';
	Int is lastTreeMonitorMs: 0;
	Boolean is allowMultipleFiles: false;
	Array of MenuEntry is menuBarMenus: Array();
	MenuEntry is editMenu: SpecEditMenus:emptyItem();
	MenuEntry is viewMenu: SpecEditMenus:emptyItem();

	MenuEntry is saveItem: SpecEditMenus:emptyItem();
	MenuEntry is saveAsItem: SpecEditMenus:emptyItem();
	MenuEntry is undoItem: SpecEditMenus:emptyItem();
	MenuEntry is redoItem: SpecEditMenus:emptyItem();
	MenuEntry is undoHistoryItem: SpecEditMenus:emptyItem();
	MenuEntry is cutItem: SpecEditMenus:emptyItem();
	MenuEntry is copyItem: SpecEditMenus:emptyItem();
	MenuEntry is pasteItem: SpecEditMenus:emptyItem();
	MenuEntry is selectAllItem: SpecEditMenus:emptyItem();
	MenuEntry is wrapItem: SpecEditMenus:emptyItem();
	MenuEntry is lineNumsItem: SpecEditMenus:emptyItem();
	MenuEntry is monospaceItem: SpecEditMenus:emptyItem();
	MenuEntry is fileTreeItem: SpecEditMenus:emptyItem();

	Function is undoHandler: local Function(){};
	Function is redoHandler: local Function(){};
	Function is undoHistoryOpenHandler: local Function(){};
	Function is undoHistoryRefreshHandler: local Function(){};
	Boolean is undoHistoryOpen: false;
	Function is copyHandler: local Function(){};
	Function is cutHandler: local Function(){};
	Function is pasteHandler: local Function(){};
	Function is selectAllHandler: local Function(){};
	Function is canUndoHandler: local Function of Boolean(){ false };
	Function is canRedoHandler: local Function of Boolean(){ false };
	Function is canCopyHandler: local Function of Boolean(){ false };
	Function is canPasteHandler: local Function of Boolean(){ false };

	## Initializes ViewModel state, loads user settings defaults, and builds the menu toolbar.
	replace Function is init(){
		:icons: EditorIcons();
		:model: EditorModel(documentName: SpecEditStrings:UNTITLED);
		:documents: Array();
		:activeDocIdx: -1;
		:aboutVm: AboutViewModel();
		:conflictVm: ConflictViewModel();
		:settingsVm: SettingsViewModel();
		:settingsVm:bindUndoLimitHandler(onUndoLimitChange: local Function(Int is nextLimit){
			:applyUndoLimit(limit: nextLimit);
		});
		# Seed editor toggles from persisted interface defaults so new sessions match user preferences.
		wrapEnabled: BoolEmitter(initial: settingsVm:model:defaultWrap);
		monospaceEnabled: BoolEmitter(initial: settingsVm:model:defaultMonospace);
		fileTreeEnabled: BoolEmitter(initial: settingsVm:model:defaultShowFileTree);
		title: TextEmitter(initial: :computeTitle());
		:menuBarMenus: :buildMenuBarMenus();
		:refreshMenuStates();
	}

	## Returns `true` when at least one document tab is open and [activeDocIdx] is valid.
	##
	## @return: Whether an active document is currently open.
	Function of Boolean is hasOpenDocument(){
		return documents:length() > 0 && activeDocIdx >= 0 && activeDocIdx < documents:length();
	}

	local Function of String is computeTitle(){
		if({ !:hasOpenDocument() }, { return SpecEditStrings:APP_NAME; });
		local String is base: SpecEditStrings:baseTitle(documentName: model:documentName);
		return if({ model:dirty }, { SpecEditStrings:dirtyTitle(base: base) }, { base });
	}

	local Function of String is baseName(String is path){
		return SpecEditStrings:baseName(path: path, fallback: SpecEditStrings:UNTITLED);
	}

	## Binds workspace file-tree view callbacks for dirty-path sync and periodic refresh.
	Function is bindFileTreeHandlers(Function is onDirtyPathsChanged, Function is onRefresh){
		:onDirtyPathsChanged: onDirtyPathsChanged;
		:onFileTreeRefresh: onRefresh;
		:hasFileTreeHost: true;
		:syncFileTreeDirtyPaths();
	}

	local Function is syncFileTreeDirtyPaths(){
		if({ !:hasFileTreeHost }, { return; });
		local Array of String is dirtyList: Array();
		documents:each(action: local Function(EditorModel is d){
			if({ d:dirty && d:filePath != '' }, {
				dirtyList:add(item: d:filePath);
			});
		});
		local Function is cb: :onDirtyPathsChanged;
		cb(dirtyList);
	}

	local Function is syncTabs(){
		local Array of String is labels: Array();
		times(count: :documents:length(), worker: local Function(Int is i){
			local EditorModel is d: :documents:get(index: i);
			local String is lbl: if({ d:dirty }, { String:fromCodePoint(code: 8226) . ' ' . d:documentName }, { d:documentName });
			labels:add(item: lbl);
		});
		local Function is cb: :onTabsChanged;
		cb(labels, :activeDocIdx);
	}

	local Function is syncSyntaxState(){
		if({ !:hasOpenDocument() }, {
			activeLanguage:emit(value: '');
			syntaxStatus:emit(value: '');
			return;
		});
		activeLanguage:emit(value: model:languageOverride);
		local String is label: SpecEditStrings:SYNTAX_PLAIN_LABEL;
		if({ :hasEditorHost }, {
			local Function of String is nameFn: :syntaxNameProvider;
			label: nameFn(model:languageOverride, model:filePath);
		});
		syntaxStatus:emit(value: label);
	}

	## Binds editor-widget callbacks for undo history and syntax-highlighter queries.
	Function is bindCodeEditorHost(
		Function is onUndoHistoryChanged,
		Function is onUndoLimitChanged,
		Function is onRestoreHistoryIndex,
		Function of String is onSyntaxName,
		Function of Array of String is onSyntaxIds,
		Function of Array of String is onSyntaxNames
	){
		:onUndoHistoryChanged: onUndoHistoryChanged;
		:onUndoLimitChanged: onUndoLimitChanged;
		:onRestoreHistoryIndex: onRestoreHistoryIndex;
		:syntaxNameProvider: onSyntaxName;
		:syntaxIdsProvider: onSyntaxIds;
		:syntaxNamesProvider: onSyntaxNames;
		:hasEditorHost: true;
		local Function is hcb: :onUndoHistoryChanged;
		hcb(model:undoHistory);
		local Function is lcb: :onUndoLimitChanged;
		lcb(settingsVm:model:undoLimit);
		:syncSyntaxState();
	}

	Function is applyUndoLimit(Int is limit){
		model:undoHistory:setLimit(maxSteps: limit);
		documents:each(action: local Function(EditorModel is d){
			d:undoHistory:setLimit(maxSteps: limit);
		});
		if({ :hasEditorHost }, {
			local Function is lcb: :onUndoLimitChanged;
			lcb(limit);
		});
		:refreshMenuStates();
	}

	## Sets an explicit syntax language override for the active document.
	##
	## @param langId: Highlighter ID (e.g. `'spec'`, `'plain'`), or `''` for auto-detect.
	Function is setDocumentLanguage(String is langId){
		if({ !:hasOpenDocument() }, { return; });
		model:languageOverride: langId;
		:syncSyntaxState();
	}

	## Opens the syntax-language picker context menu at ([x], [y]) in window coordinates.
	##
	## @param x: Pointer X coordinate.
	## @param y: Pointer Y coordinate.
	Function is showSyntaxMenu(Int is x, Int is y){
		if({ !:hasOpenDocument() || !:hasEditorHost }, { return; });
		local Function of String is nameFn: :syntaxNameProvider;
		local String is detectedName: nameFn('', :model:filePath);
		local String is curOverride: :model:languageOverride;
		local Array of MenuEntry is items: Array();
		items:add(item: SpecEditMenus:radio(
			label: SpecEditStrings:SYNTAX_AUTO_PREFIX . detectedName . SpecEditStrings:SYNTAX_AUTO_SUFFIX,
			checked: (curOverride == ''),
			onSelect: local Function(){ :setDocumentLanguage(langId: ''); }
		));
		items:add(item: SpecEditMenus:radio(
			label: SpecEditStrings:SYNTAX_PLAIN_LABEL,
			checked: (curOverride == SpecEditStrings:SYNTAX_PLAIN_ID),
			onSelect: local Function(){ :setDocumentLanguage(langId: SpecEditStrings:SYNTAX_PLAIN_ID); }
		));
		local Function of Array of String is idsFn: :syntaxIdsProvider;
		local Function of Array of String is namesFn: :syntaxNamesProvider;
		local Array of String is regIds: idsFn();
		local Array of String is regNames: namesFn();
		times(count: regIds:length(), worker: local Function(Int is i){
			local String is lid: regIds:get(index: i);
			items:add(item: SpecEditMenus:radio(
				label: regNames:get(index: i),
				checked: (curOverride == lid),
				onSelect: local Function(){ :setDocumentLanguage(langId: lid); }
			));
		});
		local Function is cb: :onContextMenu;
		cb(x, y, items);
	}

	## Returns display labels for the syntax-language [SelectDropdown].
	Function of Array of String is syntaxOptionLabels(){
		local Array of String is out: Array();
		if({ !:hasOpenDocument() || !:hasEditorHost }, { return out; });
		local Function of String is nameFn: :syntaxNameProvider;
		out:add(item: SpecEditStrings:SYNTAX_AUTO_PREFIX . nameFn('', :model:filePath) . SpecEditStrings:SYNTAX_AUTO_SUFFIX);
		out:add(item: SpecEditStrings:SYNTAX_PLAIN_LABEL);
		local Function of Array of String is namesFn: :syntaxNamesProvider;
		namesFn():each(action: local Function(String is nm){
			out:add(item: nm);
		});
		return out;
	}

	## Returns language IDs corresponding to [syntaxOptionLabels].
	Function of Array of String is syntaxOptionIds(){
		local Array of String is out: Array();
		if({ !:hasOpenDocument() || !:hasEditorHost }, { return out; });
		out:add(item: '');
		out:add(item: SpecEditStrings:SYNTAX_PLAIN_ID);
		local Function of Array of String is idsFn: :syntaxIdsProvider;
		idsFn():each(action: local Function(String is lid){
			out:add(item: lid);
		});
		return out;
	}

	## Returns the selected option index in [syntaxOptionLabels] for the active document.
	Function of Int is syntaxSelectedIndex(){
		if({ !:hasOpenDocument() }, { return 0; });
		local Array of String is ids: :syntaxOptionIds();
		local String is cur: :model:languageOverride;
		while([Int is i: 0], { i < ids:length() }, {
			if({ ids:get(index: i) == cur }, { return i; });
			i++;
		});
		return 0;
	}

	## Selects a syntax-language override by [SelectDropdown] index.
	Function is selectSyntaxByIndex(Int is idx){
		local Array of String is ids: :syntaxOptionIds();
		if({ idx >= 0 && idx < ids:length() }, {
			:setDocumentLanguage(langId: ids:get(index: idx));
		});
	}

	local Function is activateDocument(Int is idx){
		if({ idx < 0 || idx >= documents:length() }, { return; });
		activeDocIdx: idx;
		model: documents:get(index: idx);
		model:undoHistory:setLimit(maxSteps: settingsVm:model:undoLimit);
		if({ :hasEditorHost }, {
			local Function is hcb: :onUndoHistoryChanged;
			hcb(model:undoHistory);
		});
		if({ undoHistoryOpen }, {
			local Function is rfn: undoHistoryRefreshHandler;
			rfn();
		});
		activeRoute:emit(value: SpecEditStrings:ROUTE_FILES);
		documentText:emit(value: model:text);
		activeFilePath:emit(value: model:filePath);
		cursorStatus:emit(value: SpecEditStrings:DEFAULT_CURSOR_STATUS);
		conflictVm:syncForDocument(doc: model);
		title:emit(value: :computeTitle());
		:syncSyntaxState();
		:syncTabs();
		:syncFileTreeDirtyPaths();
		:refreshMenuStates();
		# Check for external disk edits immediately when a tab gains focus, and sync FileWatcher.
		:syncFileWatcher();
		:checkActiveFileChanges();
	}

	## Updates toolbar/menu item visibility and enabled flags to match the active document and selection.
	Function is refreshMenuStates(){
		local Boolean is hasDoc: :hasOpenDocument();
		local Boolean is writable: hasDoc && !model:readOnly;
		local Function is undoQ: canUndoHandler;
		local Function is redoQ: canRedoHandler;
		local Function is copyQ: canCopyHandler;
		local Function is pasteQ: canPasteHandler;
		local Boolean is hasUndo: if({ writable }, { undoQ() }, { false });
		local Boolean is hasRedo: if({ writable }, { redoQ() }, { false });
		local Boolean is hasSel: if({ hasDoc }, { copyQ() }, { false });
		local Boolean is hasClip: if({ writable }, { pasteQ() }, { false });
		:editMenu:enabled: hasDoc;
		:editMenu:visible: hasDoc;
		:viewMenu:enabled: hasDoc;
		:viewMenu:visible: hasDoc;
		saveItem:enabled: hasDoc && model:dirty;
		saveAsItem:enabled: hasDoc;
		undoItem:enabled: hasUndo;
		redoItem:enabled: hasRedo;
		undoHistoryItem:enabled: hasDoc;
		undoHistoryItem:checked: undoHistoryOpen;
		cutItem:enabled: hasSel && writable;
		copyItem:enabled: hasSel;
		pasteItem:enabled: hasClip;
		selectAllItem:enabled: hasDoc && (model:text:length() > 0);
	}

	## Binds the tab-bar synchronization callback and pushes the current open-documents list.
	Function is bindTabsHandler(Function is onTabsChanged){
		:onTabsChanged: onTabsChanged;
		:syncTabs();
	}

	local Function of Array of MenuEntry is buildMenuBarMenus(){
		:saveItem: SpecEditMenus:save(
			onSelect: local Function(){ :requestSave(); }
		);
		:saveAsItem: SpecEditMenus:saveAs(
			onSelect: local Function(){ :requestSaveAs(); }
		);
		:undoItem: SpecEditMenus:undo(
			onSelect: local Function(){ :requestUndo(); }
		);
		:redoItem: SpecEditMenus:redo(
			onSelect: local Function(){ :requestRedo(); }
		);
		:undoHistoryItem: SpecEditMenus:undoHistory(
			checked: :undoHistoryOpen,
			onSelect: local Function(){ :requestUndoHistory(); }
		);
		:copyItem: SpecEditMenus:copy(
			onSelect: local Function(){ :requestCopy(); }
		);
		:cutItem: SpecEditMenus:cut(
			onSelect: local Function(){ :requestCut(); }
		);
		:pasteItem: SpecEditMenus:paste(
			onSelect: local Function(){ :requestPaste(); }
		);
		:selectAllItem: SpecEditMenus:selectAll(
			onSelect: local Function(){ :requestSelectAll(); }
		);
		:wrapItem: SpecEditMenus:wrap(
			checked: :wrapEnabled:current(),
			onSelect: local Function(){ :toggleWrap(); }
		);
		:lineNumsItem: SpecEditMenus:lineNums(
			checked: :lineNumbersEnabled:current(),
			onSelect: local Function(){ :toggleLineNumbers(); }
		);
		:monospaceItem: SpecEditMenus:monospace(
			checked: :monospaceEnabled:current(),
			onSelect: local Function(){ :toggleMonospace(); }
		);
		:fileTreeItem: SpecEditMenus:fileTree(
			checked: :fileTreeEnabled:current(),
			onSelect: local Function(){ :toggleFileTree(); }
		);

		:editMenu: SpecEditMenus:editMenu(
			undoItem: :undoItem,
			redoItem: :redoItem,
			undoHistoryItem: :undoHistoryItem,
			copyItem: :copyItem,
			cutItem: :cutItem,
			pasteItem: :pasteItem,
			selectAllItem: :selectAllItem
		);
		:viewMenu: SpecEditMenus:viewMenu(
			wrapItem: :wrapItem,
			lineNumsItem: :lineNumsItem,
			monospaceItem: :monospaceItem,
			fileTreeItem: :fileTreeItem
		);

		return Array([
			SpecEditMenus:fileMenu(
				saveItem: :saveItem,
				saveAsItem: :saveAsItem,
				onNew: local Function(){ :newDocument(); },
				onOpen: local Function(){ :requestOpen(); },
				onSettings: local Function(){ :settingsVm:openSettings(); },
				onQuit: local Function(){ :requestQuit(); }
			),
			:editMenu,
			:viewMenu,
			SpecEditMenus:helpMenu(
				onAbout: local Function(){ :requestAbout(); }
			)
		]);
	}

	## Opens a fresh untitled document tab and switches to the Files workspace route.
	Function is newDocument(){
		local EditorModel is doc: EditorModel(documentName: SpecEditStrings:UNTITLED, undoLimit: settingsVm:model:undoLimit);
		documents:add(item: doc);
		:activateDocument(idx: documents:length() - 1);
	}

	## Opens the file-chooser dialog in Open File mode.
	Function is requestOpen(){
		fileDialogPinMode: false;
		fileDialogDirMode:emit(value: false);
		fileDialogSaveMode:emit(value: false);
		fileDialogTitle:emit(value: SpecEditStrings:FILE_DIALOG_TITLE);
		fileDialogSuggestedName:emit(value: '');
		fileDialogOpen:emit(value: true);
	}

	## Opens the file-chooser dialog in folder-selection mode to pin a location in Settings.
	Function is requestPinLocation(){
		fileDialogPinMode: true;
		fileDialogSaveMode:emit(value: false);
		fileDialogDirMode:emit(value: true);
		fileDialogTitle:emit(value: SpecEditStrings:PIN_LOCATION_DIALOG_TITLE);
		fileDialogSuggestedName:emit(value: '');
		fileDialogOpen:emit(value: true);
	}

	## Saves the active document to its existing path, or falls back to Save As when untitled.
	Function is requestSave(){
		if({ !:hasOpenDocument() }, { return; });
		if({ model:filePath != '' }, {
			:saveDocumentToPath(path: model:filePath);
			return;
		});
		:requestSaveAs();
	}

	## Opens the file-chooser dialog in Save As mode with a suggested filename.
	Function is requestSaveAs(){
		if({ !:hasOpenDocument() }, { return; });
		local String is suggested: if({ model:filePath != '' }, { :baseName(path: model:filePath) }, { '' });
		fileDialogSaveMode:emit(value: true);
		fileDialogTitle:emit(value: SpecEditStrings:SAVE_DIALOG_TITLE);
		fileDialogSuggestedName:emit(value: suggested);
		fileDialogOpen:emit(value: true);
	}

	Function is cancelOpen(){
		fileDialogOpen:emit(value: false);
	}

	Function is onFileDialogSelected(Array of String is paths){
		fileDialogOpen:emit(value: false);
		if({ paths:length() == 0 }, {
			fileDialogPinMode: false;
			fileDialogDirMode:emit(value: false);
			return;
		});
		if({ fileDialogPinMode }, {
			fileDialogPinMode: false;
			fileDialogDirMode:emit(value: false);
			settingsVm:pinPath(path: paths:get(index: 0));
			return;
		});
		if({ fileDialogSaveMode:current() }, {
			:saveDocumentToPath(path: paths:get(index: 0));
			return;
		});
		:openFiles(paths: paths);
	}

	local Function is saveDocumentToPath(String is path){
		if({ !:hasOpenDocument() || path == '' }, { return; });
		local Boolean is ok: fileWrite(
			path: path,
			content: model:text,
			onSuccess: local Function(Int is _written){},
			onError: local Function(Any is _err){}
		);
		if({ ok }, {
			model:filePath: path;
			model:documentName: :baseName(path: path);
			model:diskText: model:text;
			model:diskSize: Dir():fileSize(path: path);
			model:dirty: false;
			model:savedCursor: model:undoHistory:cursor;
			model:conflictPending: false;
			model:readOnly: false;
			conflictVm:clear();
			activeFilePath:emit(value: path);
			title:emit(value: :computeTitle());
			:syncSyntaxState();
			:syncTabs();
			:syncFileTreeDirtyPaths();
			:refreshMenuStates();
		});
	}

	## Opens selected files into tabs (reusing already-open tabs or replacing an empty initial Untitled tab).
	Function is openFiles(Array of String is paths){
		fileDialogOpen:emit(value: false);
		if({ paths:length() == 0 }, { return; });
		paths:each(action: local Function(String is path){
			local Int is existingIdx: -1;
			while([Int is k: 0], { k < documents:length() && existingIdx < 0 }, {
				if({ documents:get(index: k):filePath == path }, {
					existingIdx: k;
				});
				k++;
			});

			if({ existingIdx >= 0 }, {
				:activateDocument(idx: existingIdx);
			}, {
				local String is content: fileRead(
					path: path,
					onSuccess: local Function(String is _s){},
					onError: local Function(Any is _err){},
					default: ''
				);
				local Boolean is reuseEmpty: (documents:length() == 1) && (model:filePath == '') && (model:text == '') && (!model:dirty);
				if({ reuseEmpty }, {
					model:filePath: path;
					model:documentName: :baseName(path: path);
					model:text: content;
					model:diskText: content;
					model:diskSize: Dir():fileSize(path: path);
					model:dirty: false;
					model:conflictPending: false;
					model:readOnly: false;
					:activateDocument(idx: 0);
				}, {
					local EditorModel is doc: EditorModel(documentName: :baseName(path: path), undoLimit: settingsVm:model:undoLimit);
					doc:filePath: path;
					doc:text: content;
					doc:diskText: content;
					doc:diskSize: Dir():fileSize(path: path);
					doc:dirty: false;
					doc:conflictPending: false;
					doc:readOnly: false;
					documents:add(item: doc);
					:activateDocument(idx: documents:length() - 1);
				});
			});
		});
	}

	## Switches the active editor tab to [index].
	##
	## @param index: Zero-based tab index.
	Function is selectTab(Int is index){
		:activateDocument(idx: index);
	}

	## Reorders an open tab from [fromIdx] to [toIdx] while preserving active-tab selection.
	##
	## @param fromIdx: Original tab index.
	## @param toIdx: Target tab index.
	Function is reorderTab(Int is fromIdx, Int is toIdx){
		local Int is n: documents:length();
		if({ fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx }, { return; });
		local EditorModel is moved: documents:get(index: fromIdx);
		local Array of EditorModel is nextDocs: Array();
		times(count: n, worker: local Function(Int is i){
			if({ i == toIdx && toIdx < fromIdx }, { nextDocs:add(item: moved); });
			if({ i != fromIdx }, { nextDocs:add(item: documents:get(index: i)); });
			if({ i == toIdx && toIdx > fromIdx }, { nextDocs:add(item: moved); });
		});
		documents: nextDocs;
		activeDocIdx: match(when: [
			{ activeDocIdx == fromIdx }: { toIdx },
			{ fromIdx < activeDocIdx && activeDocIdx <= toIdx }: { activeDocIdx - 1 },
			{ toIdx <= activeDocIdx && activeDocIdx < fromIdx }: { activeDocIdx + 1 },
			else: { activeDocIdx }
		]);
		:syncTabs();
	}

	local Function is performCloseTab(Int is index){
		if({ index < 0 || index >= documents:length() }, { return; });
		if({ documents:length() == 1 }, {
			:performCloseAllTabs();
			return;
		});
		documents:removeAt(index: index);
		local Int is nextActive: activeDocIdx;
		if({ index < activeDocIdx }, {
			nextActive: activeDocIdx - 1;
		});
		if({ nextActive >= documents:length() }, {
			nextActive: documents:length() - 1;
		});
		:activateDocument(idx: nextActive);
	}

	local Function is performCloseOtherTabs(Int is keepIndex){
		if({ keepIndex < 0 || keepIndex >= documents:length() }, { return; });
		local EditorModel is kept: documents:get(index: keepIndex);
		documents: Array([kept]);
		:activateDocument(idx: 0);
	}

	local Function is performCloseAllTabs(){
		documents: Array();
		activeDocIdx: -1;
		model: EditorModel(documentName: SpecEditStrings:UNTITLED);
		activeRoute:emit(value: SpecEditStrings:ROUTE_WELCOME);
		documentText:emit(value: '');
		activeFilePath:emit(value: '');
		cursorStatus:emit(value: '');
		conflictVm:clear();
		:syncFileWatcher();
		title:emit(value: :computeTitle());
		:syncSyntaxState();
		:syncTabs();
		:syncFileTreeDirtyPaths();
		:refreshMenuStates();
	}

	## Closes the tab at [index], prompting first if it has unsaved changes.
	##
	## @param index: Zero-based tab index to close.
	Function is closeTab(Int is index){
		if({ index < 0 || index >= documents:length() }, { return; });
		local EditorModel is doc: documents:get(index: index);
		if({ doc:dirty }, {
			conflictVm:requestUnsavedCloseConfirm(
				message: SpecEditStrings:UNSAVED_CLOSE_MSG_PREFIX . doc:documentName . SpecEditStrings:UNSAVED_CLOSE_MSG_SUFFIX,
				onConfirm: local Function(){ :performCloseTab(index: index); }
			);
			return;
		});
		:performCloseTab(index: index);
	}

	## Closes every open tab except [keepIndex], prompting first if any targeted tab is unsaved.
	##
	## @param keepIndex: Index of the tab to keep open.
	Function is closeOtherTabs(Int is keepIndex){
		if({ keepIndex < 0 || keepIndex >= documents:length() }, { return; });
		local Boolean is anyDirty: false;
		times(count: documents:length(), worker: local Function(Int is i){
			if({ i != keepIndex && documents:get(index: i):dirty }, { anyDirty: true; });
		});
		if({ anyDirty }, {
			conflictVm:requestUnsavedCloseConfirm(
				message: SpecEditStrings:UNSAVED_CLOSE_MULTI_MSG,
				onConfirm: local Function(){ :performCloseOtherTabs(keepIndex: keepIndex); }
			);
			return;
		});
		:performCloseOtherTabs(keepIndex: keepIndex);
	}

	## Closes all open tabs and returns to Welcome, prompting first if any tab has unsaved changes.
	Function is closeAllTabs(){
		local Boolean is anyDirty: false;
		documents:each(action: local Function(EditorModel is d){
			if({ d:dirty }, { anyDirty: true; });
		});
		if({ anyDirty }, {
			conflictVm:requestUnsavedCloseConfirm(
				message: SpecEditStrings:UNSAVED_CLOSE_MULTI_MSG,
				onConfirm: local Function(){ :performCloseAllTabs(); }
			);
			return;
		});
		:performCloseAllTabs();
	}

	## Opens the right-click context menu for the tab at [index] at ([x], [y]).
	##
	## @param index: Zero-based tab index.
	## @param x: Pointer X coordinate.
	## @param y: Pointer Y coordinate.
	Function is showTabContextMenu(Int is index, Int is x, Int is y){
		local Array of MenuEntry is items: Array([
			SpecEditMenus:closeOthers(enabled: :documents:length() > 1, onSelect: local Function(){ :closeOtherTabs(keepIndex: index); }),
			SpecEditMenus:closeAll(enabled: :documents:length() > 0, onSelect: local Function(){ :closeAllTabs(); })
		]);
		local Function is cb: :onContextMenu;
		cb(x, y, items);
	}

	## Opens the editor body right-click context menu (Cut/Copy/Paste) at ([x], [y]).
	Function is showEditorContextMenu(Int is x, Int is y){
		local Boolean is hasDoc: :hasOpenDocument();
		local Boolean is writable: hasDoc && !:model:readOnly;
		local Function is copyQ: :canCopyHandler;
		local Function is pasteQ: :canPasteHandler;
		local Boolean is hasSel: if({ hasDoc }, { copyQ() }, { false });
		local Boolean is hasClip: if({ writable }, { pasteQ() }, { false });
		local Array of MenuEntry is items: Array([
			SpecEditMenus:cut(enabled: hasSel && writable, onSelect: local Function(){ :requestCut(); }),
			SpecEditMenus:copy(enabled: hasSel, onSelect: local Function(){ :requestCopy(); }),
			SpecEditMenus:paste(enabled: hasClip, onSelect: local Function(){ :requestPaste(); })
		]);
		local Function is cb: :onContextMenu;
		cb(x, y, items);
	}

	## Syncs edited buffer text from the editor view into the active [EditorModel] and marks it dirty.
	##
	## @param text: Updated full document text.
	Function is onDocumentEdited(String is text){
		if({ !:hasOpenDocument() || model:readOnly }, { return; });
		model:text: text;
		local String is normText: text:replaceAll(search: "\r\n", replacement: "\n");
		local String is normDisk: model:diskText:replaceAll(search: "\r\n", replacement: "\n");
		local Boolean is atSavedCursor: (model:savedCursor >= 0 && model:undoHistory:cursor == model:savedCursor);
		local Boolean is nextDirty: (!atSavedCursor) && (normText != normDisk);
		if({ nextDirty != model:dirty }, {
			model:dirty: nextDirty;
			title:emit(value: :computeTitle());
			:syncTabs();
			:syncFileTreeDirtyPaths();
		});
		:refreshMenuStates();
	}

	## Checks whether the active file has changed on disk; locks it read-only and shows the conflict banner if so.
	Function is checkActiveFileChanges(){
		if({ !:hasOpenDocument() || model:filePath == '' || model:conflictPending }, { return; });
		if({ !fileExists(path: model:filePath) }, { return; });
		local String is diskNow: fileRead(
			path: model:filePath,
			onSuccess: local Function(String is _s){},
			onError: local Function(Any is _err){},
			default: model:diskText
		);
		if({ diskNow != model:diskText }, {
			conflictVm:triggerConflict(doc: model);
			:refreshMenuStates();
		});
	}

	## Starts or updates [fileWatcher] to watch the active document's path for external changes.
	Function is syncFileWatcher(){
		if({ !:hasOpenDocument() || model:filePath == '' }, {
			if({ :fileWatcher:isRunning() }, { :fileWatcher:stop(); });
			:watchedFilePath: '';
			return;
		});
		if({ model:filePath != :watchedFilePath || !:fileWatcher:isRunning() }, {
			:fileWatcher:stop();
			:watchedFilePath: model:filePath;
			:fileWatcher: FileWatcher(rootPath: model:filePath, debounceMs: 80);
			:fileWatcher:subscribe(handler: local Function(FileWatchEvent is _ev){
				:checkActiveFileChanges();
			});
			:fileWatcher:start();
		});
	}

	## Polls [fileWatcher] for native disk-change events, plus fallback/tree monitoring.
	##
	## @param nowMs: Current monotonic clock in milliseconds.
	Function is stepFileMonitor(Int is nowMs){
		if({ :fileWatcher:isRunning() }, {
			:fileWatcher:pollOnce(timeoutMs: 0);
		});
		if({ conflictVm:shouldPollMonitor(nowMs: nowMs) }, {
			:checkActiveFileChanges();
		});
		if({ :hasFileTreeHost && fileTreeEnabled:current() && (nowMs - lastTreeMonitorMs >= SpecEditNumerics:TREE_MONITOR_INTERVAL_MS) }, {
			lastTreeMonitorMs: nowMs;
			local Function is rcb: :onFileTreeRefresh;
			rcb();
		});
	}

	## Opens a confirmation alert dialog before reloading from disk over unsaved changes.
	Function is requestReloadConfirm(){
		if({ !:hasOpenDocument() }, { return; });
		conflictVm:requestReloadConfirm(docName: model:documentName, onConfirm: local Function(){ :reloadActiveFromDisk(); });
	}

	## Opens a confirmation alert dialog before overwriting external disk changes.
	Function is requestOverwriteConfirm(){
		if({ !:hasOpenDocument() }, { return; });
		conflictVm:requestOverwriteConfirm(docName: model:documentName, onConfirm: local Function(){ :overwriteDiskFromActive(); });
	}

	local Function is reloadActiveFromDisk(){
		if({ !:hasOpenDocument() || model:filePath == '' }, { return; });
		local String is diskNow: fileRead(
			path: model:filePath,
			onSuccess: local Function(String is _s){},
			onError: local Function(Any is _err){},
			default: model:diskText
		);
		model:text: diskNow;
		model:diskText: diskNow;
		model:diskSize: Dir():fileSize(path: model:filePath);
		model:dirty: false;
		model:savedCursor: 0;
		model:conflictPending: false;
		model:readOnly: false;
		documentText:emit(value: diskNow);
		conflictVm:clear();
		:syncFileWatcher();
		title:emit(value: :computeTitle());
		:syncTabs();
		:syncFileTreeDirtyPaths();
		:refreshMenuStates();
	}

	local Function is overwriteDiskFromActive(){
		if({ !:hasOpenDocument() || model:filePath == '' }, { return; });
		:saveDocumentToPath(path: model:filePath);
	}

	## Copies the active document into a new background tab, reloads the existing tab from disk, and notifies the user.
	Function is openConflictAsNewTab(){
		if({ !:hasOpenDocument() }, { return; });
		local String is origName: model:documentName;
		local EditorModel is copyDoc: EditorModel(documentName: origName . SpecEditStrings:COPY_SUFFIX, undoLimit: settingsVm:model:undoLimit);
		copyDoc:text: model:text;
		copyDoc:dirty: true;
		copyDoc:languageOverride: model:languageOverride;
		documents:add(item: copyDoc);
		:reloadActiveFromDisk();
		conflictVm:showBackgroundCopyNotice(docName: origName);
	}

	## Binds View-owned editor text actions (copy/cut/paste/selectAll) without coupling VM to `TextView`.
	## Binds clipboard/selection action callbacks from [CodeEditorView] to the ViewModel.
	##
	## @param onCopy: Copies current selection to clipboard.
	## @param onCut: Cuts current selection to clipboard.
	## @param onPaste: Pastes clipboard text at caret.
	## @param onSelectAll: Selects all text in the active document.
	## @param canCopy: Query returning `true` when text is selected.
	## @param canPaste: Query returning `true` when clipboard has pasteable text.
	Function is bindEditorActions(
		Function is onUndo,
		Function is onRedo,
		Function is onOpenUndoHistory,
		Function is onCopy,
		Function is onCut,
		Function is onPaste,
		Function is onSelectAll,
		Function is canUndo,
		Function is canRedo,
		Function is canCopy,
		Function is canPaste
	){
		undoHandler: onUndo;
		redoHandler: onRedo;
		undoHistoryOpenHandler: onOpenUndoHistory;
		copyHandler: onCopy;
		cutHandler: onCut;
		pasteHandler: onPaste;
		selectAllHandler: onSelectAll;
		canUndoHandler: canUndo;
		canRedoHandler: canRedo;
		canCopyHandler: canCopy;
		canPasteHandler: canPaste;
		:refreshMenuStates();
	}

	Function is requestUndo(){
		local Function is fn: undoHandler;
		fn();
		:refreshMenuStates();
	}

	Function is requestRedo(){
		local Function is fn: redoHandler;
		fn();
		:refreshMenuStates();
	}

	Function is setUndoHistoryOpen(Boolean is open){
		:undoHistoryOpen: open;
		:refreshMenuStates();
	}

	Function is bindUndoHistoryRefresh(Function is onRefresh){
		:undoHistoryRefreshHandler: onRefresh;
	}

	Function is requestUndoHistory(){
		local Function is fn: undoHistoryOpenHandler;
		fn();
	}

	Function is restoreUndoHistory(Int is index){
		if({ !:hasOpenDocument() || !:hasEditorHost || model:readOnly }, { return; });
		local Function is rcb: :onRestoreHistoryIndex;
		rcb(index);
		:refreshMenuStates();
	}

	## Invokes the bound editor copy action.
	Function is requestCopy(){
		local Function is fn: copyHandler;
		fn();
	}

	## Invokes the bound editor cut action.
	Function is requestCut(){
		local Function is fn: cutHandler;
		fn();
	}

	## Invokes the bound editor paste action.
	Function is requestPaste(){
		local Function is fn: pasteHandler;
		fn();
	}

	## Invokes the bound editor select-all action.
	Function is requestSelectAll(){
		local Function is fn: selectAllHandler;
		fn();
	}

	## Toggles word wrapping in the editor and updates the View menu checkmark.
	Function is toggleWrap(){
		local Boolean is next: !wrapEnabled:current();
		wrapEnabled:emit(value: next);
		wrapItem:checked: next;
	}

	## Toggles gutter line numbers and updates the View menu checkmark.
	Function is toggleLineNumbers(){
		local Boolean is next: !lineNumbersEnabled:current();
		lineNumbersEnabled:emit(value: next);
		lineNumsItem:checked: next;
	}

	## Toggles monospace font mode and updates the View menu checkmark.
	Function is toggleMonospace(){
		local Boolean is next: !monospaceEnabled:current();
		monospaceEnabled:emit(value: next);
		monospaceItem:checked: next;
	}

	## Applies persisted Interface defaults to the active editor toggles and menu checkmarks.
	##
	## @param mono: Default monospace font flag.
	## @param wrap: Default word-wrap flag.
	## @param showTree: Default file-tree sidebar visibility flag.
	Function is applyInterfaceDefaults(Boolean is mono, Boolean is wrap, Boolean is showTree){
		monospaceEnabled:emit(value: mono);
		monospaceItem:checked: mono;
		wrapEnabled:emit(value: wrap);
		wrapItem:checked: wrap;
		fileTreeEnabled:emit(value: showTree);
		fileTreeItem:checked: showTree;
	}

	## Toggles the workspace file-tree sidebar visibility and updates the View menu checkmark.
	Function is toggleFileTree(){
		local Boolean is next: !fileTreeEnabled:current();
		fileTreeEnabled:emit(value: next);
		fileTreeItem:checked: next;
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
			if({ d:dirty }, {
				dirtyCount++;
				if({ firstDirtyName == '' }, { firstDirtyName: d:documentName; });
			});
		});
		if({ dirtyCount == 0 }, { return true; });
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
		if({ :requestWindowClose() }, {
			running:emit(value: false);
		});
	}

	## Handles system-wide keyboard shortcuts across Welcome and Files containers.
	Function of Boolean is handleShortcut(Int is key, Boolean is ctrl, Boolean is shift){
		if({ !ctrl }, { return false; });
		if({ key == 110 || key == 78 }, { :newDocument(); return true; });
		if({ key == 111 || key == 79 }, { :requestOpen(); return true; });
		if({ key == 115 || key == 83 }, {
			if({ shift }, { :requestSaveAs(); }, { :requestSave(); });
			return true;
		});
		if({ key == 119 || key == 87 }, {
			if({ :hasOpenDocument() }, { :closeTab(index: activeDocIdx); });
			return true;
		});
		if({ key == 113 || key == 81 }, { :requestQuit(); return true; });
		if({ key == 99 || key == 67 }, {
			if({ :hasOpenDocument() }, { :requestCopy(); });
			return true;
		});
		if({ key == 120 || key == 88 }, {
			if({ :hasOpenDocument() }, { :requestCut(); });
			return true;
		});
		if({ key == 118 || key == 86 }, {
			if({ :hasOpenDocument() }, { :requestPaste(); });
			return true;
		});
		if({ key == 97 || key == 65 }, {
			if({ :hasOpenDocument() }, { :requestSelectAll(); });
			return true;
		});
		return false;
	}
}
