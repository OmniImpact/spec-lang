#! Package theoedit:coordinator
#! Coordinator for the Theo simple text editor.
#! Owns reactive UI emitters and editor workflow decisions, using
#! [FileStorage] and [PathTransformer] to transform the pure [EditorDocument] model.

## Implements [IEditorCoordinator] to drive [EditorFrame] and its child views.
Class of IEditorCoordinator is EditorCoordinator{
	replace [String] is namespace: ['theoedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'signal', [BoolEmitter, EnumEmitter, TextEmitter]],
		['base', 'sys', FileError],
		['theoedit', 'coordinator', [FileManagerCoordinator, InMemoryFileStore]],
		['theoedit', 'coordinator', 'interfaces', [IEditorCoordinator, IFileManagerCoordinator, IFileStore]],
		['theoedit', 'model', EditorDocument],
		['theoedit', 'util', [EditorFocus, EditorMessageMode, EditorStrings, FileDialogMode, PathTransformer]]
	];

	EditorDocument is doc: ();
	IFileStore is storage: InMemoryFileStore();
	PathTransformer is paths: ();
	String is filePath: '';
	Boolean is dirty: false;
	EditorMessageMode is messageMode: EditorMessageMode:NONE;
	Boolean is quitAfterSave: false;
	Boolean is openAfterSave: false;
	Boolean is reopenPending: false;

	Function() is onQuit: {};
	Function(IFileManagerCoordinator) is onPushFileManager: local Function(IFileManagerCoordinator is fmCoord){};
	Function() is onPopFileManager: {};

	EnumEmitter of EditorFocus is focusEmitter: (initial: EditorFocus:EDITOR);
	EnumEmitter of EditorFocus is hoverEmitter: (initial: EditorFocus:NONE);
	BoolEmitter is editorFocusActive: (initial: true);
	BoolEmitter is saveFocusActive: (initial: false);
	BoolEmitter is saveAsFocusActive: (initial: false);
	BoolEmitter is openFocusActive: (initial: false);
	BoolEmitter is quitFocusActive: (initial: false);
	BoolEmitter is promptSaveFocusActive: (initial: false);
	BoolEmitter is promptDiscardFocusActive: (initial: false);
	BoolEmitter is promptCancelFocusActive: (initial: false);

	TextEmitter is titleEmitter: (initial: EditorStrings:UNTITLED);
	TextEmitter is currentPathEmitter: (initial: '');
	TextEmitter is contentEmitter: (initial: '');
	TextEmitter is statusEmitter: (initial: EditorStrings:STATUS_DEFAULT);
	TextEmitter is messageTextEmitter: (initial: '');
	BoolEmitter is messageVisibleEmitter: (initial: false);

	## Initializes the editor coordinator and loads [filePath] when non-empty.
	##
	## @param filePath: Optional initial file path to open.
	## @param fileStore: Outbound [IFileStore] port for file/directory operations.
	replace Function is init(String is filePath: '', IFileStore is fileStore: InMemoryFileStore()){
		:filePath: filePath;
		storage: fileStore;
		syncFocusActive(cur: EditorFocus:EDITOR);
		load();
	}

	## Registers navigation callbacks.
	##
	## @param onQuit: Callback invoked to exit the application.
	## @param onPushFileManager: Callback invoked to push a [FileManagerFrame] for [IFileManagerCoordinator].
	## @param onPopFileManager: Callback invoked to pop the active [FileManagerFrame].
	Function is bindCallbacks(
		Function() is onQuit,
		Function(IFileManagerCoordinator) is onPushFileManager,
		Function() is onPopFileManager
	){
		:onQuit: onQuit;
		:onPushFileManager: onPushFileManager;
		:onPopFileManager: onPopFileManager;
	}

	## Returns the reactive document title emitter.
	##
	## @return: Title [TextEmitter].
	replace Function of TextEmitter is title(){ titleEmitter }

	## Returns the reactive current file path emitter.
	##
	## @return: Path [TextEmitter].
	replace Function of TextEmitter is currentPath(){ currentPathEmitter }

	## Returns the reactive document content emitter.
	##
	## @return: Content [TextEmitter].
	replace Function of TextEmitter is content(){ contentEmitter }

	## Returns the reactive status bar text emitter.
	##
	## @return: Status [TextEmitter].
	replace Function of TextEmitter is status(){ statusEmitter }

	## Returns the reactive prompt/message banner emitter.
	##
	## @return: Message [TextEmitter].
	replace Function of TextEmitter is messageText(){ messageTextEmitter }

	## Returns the reactive message banner visibility emitter.
	##
	## @return: Message banner [BoolEmitter].
	replace Function of BoolEmitter is messageVisible(){ messageVisibleEmitter }

	## Returns the reactive focus emitter for editor controls.
	##
	## @return: Focus [EnumEmitter].
	replace Function of EnumEmitter of EditorFocus is focus(){ focusEmitter }

	## Returns a reactive active-focus [BoolEmitter] for [target].
	##
	## @param target: Target [EditorFocus] control.
	## @return: Active state [BoolEmitter].
	replace Function of BoolEmitter is focusActive(EditorFocus is target){
		match target when [
			EditorFocus:EDITOR: { return editorFocusActive; },
			EditorFocus:SAVE: { return saveFocusActive; },
			EditorFocus:SAVE_AS: { return saveAsFocusActive; },
			EditorFocus:OPEN: { return openFocusActive; },
			EditorFocus:QUIT: { return quitFocusActive; },
			EditorFocus:PROMPT_SAVE: { return promptSaveFocusActive; },
			EditorFocus:PROMPT_DISCARD: { return promptDiscardFocusActive; },
			EditorFocus:PROMPT_CANCEL: { return promptCancelFocusActive; },
			EditorFocus:NONE: { return BoolEmitter(initial: false); }
		];
	}

	local Function is syncFocusActive(EditorFocus is cur){
		editorFocusActive:emit(value: cur == EditorFocus:EDITOR);
		saveFocusActive:emit(value: cur == EditorFocus:SAVE);
		saveAsFocusActive:emit(value: cur == EditorFocus:SAVE_AS);
		openFocusActive:emit(value: cur == EditorFocus:OPEN);
		quitFocusActive:emit(value: cur == EditorFocus:QUIT);
		promptSaveFocusActive:emit(value: cur == EditorFocus:PROMPT_SAVE);
		promptDiscardFocusActive:emit(value: cur == EditorFocus:PROMPT_DISCARD);
		promptCancelFocusActive:emit(value: cur == EditorFocus:PROMPT_CANCEL);
	}

	## Synchronizes reactive emitters from [doc].
	##
	## @param emitContent: When `true`, also emits [doc:text] to [contentEmitter].
	local Function is syncFromDoc(Boolean is emitContent){
		filePath: doc:filePath;
		dirty: doc:dirty;
		currentPathEmitter:emit(value: doc:filePath);
		titleEmitter:emit(value: paths:formatDocumentTitle(filePath: doc:filePath, dirty: doc:dirty));
		if { emitContent } then {
			contentEmitter:emit(value: doc:text);
		}
	}

	## Loads [filePath] from [storage] into [doc].
	Function is load(){
		local String is loadedText: storage:readText(path: filePath);
		doc:replaceWith(path: filePath, nextText: loadedText);
		syncFromDoc(emitContent: true);
	}

	## Opens [path], clears any active prompt, and updates status.
	##
	## @param path: File path to open.
	Function is openFile(String is path){
		filePath: path;
		clearMessage();
		load();
		statusEmitter:emit(value: EditorStrings:STATUS_OPENED);
	}

	## Handles document text edits from [EditorBody].
	##
	## @param nextText: Updated document text.
	replace Function is onTextChanged(String is nextText){
		local Boolean is wasDirty: doc:dirty;
		doc:updateText(nextText: nextText);
		dirty: doc:dirty;
		contentEmitter:emit(value: nextText);
		if { !wasDirty } then {
			titleEmitter:emit(value: paths:formatDocumentTitle(filePath: doc:filePath, dirty: doc:dirty));
		}
	}

	## Saves [doc] to its current [doc:filePath]; returns `false` when untitled or write fails.
	##
	## @return: `true` if saved.
	Function of Boolean is save(){
		if { doc:filePath == '' } then {
			return false;
		}
		return saveTo(path: doc:filePath);
	}

	## Writes [doc:text] to [path] via [storage] and updates status/title emitters.
	##
	## @param path: Destination file path.
	## @return: `true` if the write succeeded.
	Function of Boolean is saveTo(String is path){
		local Boolean is ok: false;
		local String is errMsg: '';
		match storage:writeText(path: path, content: doc:text) when [
			Result:Ok: local Function(Int is bytes){ ok: true; },
			Result:Err: local Function(SpecError of FileError is err){ errMsg: err:description; }
		];
		if { ok } then {
			doc:markSaved(path: path);
			messageMode: EditorMessageMode:NONE;
			messageVisibleEmitter:emit(value: false);
			syncFromDoc(emitContent: false);
			statusEmitter:emit(value: EditorStrings:STATUS_SAVED);
		} else {
			statusEmitter:emit(value: EditorStrings:saveFailed(err: errMsg));
		}
		return ok;
	}

	local Function is emitFocus(EditorFocus is target){
		focusEmitter:emit(value: target);
		syncFocusActive(cur: target);
	}

	## Updates the active focus target to [target].
	##
	## @param target: Target [EditorFocus] control.
	replace Function is setFocus(EditorFocus is target){
		if { focusEmitter:current() != target } then {
			emitFocus(target: target);
		}
	}

	## Updates hover state for [target].
	##
	## @param target: Hovered [EditorFocus] control.
	## @param isHovered: `true` when pointer entered, `false` when exited.
	replace Function is setHover(EditorFocus is target, Boolean is isHovered){
		if { isHovered } then {
			if { hoverEmitter:current() != target } then {
				hoverEmitter:emit(value: target);
			}
			return;
		}
		if { hoverEmitter:current() == target } then {
			hoverEmitter:emit(value: EditorFocus:NONE);
		}
	}

	## Moves focus to the editor body.
	local Function is focusEditor(){
		emitFocus(target: EditorFocus:EDITOR);
	}

	## Moves focus to the bottom action bar.
	local Function is focusMenu(){
		emitFocus(target: EditorFocus:SAVE);
	}

	## Moves focus to the unsaved-changes prompt's Save button.
	local Function is focusPromptSave(){
		emitFocus(target: EditorFocus:PROMPT_SAVE);
	}

	## Pushes a [FileManagerCoordinator] dialog in [mode] (`OPEN` or `SAVE_AS`).
	##
	## @param mode: File dialog mode.
	Function is openFileDialog(FileDialogMode is mode){
		local String is initName: if({ mode == FileDialogMode:SAVE_AS }, { doc:filePath }, { '' });
		local FileManagerCoordinator is fmCoord: (
			mode: mode,
			initialDir: '.',
			initialName: initName,
			fileStore: storage,
			onConfirm: local Function(String is chosenPath){
				local Boolean is finished: false;
				completeFileDialog(
					mode: mode,
					path: chosenPath,
					onReadyToQuit: {
						finished: true;
						onPopFileManager();
						onQuit();
					}
				);
				if { !finished } then {
					onPopFileManager();
					focusEditor();
					openPendingFileDialog();
				}
			},
			onCancel: {
				clearMessage();
				onPopFileManager();
				focusEditor();
			}
		);
		onPushFileManager(fmCoord);
	}

	## Saves the current file, or opens Save As when untitled.
	replace Function is triggerSave(){
		if { doc:filePath == '' } then {
			openFileDialog(mode: FileDialogMode:SAVE_AS);
			return;
		}
		save();
		focusEditor();
	}

	## Opens the Save As file manager dialog.
	replace Function is triggerSaveAs(){
		openFileDialog(mode: FileDialogMode:SAVE_AS);
	}

	## Opens the Open file manager dialog (prompting first if dirty).
	replace Function is triggerOpen(){
		if { doc:dirty } then {
			messageMode: EditorMessageMode:CONFIRM_OPEN;
			messageTextEmitter:emit(value: EditorStrings:PROMPT_UNSAVED_OPEN);
			messageVisibleEmitter:emit(value: true);
			focusPromptSave();
			return;
		}
		openFileDialog(mode: FileDialogMode:OPEN);
	}

	## Opens the Open dialog that a save-then-open prompt deferred until the
	## Save As dialog had been dismissed.
	Function is openPendingFileDialog(){
		if { reopenPending } then {
			reopenPending: false;
			openFileDialog(mode: FileDialogMode:OPEN);
		}
	}

	## Quits the editor (prompting first if dirty).
	replace Function is triggerQuit(){
		if { doc:dirty } then {
			showUnsavedPrompt();
			focusPromptSave();
			return;
		}
		onQuit();
	}

	## Handles Save on the unsaved-changes prompt.
	replace Function is triggerPromptSave(){
		local Boolean is opening: messageMode == EditorMessageMode:CONFIRM_OPEN;
		clearMessage();
		if { doc:filePath == '' } then {
			if { opening } then {
				openAfterSave: true;
			} else {
				quitAfterSave: true;
			}
			openFileDialog(mode: FileDialogMode:SAVE_AS);
			return;
		}
		if { save() } then {
			if { opening } then {
				openFileDialog(mode: FileDialogMode:OPEN);
			} else {
				onQuit();
			}
		}
	}

	## Handles Discard on the unsaved-changes prompt.
	replace Function is triggerPromptDiscard(){
		if { messageMode == EditorMessageMode:CONFIRM_OPEN } then {
			clearMessage();
			openFileDialog(mode: FileDialogMode:OPEN);
			return;
		}
		onQuit();
	}

	## Handles Cancel on the unsaved-changes prompt.
	replace Function is triggerPromptCancel(){
		clearMessage();
		focusEditor();
	}

	## Toggles focus between the editor and bottom action bar, or cancels an active prompt.
	replace Function is toggleMenuOrCancelPrompt(){
		if { hasMessage() } then {
			triggerPromptCancel();
			return;
		}
		if { focusEmitter:current() == EditorFocus:EDITOR } then {
			focusMenu();
		} else {
			focusEditor();
		}
	}

	## Routes a frame key event to editor shortcuts.
	##
	## @param key: Key character string.
	## @param ctrl: `true` when Ctrl is held.
	## @param alt: `true` when Alt is held.
	## @param isEsc: `true` when Esc was pressed.
	## @return: `true` if handled.
	replace Function of Boolean is handleKey(String is key, Boolean is ctrl, Boolean is alt, Boolean is isEsc){
		if { ((ctrl || alt) && key == 'm') || isEsc } then {
			toggleMenuOrCancelPrompt();
			return true;
		}
		false;
	}

	## Routes a bottom action bar key event (`Up` returns focus to editor).
	##
	## @param isUp: `true` when Up arrow was pressed.
	## @return: `true` if handled.
	replace Function of Boolean is handleActionBarKey(Boolean is isUp){
		local EditorFocus is cur: focusEmitter:current();
		if { isUp && (cur == EditorFocus:SAVE || cur == EditorFocus:SAVE_AS || cur == EditorFocus:OPEN || cur == EditorFocus:QUIT) } then {
			focusEditor();
			return true;
		}
		false;
	}

	## Routes a message panel key event (`Esc` cancels active prompt).
	##
	## @param isEsc: `true` when Esc was pressed.
	## @return: `true` if handled.
	replace Function of Boolean is handleMessageKey(Boolean is isEsc){
		local EditorFocus is cur: focusEmitter:current();
		if { isEsc && (cur == EditorFocus:PROMPT_SAVE || cur == EditorFocus:PROMPT_DISCARD || cur == EditorFocus:PROMPT_CANCEL) } then {
			triggerPromptCancel();
			return true;
		}
		false;
	}

	## Applies a confirmed file dialog result in [mode] for [path].
	##
	## @param mode: File dialog mode (`OPEN` or `SAVE_AS`).
	## @param path: Resolved file path.
	## @param onReadyToQuit: Callback invoked when Save As completes a pending quit.
	Function is completeFileDialog(FileDialogMode is mode, String is path, Function() is onReadyToQuit){
		if { mode == FileDialogMode:SAVE_AS } then {
			local Boolean is shouldQuit: quitAfterSave;
			local Boolean is shouldOpen: openAfterSave;
			local Boolean is saved: saveTo(path: path);
			quitAfterSave: false;
			openAfterSave: false;
			if { saved && shouldQuit } then {
				onReadyToQuit();
			}
			if { saved && shouldOpen } then {
				reopenPending: true;
			}
			return;
		}
		openFile(path: path);
	}

	## Displays the unsaved-changes quit confirmation banner.
	Function is showUnsavedPrompt(){
		messageMode: EditorMessageMode:CONFIRM_QUIT;
		messageTextEmitter:emit(value: EditorStrings:PROMPT_UNSAVED_QUIT);
		messageVisibleEmitter:emit(value: true);
	}

	## Clears any active confirmation banner and pending flags.
	Function is clearMessage(){
		messageMode: EditorMessageMode:NONE;
		quitAfterSave: false;
		openAfterSave: false;
		messageTextEmitter:emit(value: '');
		messageVisibleEmitter:emit(value: false);
	}

	## Returns `true` when an unsaved-changes confirmation prompt is visible.
	##
	## @return: Message banner visibility flag.
	replace Function of Boolean is hasMessage(){ messageMode != EditorMessageMode:NONE }
}
