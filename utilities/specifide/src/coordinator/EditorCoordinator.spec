#! Package specifide:coordinator
#! Feature coordinator owning open editor tabs, dirty tracking, save/save-as, and unsaved-changes prompts.

## Implements [IEditorCoordinator] over [IFileStore] and [IEditorHost].
Class of IEditorCoordinator is EditorCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', [FindReplaceCoordinator, SyntaxCoordinator, UndoHistoryCoordinator]],
		['specifide', 'coordinator', 'interfaces', [
			IEditorCoordinator, IEditorHost, IFileStore, IFindReplaceCoordinator,
			ISyntaxCoordinator, IUndoHistoryCoordinator, InMemoryFileStore, NoOpEditorHost
		]],
		['specifide', 'model', [EditorDocument, EditorPageKind, MenuActionDescriptor, RunCommandKind, UnsavedActionKind]],
		['specifide', 'util', IdePaths]
	];

	held Int is DEFAULT_UNDO_LIMIT: 100;

	local IFileStore is fileStore: InMemoryFileStore();
	local IEditorHost is editorHost: NoOpEditorHost();
	local SyntaxCoordinator is syntaxCoord;
	local UndoHistoryCoordinator is undoCoord;
	local FindReplaceCoordinator is findCoord;

	local Array of EditorDocument is docs: Array();
	local Int is activeIdx: -1;
	local Boolean is syncingDoc: false;

	local UnsavedActionKind is pendingAction: UnsavedActionKind:NONE;
	local Int is pendingTabIdx: -1;
	local RunCommandKind is pendingRunKind: RunCommandKind:RUN;
	local Boolean is pendingRunUseOverride: false;
	local Function() is onRequestSaveAsPickerCb: local Function(){};
	local Function() is onAfterCloseProjectCb: local Function(){};
	local Function() is onAfterQuitCb: local Function(){};
	local Function() is onNotifyRedrawCb: local Function(){};
	local Function(RunCommandKind, Boolean) is onRunConfirmedCb: local Function(RunCommandKind is _k, Boolean is _ov){};
	local Function(String) is onFileSavedCb: local Function(String is _path){};

	local StringListEmitter is tabTitlesEm: ();
	local IntEmitter is selectedTabEm: (initial: 0);
	local BoolEmitter is hasOpenDocEm: (initial: false);
	local BoolEmitter is pageIsEditorEm: (initial: true);
	local BoolEmitter is pageIsLintEm: (initial: false);
	local BoolEmitter is pageIsTestsEm: (initial: false);
	local BoolEmitter is pageIsSettingsEm: (initial: false);
	local BoolEmitter is pageIsDocsEm: (initial: false);
	local Int is undoLimit: EditorCoordinator:DEFAULT_UNDO_LIMIT;
	local TextEmitter is docTextEm: (initial: '');
	local TextEmitter is activePathEm: (initial: '');
	local TextEmitter is activeLangEm: (initial: '');
	local TextEmitter is cursorStatusEm: (initial: 'Ln 1, Col 1');
	local BoolEmitter is editorFocusedEm: (initial: false);
	local BoolEmitter is wrapEm: (initial: false);
	local BoolEmitter is lineNumsEm: (initial: true);
	local BoolEmitter is monoEm: (initial: true);
	local BoolEmitter is horizScrollEm: (initial: true);
	local BoolEmitter is unsavedOpenEm: (initial: false);
	local TextEmitter is unsavedMsgEm: (initial: '');

	## Initializes [EditorCoordinator] with injected [fileStore] and shell callbacks.
	replace Function is init(
		IFileStore is fileStore: InMemoryFileStore(),
		Function() is onRequestSaveAsPicker: local Function(){},
		Function() is onAfterCloseProject: local Function(){},
		Function() is onAfterQuit: local Function(){},
		Function() is onNotifyRedraw: local Function(){},
		Function(RunCommandKind, Boolean) is onRunConfirmed: local Function(RunCommandKind is _k, Boolean is _ov){},
		Function(String) is onFileSaved: local Function(String is _path){}
	){
		:fileStore: fileStore;
		onRequestSaveAsPickerCb: onRequestSaveAsPicker;
		onAfterCloseProjectCb: onAfterCloseProject;
		onAfterQuitCb: onAfterQuit;
		onNotifyRedrawCb: onNotifyRedraw;
		onRunConfirmedCb: onRunConfirmed;
		onFileSavedCb: onFileSaved;
		syntaxCoord: SyntaxCoordinator(onLanguageSelected: local Function(String is langId){
			setActiveLanguage(langId: langId);
		});
		undoCoord: UndoHistoryCoordinator(onRestore: local Function(Int is stepIdx){
			editorHost:restoreUndoStep(stepIdx: stepIdx);
			editorHost:onMenuStateChanged();
		});
		findCoord: FindReplaceCoordinator();
	}

	## Attaches run-confirmation and file-saved callbacks after sibling coordinators are constructed.
	Function is setRunCallbacks(
		Function(RunCommandKind, Boolean) is onRunConfirmed,
		Function(String) is onFileSaved
	){
		onRunConfirmedCb: onRunConfirmed;
		onFileSavedCb: onFileSaved;
	}

	## Attaches the concrete [IEditorHost] adapter once [EditorAreaView] creates widgets.
	Function is bindHost(IEditorHost is host){
		editorHost: host;
		syntaxCoord:bindHost(host: host);
		undoCoord:bindHost(host: host);
		findCoord:bindHost(host: host);
		times docs:length() { (Int is _i)
			editorHost:onDocHistoryAdded(limit: EditorCoordinator:DEFAULT_UNDO_LIMIT);
		}
		if { activeIdx >= 0 && activeIdx < docs:length() } then {
			editorHost:onDocHistoryActivated(index: activeIdx, limit: EditorCoordinator:DEFAULT_UNDO_LIMIT);
		}
		syncAll();
	}

	## Clears host and callback references during teardown.
	Function is destroy(){
		editorHost: NoOpEditorHost();
		syntaxCoord:destroy();
		undoCoord:destroy();
		findCoord:unbindHost();
		onRequestSaveAsPickerCb: local Function(){};
		onAfterCloseProjectCb: local Function(){};
		onAfterQuitCb: local Function(){};
		onNotifyRedrawCb: local Function(){};
		onRunConfirmedCb: local Function(RunCommandKind is _k, Boolean is _ov){};
		onFileSavedCb: local Function(String is _path){};
	}

	replace Function of ISyntaxCoordinator is syntax(){ return syntaxCoord; }
	replace Function of IUndoHistoryCoordinator is undoHistory(){ return undoCoord; }
	replace Function of IFindReplaceCoordinator is findReplace(){ return findCoord; }

	replace Function of StringListEmitter is tabTitles(){ return tabTitlesEm; }
	replace Function of IntEmitter is selectedTabIndex(){ return selectedTabEm; }
	replace Function of BoolEmitter is hasOpenDoc(){ return hasOpenDocEm; }
	replace Function of BoolEmitter is activePageIsEditor(){ return pageIsEditorEm; }
	replace Function of BoolEmitter is activePageIsLint(){ return pageIsLintEm; }
	replace Function of BoolEmitter is activePageIsTests(){ return pageIsTestsEm; }
	replace Function of BoolEmitter is activePageIsSettings(){ return pageIsSettingsEm; }
	replace Function of BoolEmitter is activePageIsDocs(){ return pageIsDocsEm; }

	## Applies editor display defaults and undo limit from user settings.
	Function is applyEditorDefaults(Boolean is mono, Boolean is wrap, Boolean is lineNums, Int is limit){
		monoEm:emit(value: mono);
		wrapEm:emit(value: wrap);
		horizScrollEm:emit(value: !wrap);
		lineNumsEm:emit(value: lineNums);
		undoLimit: limit;
		editorHost:onMenuStateChanged();
	}

	local Function of String is toolSentinel(EditorPageKind is kind){
		match kind when [
			EditorPageKind:LINT: { return "__specifide_tool__:lint"; },
			EditorPageKind:TESTS: { return "__specifide_tool__:tests"; },
			EditorPageKind:SETTINGS: { return "__specifide_tool__:settings"; },
			EditorPageKind:DOCS: { return "__specifide_tool__:docs"; },
			EditorPageKind:DOC_SEARCH: { return "__specifide_tool__:doc_search"; },
			EditorPageKind:EDITOR: { return "__specifide_tool__:editor"; }
		]
	}

	replace Function is openToolTab(EditorPageKind is kind, String is title){
		local String is sentinel: toolSentinel(kind: kind);
		local Int is existing: findTabByPath(path: sentinel);
		if { existing >= 0 } then {
			selectTab(idx: existing);
			return;
		}
		saveActiveCursor();
		docs:add(item: EditorDocument(filePath: sentinel, text: '', customTitle: title, pageKind: kind));
		editorHost:onDocHistoryAdded(limit: EditorCoordinator:DEFAULT_UNDO_LIMIT);
		activeIdx: docs:length() - 1;
		syncAll();
	}
	replace Function of TextEmitter is documentText(){ return docTextEm; }
	replace Function of TextEmitter is activeFilePath(){ return activePathEm; }
	replace Function of TextEmitter is activeLanguage(){ return activeLangEm; }
	replace Function of TextEmitter is cursorStatus(){ return cursorStatusEm; }
	replace Function of BoolEmitter is editorFocused(){ return editorFocusedEm; }
	replace Function of BoolEmitter is wrapEnabled(){ return wrapEm; }
	replace Function of BoolEmitter is lineNumbersEnabled(){ return lineNumsEm; }
	replace Function of BoolEmitter is monospaceEnabled(){ return monoEm; }
	replace Function of BoolEmitter is horizontalScroll(){ return horizScrollEm; }
	replace Function of BoolEmitter is unsavedDialogOpen(){ return unsavedOpenEm; }
	replace Function of TextEmitter is unsavedDialogMessage(){ return unsavedMsgEm; }

	## Returns `true` if there is an active open document with unsaved edits.
	replace Function of Boolean is isActiveDirty(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return false; }
		return docs:get(index: activeIdx):dirty;
	}

	## Returns `true` if any open document tab has unsaved edits.
	Function of Boolean is hasAnyDirty(){
		local Boolean is found: false;
		times docs:length() { (Int is i)
			if { docs:get(index: i):dirty } then {
				found: true;
			}
		}
		return found;
	}

	## Returns the number of currently open document tabs.
	Function of Int is openCount(){ return docs:length(); }

	## Returns `true` if the active host reports undo steps available.
	Function of Boolean is hasUndo(){ return editorHost:hasUndo(); }

	## Returns `true` if the active host reports redo steps available.
	Function of Boolean is hasRedo(){ return editorHost:hasRedo(); }

	## Returns `true` if the active host reports an active selection.
	Function of Boolean is hasSelection(){ return editorHost:hasSelection(); }

	## Returns `true` if the host clipboard has text.
	Function of Boolean is hasClipboard(){ return editorHost:hasClipboard(); }

	local Function of Int is findTabByPath(String is path){
		local Int is hit: -1;
		times docs:length() { (Int is i)
			if { docs:get(index: i):filePath == path } then {
				hit: i;
			}
		}
		return hit;
	}

	local Function is emitTabTitles(){
		local [String] is titles: [];
		times docs:length() { (Int is i)
			titles:push(item: docs:get(index: i):tabTitle());
		}
		tabTitlesEm:emit(value: titles);
	}

	local Function is syncActiveDoc(){
		local Boolean is hasDoc: activeIdx >= 0 && activeIdx < docs:length();
		hasOpenDocEm:emit(value: hasDoc);
		emitTabTitles();
		if { !hasDoc } then {
			pageIsEditorEm:emit(value: true);
			pageIsLintEm:emit(value: false);
			pageIsTestsEm:emit(value: false);
			pageIsSettingsEm:emit(value: false);
			pageIsDocsEm:emit(value: false);
			selectedTabEm:emit(value: 0);
			syncingDoc: true;
			docTextEm:emit(value: '');
			syncingDoc: false;
			activePathEm:emit(value: '');
			activeLangEm:emit(value: '');
			cursorStatusEm:emit(value: '');
			syntaxCoord:sync(hasOpenDoc: false, filePath: '', langOverride: '');
			undoCoord:setOpen(next: false);
			findCoord:close();
			editorHost:onMenuStateChanged();
			return;
		}
		local EditorDocument is doc: docs:get(index: activeIdx);
		pageIsEditorEm:emit(value: doc:pageKind == EditorPageKind:EDITOR);
		pageIsLintEm:emit(value: doc:pageKind == EditorPageKind:LINT);
		pageIsTestsEm:emit(value: doc:pageKind == EditorPageKind:TESTS);
		pageIsSettingsEm:emit(value: doc:pageKind == EditorPageKind:SETTINGS);
		pageIsDocsEm:emit(value: doc:pageKind == EditorPageKind:DOCS);
		selectedTabEm:emit(value: activeIdx);
		if { doc:pageKind != EditorPageKind:EDITOR } then {
			activePathEm:emit(value: '');
			activeLangEm:emit(value: '');
			cursorStatusEm:emit(value: '');
			syntaxCoord:sync(hasOpenDoc: false, filePath: '', langOverride: '');
			undoCoord:setOpen(next: false);
			findCoord:close();
			editorHost:onMenuStateChanged();
			return;
		}
		syncingDoc: true;
		docTextEm:emit(value: doc:text);
		syncingDoc: false;
		activePathEm:emit(value: doc:filePath);
		activeLangEm:emit(value: doc:langOverride);
		editorHost:onDocHistoryActivated(index: activeIdx, limit: EditorCoordinator:DEFAULT_UNDO_LIMIT);
		syntaxCoord:sync(hasOpenDoc: true, filePath: doc:filePath, langOverride: doc:langOverride);
		undoCoord:refreshIfOpen();
		if { findCoord:getOpen():current() } then {
			findCoord:refreshMatches(jumpToNearest: false);
		}
		editorHost:onMenuStateChanged();
	}

	local Function is syncAll(){
		syncActiveDoc();
		local Function is cb: onNotifyRedrawCb;
		cb();
	}

	local Function is setActiveLanguage(String is langId){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local EditorDocument is doc: docs:get(index: activeIdx);
		doc:langOverride: langId;
		activeLangEm:emit(value: langId);
		syntaxCoord:sync(hasOpenDoc: true, filePath: doc:filePath, langOverride: langId);
		local Function is cb: onNotifyRedrawCb;
		cb();
	}

	local Function is saveActiveCursor(){
		if { activeIdx >= 0 && activeIdx < docs:length() } then {
			docs:get(index: activeIdx):cursorStatus: cursorStatusEm:current();
		}
	}

	replace Function is openFile(String is filePath){
		if { filePath:trim() == '' } then { return; }
		local Int is existing: findTabByPath(path: filePath);
		if { existing >= 0 } then {
			selectTab(idx: existing);
			return;
		}
		local String is content: fileStore:readText(path: filePath);
		saveActiveCursor();
		docs:add(item: EditorDocument(filePath: filePath, text: content));
		editorHost:onDocHistoryAdded(limit: EditorCoordinator:DEFAULT_UNDO_LIMIT);
		activeIdx: docs:length() - 1;
		editorFocusedEm:emit(value: true);
		syncAll();
	}

	replace Function is selectTab(Int is idx){
		if { idx < 0 || idx >= docs:length() || idx == activeIdx } then { return; }
		saveActiveCursor();
		activeIdx: idx;
		syncAll();
	}

	replace Function is reorderTab(Int is fromIdx, Int is toIdx){
		local Int is n: docs:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local EditorDocument is moved: docs:get(index: fromIdx);
		local Array of EditorDocument is nextDocs: Array();
		times n { (Int is i)
			if { i == toIdx && toIdx < fromIdx } then { nextDocs:add(item: moved); }
			if { i != fromIdx } then { nextDocs:add(item: docs:get(index: i)); }
			if { i == toIdx && toIdx > fromIdx } then { nextDocs:add(item: moved); }
		}
		docs: nextDocs;
		editorHost:onDocHistoryReordered(fromIdx: fromIdx, toIdx: toIdx);
		if { activeIdx == fromIdx } then {
			activeIdx: toIdx;
		} else {
			if { fromIdx < activeIdx && toIdx >= activeIdx } then {
				activeIdx: activeIdx - 1;
			} else {
				if { fromIdx > activeIdx && toIdx <= activeIdx } then {
					activeIdx: activeIdx + 1;
				}
			}
		}
		syncAll();
	}

	local Function is closeTabImmediate(Int is idx){
		if { idx < 0 || idx >= docs:length() } then { return; }
		docs:removeAt(index: idx);
		editorHost:onDocHistoryRemoved(index: idx);
		if { docs:length() == 0 } then {
			activeIdx: -1;
		} else {
			if { activeIdx >= docs:length() } then {
				activeIdx: docs:length() - 1;
			} else {
				if { idx < activeIdx } then {
					activeIdx: activeIdx - 1;
				}
			}
		}
		syncAll();
	}

	local Function is closeOtherTabsImmediate(Int is keepIdx){
		if { keepIdx < 0 || keepIdx >= docs:length() } then { return; }
		local EditorDocument is keep: docs:get(index: keepIdx);
		docs: Array([keep]);
		editorHost:onDocHistoryKeptOnly(keepIndex: keepIdx);
		activeIdx: 0;
		syncAll();
	}

	## Clears all open tabs immediately (used after confirmation or when clean).
	Function is clearAllTabs(){
		docs: Array();
		activeIdx: -1;
		editorHost:onDocHistoriesCleared(limit: EditorCoordinator:DEFAULT_UNDO_LIMIT);
		syncAll();
	}

	local Function is promptUnsaved(UnsavedActionKind is action, Int is tabIdx, String is message){
		pendingAction: action;
		pendingTabIdx: tabIdx;
		unsavedMsgEm:emit(value: message);
		unsavedOpenEm:emit(value: true);
		local Function is cb: onNotifyRedrawCb;
		cb();
	}

	local Function of Boolean is hasDirtyExcept(Int is keepIdx){
		local Boolean is found: false;
		times docs:length() { (Int is i)
			if { i != keepIdx && docs:get(index: i):dirty } then {
				found: true;
			}
		}
		return found;
	}

	replace Function is requestCloseTab(Int is idx){
		if { idx < 0 || idx >= docs:length() } then { return; }
		local EditorDocument is doc: docs:get(index: idx);
		if { doc:dirty } then {
			local String is name: IdePaths:baseName(path: doc:filePath);
			if { name == '' } then { name: 'Untitled'; }
			promptUnsaved(
				action: UnsavedActionKind:CLOSE_TAB,
				tabIdx: idx,
				message: "Save changes to \"{{name}}\" before closing?"
			);
			return;
		}
		closeTabImmediate(idx: idx);
	}

	replace Function is requestCloseOtherTabs(Int is keepIdx){
		if { keepIdx < 0 || keepIdx >= docs:length() } then { return; }
		if { hasDirtyExcept(keepIdx: keepIdx) } then {
			promptUnsaved(
				action: UnsavedActionKind:CLOSE_OTHERS,
				tabIdx: keepIdx,
				message: 'Save changes to other open tabs before closing them?'
			);
			return;
		}
		closeOtherTabsImmediate(keepIdx: keepIdx);
	}

	replace Function is requestCloseAllTabs(){
		if { hasAnyDirty() } then {
			promptUnsaved(
				action: UnsavedActionKind:CLOSE_ALL,
				tabIdx: -1,
				message: 'Save changes to all modified tabs before closing?'
			);
			return;
		}
		clearAllTabs();
	}

	## Requests closing the active project, prompting if any tab is dirty.
	Function is requestCloseProject(){
		if { hasAnyDirty() } then {
			promptUnsaved(
				action: UnsavedActionKind:CLOSE_PROJECT,
				tabIdx: -1,
				message: 'Save changes to modified files before closing the project?'
			);
			return;
		}
		clearAllTabs();
		local Function is cb: onAfterCloseProjectCb;
		cb();
	}

	## Prompts the user to save/discard/cancel dirty files before running [kind].
	Function is promptUnsavedForRun(RunCommandKind is kind, Boolean is useOverride){
		pendingRunKind: kind;
		pendingRunUseOverride: useOverride;
		promptUnsaved(
			action: UnsavedActionKind:RUN_COMMAND,
			tabIdx: -1,
			message: 'Save changes to modified files before building and running?'
		);
	}

	## Requests quitting the IDE, prompting if any tab is dirty.
	Function is requestQuit(){
		if { hasAnyDirty() } then {
			promptUnsaved(
				action: UnsavedActionKind:QUIT,
				tabIdx: -1,
				message: 'Save changes to modified files before quitting?'
			);
			return;
		}
		local Function is cb: onAfterQuitCb;
		cb();
	}

	local Function of Boolean is saveDocAt(Int is idx){
		if { idx < 0 || idx >= docs:length() } then { return true; }
		local EditorDocument is doc: docs:get(index: idx);
		if { doc:filePath == '' } then { return false; }
		if { fileStore:writeText(path: doc:filePath, content: doc:text) } then {
			doc:markSaved();
			return true;
		}
		return false;
	}

	local Function of Boolean is saveDirtyForPending(){
			if { pendingAction == UnsavedActionKind:CLOSE_TAB } then {
				return saveDocAt(idx: pendingTabIdx);
			}
			local Boolean is ok: true;
			local Boolean is anySaved: false;
			times docs:length() { (Int is i)
				local Boolean is shouldSave: (pendingAction != UnsavedActionKind:CLOSE_OTHERS || i != pendingTabIdx)
					&& docs:get(index: i):dirty;
				if { shouldSave } then {
					local String is docPath: docs:get(index: i):filePath;
					if { saveDocAt(idx: i) } then {
						anySaved: true;
						local Function(String) is savedCb: onFileSavedCb;
						savedCb(docPath);
					} else {
						ok: false;
					}
				}
			}
			if { anySaved } then {
				emitTabTitles();
				editorHost:onMenuStateChanged();
			}
			return ok;
	}

	local Function is executePendingAction(){
		local UnsavedActionKind is act: pendingAction;
		local Int is idx: pendingTabIdx;
		pendingAction: UnsavedActionKind:NONE;
		pendingTabIdx: -1;
		unsavedOpenEm:emit(value: false);
		if { act == UnsavedActionKind:CLOSE_TAB } then {
			closeTabImmediate(idx: idx);
		} else if { act == UnsavedActionKind:CLOSE_OTHERS } then {
			closeOtherTabsImmediate(keepIdx: idx);
		} else if { act == UnsavedActionKind:CLOSE_ALL } then {
			clearAllTabs();
		} else if { act == UnsavedActionKind:CLOSE_PROJECT } then {
			clearAllTabs();
			local Function is cb: onAfterCloseProjectCb;
			cb();
		} else if { act == UnsavedActionKind:QUIT } then {
			local Function() is cb: onAfterQuitCb;
			cb();
		} else if { act == UnsavedActionKind:RUN_COMMAND } then {
			local Function(RunCommandKind, Boolean) is cb: onRunConfirmedCb;
			cb(pendingRunKind, pendingRunUseOverride);
		}
	}

	replace Function is confirmSaveAndContinue(){
		if { !saveDirtyForPending() } then {
			emitTabTitles();
			editorHost:onMenuStateChanged();
			unsavedMsgEm:emit(value: 'Failed to save one or more files.');
			local Function is cb: onNotifyRedrawCb;
			cb();
			return;
		}
		executePendingAction();
	}

	replace Function is confirmDiscardAndContinue(){
		executePendingAction();
	}

	replace Function is cancelUnsavedDialog(){
		pendingAction: UnsavedActionKind:NONE;
		pendingTabIdx: -1;
		unsavedOpenEm:emit(value: false);
		local Function is cb: onNotifyRedrawCb;
		cb();
	}

	replace Function is requestSave(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local EditorDocument is doc: docs:get(index: activeIdx);
		if { !doc:dirty } then { return; }
		if { doc:filePath == '' } then {
			requestSaveAs();
			return;
		}
		if { saveDocAt(idx: activeIdx) } then {
			local Function(String) is savedCb: onFileSavedCb;
			savedCb(doc:filePath);
			emitTabTitles();
			editorHost:onMenuStateChanged();
			local Function is cb: onNotifyRedrawCb;
			cb();
		}
	}

	replace Function is requestSaveAs(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local Function is cb: onRequestSaveAsPickerCb;
		cb();
	}

	replace Function is completeSaveAs(String is targetPath){
		if { targetPath:trim() == '' || activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local EditorDocument is doc: docs:get(index: activeIdx);
		if { fileStore:writeText(path: targetPath, content: doc:text) } then {
			doc:markSaved(newPath: targetPath);
			local Function(String) is savedCb: onFileSavedCb;
			savedCb(targetPath);
			activePathEm:emit(value: targetPath);
			emitTabTitles();
			syntaxCoord:sync(hasOpenDoc: true, filePath: doc:filePath, langOverride: doc:langOverride);
			editorHost:onMenuStateChanged();
			local Function is cb: onNotifyRedrawCb;
			cb();
		}
	}

	## Reloads [filePath] from disk when it is open and has no unsaved local edits.
	Function is notifyExternalFileChange(String is filePath){
		local Int is idx: findTabByPath(path: filePath);
		if { idx < 0 } then { return; }
		local EditorDocument is doc: docs:get(index: idx);
		if { doc:pageKind != EditorPageKind:EDITOR || doc:dirty } then { return; }
		local String is diskText: fileStore:readText(path: filePath);
		if { diskText == doc:savedText } then { return; }
		doc:text: diskText;
		doc:savedText: diskText;
		doc:dirty: false;
		if { idx == activeIdx } then {
			syncingDoc: true;
			docTextEm:emit(value: diskText);
			syncingDoc: false;
			if { findCoord:getOpen():current() } then {
				findCoord:refreshMatches(jumpToNearest: false);
			}
			editorHost:onMenuStateChanged();
		}
		local Function is cb: onNotifyRedrawCb;
		cb();
	}

	replace Function is onDocumentEdited(String is nextText){
		if { syncingDoc || activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local EditorDocument is doc: docs:get(index: activeIdx);
		local Boolean is wasDirty: doc:dirty;
		doc:setText(next: nextText);
		if { doc:dirty != wasDirty } then {
			emitTabTitles();
		}
		if { findCoord:getOpen():current() } then {
			findCoord:refreshMatches(jumpToNearest: false);
		}
		undoCoord:refreshIfOpen();
		editorHost:onMenuStateChanged();
	}

	replace Function is requestUndo(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		editorHost:undo();
		undoCoord:refreshIfOpen();
		editorHost:onMenuStateChanged();
	}

	replace Function is requestRedo(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		editorHost:redo();
		undoCoord:refreshIfOpen();
		editorHost:onMenuStateChanged();
	}

	replace Function is requestUndoHistory(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		undoCoord:toggle();
		editorHost:onMenuStateChanged();
	}

	replace Function is requestCopy(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		editorHost:copySelection();
		editorHost:onMenuStateChanged();
	}

	replace Function is requestCut(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		editorHost:cutSelection();
		undoCoord:refreshIfOpen();
		editorHost:onMenuStateChanged();
	}

	replace Function is requestPaste(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		editorHost:pasteClipboard();
		undoCoord:refreshIfOpen();
		editorHost:onMenuStateChanged();
	}

	replace Function is requestSelectAll(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		editorHost:selectAll();
		editorHost:onMenuStateChanged();
	}

	replace Function is requestFind(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		findCoord:openFind();
	}

	replace Function is requestReplace(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		findCoord:openReplace();
	}

	replace Function is toggleWrap(){
		local Boolean is next: !wrapEm:current();
		wrapEm:emit(value: next);
		horizScrollEm:emit(value: !next);
		editorHost:onMenuStateChanged();
	}

	replace Function is toggleLineNumbers(){
		lineNumsEm:emit(value: !lineNumsEm:current());
		editorHost:onMenuStateChanged();
	}

	replace Function is toggleMonospace(){
		monoEm:emit(value: !monoEm:current());
		editorHost:onMenuStateChanged();
	}

	replace Function is showEditorContextMenu(Int is x, Int is y){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local Boolean is hasSel: editorHost:hasSelection();
		local Boolean is hasText: docs:get(index: activeIdx):text:length() > 0;
		editorHost:showContextMenu(
			items: Array([
				MenuActionDescriptor(label: 'Undo', shortcut: 'Ctrl+Z', enabled: editorHost:hasUndo(), onSelect: requestUndo),
				MenuActionDescriptor(label: 'Redo', shortcut: 'Ctrl+Y', enabled: editorHost:hasRedo(), onSelect: requestRedo),
				MenuActionDescriptor:separator(),
				MenuActionDescriptor(label: 'Copy', shortcut: 'Ctrl+C', enabled: hasSel, onSelect: requestCopy),
				MenuActionDescriptor(label: 'Cut', shortcut: 'Ctrl+X', enabled: hasSel, onSelect: requestCut),
				MenuActionDescriptor(label: 'Paste', shortcut: 'Ctrl+V', enabled: editorHost:hasClipboard(), onSelect: requestPaste),
				MenuActionDescriptor(label: 'Select All', shortcut: 'Ctrl+A', enabled: hasText, onSelect: requestSelectAll)
			]),
			x: x,
			y: y
		);
	}

	## Sets a gutter icon on 0-based raw [line] using [svg] tinted by [tintColor].
	Function is setGutterIcon(Int is line, String is svg, Int is tintColor){
		editorHost:setGutterIcon(line: line, svg: svg, tintColor: tintColor);
	}

	## Clears all gutter line icons on the active editor widget.
	Function is clearGutterIcons(){
		editorHost:clearGutterIcons();
	}

	## Adds a full-width background tint on 0-based raw [line] with RGBA color.
	Function is setDebugLineHighlight(Int is line, Int is r, Int is g, Int is b, Int is a){
		editorHost:clearLineBackgrounds();
		if { line >= 0 } then {
			editorHost:addLineBackground(line: line, r: r, g: g, b: b, a: a);
		}
	}

	## Clears any active full-width line background tint.
	Function is clearDebugLineHighlight(){
		editorHost:clearLineBackgrounds();
	}

	## Registers [action] invoked with the 0-based raw line when the editor gutter is clicked.
	Function is setOnGutterClick(Function(Int) is action){
		editorHost:setOnGutterClick(action: action);
	}

	## Returns the active document file path, or `''` if no tab is open.
	Function of String is currentActiveFilePath(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return ''; }
		return docs:get(index: activeIdx):filePath;
	}

	replace Function is showTabContextMenu(Int is idx, Int is x, Int is y){
		if { idx < 0 || idx >= docs:length() } then { return; }
		local Int is target: idx;
		local Boolean is hasOthers: docs:length() > 1;
		editorHost:showContextMenu(
			items: Array([
				MenuActionDescriptor(label: 'Close', onSelect: local Function(){ requestCloseTab(idx: target); }),
				MenuActionDescriptor(label: 'Close Others', enabled: hasOthers, onSelect: local Function(){ requestCloseOtherTabs(keepIdx: target); }),
				MenuActionDescriptor(label: 'Close All', onSelect: requestCloseAllTabs)
			]),
			x: x,
			y: y
		);
	}
}
