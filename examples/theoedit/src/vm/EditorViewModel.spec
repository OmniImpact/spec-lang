#! Package theoedit:vm
#! ViewModel for the Theo simple text editor.
#! Owns reactive UI emitters and editor workflow decisions, using
#! [FileStorage] and [PathTransformer] to transform the pure [EditorDocument] model.

Class is EditorViewModel{
	replace [String] is namespace: ['theoedit', 'vm'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'signal', [EnumEmitter, TextEmitter]],
		['base', 'sys', FileError],
		['theoedit', 'model', EditorDocument],
		['theoedit', 'util', [EditorFocus, EditorMessageMode, EditorStrings, FileDialogMode, FileStorage, PathTransformer]],
		['theoedit', 'vm', FileManagerViewModel]
	];

	EditorDocument is doc: ();
	FileStorage is storage: ();
	PathTransformer is paths: ();
	String is filePath: '';
	Boolean is dirty: false;
	EditorMessageMode is messageMode: EditorMessageMode:NONE;
	Boolean is quitAfterSave: false;
	Boolean is openAfterSave: false;
	Boolean is reopenPending: false;

	Function is onQuit: local Function(){};
	Function is onPushFileManager: local Function(FileManagerViewModel is _fmVm){};
	Function is onPopFileManager: local Function(){};
	Function is onRebuild: local Function(){};

	EnumEmitter of EditorFocus is focus: (initial: EditorFocus:EDITOR);
	EnumEmitter of EditorFocus is hover: (initial: EditorFocus:NONE);

	TextEmitter is title: (initial: EditorStrings:UNTITLED);
	TextEmitter is currentPath: (initial: '');
	TextEmitter is content: (initial: '');
	TextEmitter is status: (initial: EditorStrings:STATUS_DEFAULT);
	TextEmitter is messageText: (initial: '');

	replace Function is init(String is filePath: ''){
		:filePath: filePath;
		load();
	}

	local Function is syncFromDoc(Boolean is emitContent){
		filePath: doc:filePath;
		dirty: doc:dirty;
		currentPath:emit(value: doc:filePath);
		title:emit(value: paths:formatDocumentTitle(filePath: doc:filePath, dirty: doc:dirty));
		if { emitContent } then {
			content:emit(value: doc:text);
		}
	}

	Function is load(){
		local String is loadedText: storage:readText(path: filePath);
		doc:replaceWith(path: filePath, nextText: loadedText);
		syncFromDoc(emitContent: true);
	}

	Function is openFile(String is path){
		filePath: path;
		clearMessage();
		load();
		status:emit(value: EditorStrings:STATUS_OPENED);
	}

	Function is onTextChanged(String is nextText){
		local Boolean is wasDirty: doc:dirty;
		doc:updateText(nextText: nextText);
		dirty: doc:dirty;
		content:emit(value: nextText);
		if { !wasDirty } then {
			title:emit(value: paths:formatDocumentTitle(filePath: doc:filePath, dirty: doc:dirty));
		}
	}

	Function of Boolean is save(){
		if { doc:filePath == '' } then {
			return false;
		}
		return saveTo(path: doc:filePath);
	}

	Function of Boolean is saveTo(String is path){
		local Boolean is ok: false;
		local String is errMsg: '';
		match storage:writeText(path: path, content: doc:text) when [
			Result:Ok: local Function(Int is _bytes){ ok: true; },
			Result:Err: local Function(SpecError of FileError is err){ errMsg: err:description; }
		];
		if { ok } then {
			doc:markSaved(path: path);
			messageMode: EditorMessageMode:NONE;
			syncFromDoc(emitContent: false);
			status:emit(value: EditorStrings:STATUS_SAVED);
		} else {
			status:emit(value: EditorStrings:saveFailed(err: errMsg));
		}
		return ok;
	}

	Function is setFocus(EditorFocus is target){
		if { focus:current() != target } then {
			focus:emit(value: target);
		}
	}

	Function is setHover(EditorFocus is target, Boolean is isHovered){
		if { isHovered } then {
			if { hover:current() != target } then {
				hover:emit(value: target);
			}
			return;
		}
		if { hover:current() == target } then {
			hover:emit(value: EditorFocus:NONE);
		}
	}

	local Function is focusEditor(){
		focus:emit(value: EditorFocus:EDITOR);
	}

	local Function is focusMenu(){
		focus:emit(value: EditorFocus:SAVE);
	}

	local Function is focusPromptSave(){
		focus:emit(value: EditorFocus:PROMPT_SAVE);
	}

	Function is openFileDialog(FileDialogMode is mode){
		local String is initName: if({ mode == FileDialogMode:SAVE_AS }, { doc:filePath }, { '' });
		local FileManagerViewModel is fmVm: (
			mode: mode,
			initialDir: '.',
			initialName: initName,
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
		onPushFileManager(fmVm);
	}

	Function is triggerSave(){
		if { doc:filePath == '' } then {
			openFileDialog(mode: FileDialogMode:SAVE_AS);
			return;
		}
		save();
		focusEditor();
	}

	Function is triggerSaveAs(){
		openFileDialog(mode: FileDialogMode:SAVE_AS);
	}

	Function is triggerOpen(){
		if { doc:dirty } then {
			messageMode: EditorMessageMode:CONFIRM_OPEN;
			messageText:emit(value: EditorStrings:PROMPT_UNSAVED_OPEN);
			onRebuild();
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

	Function is triggerQuit(){
		if { doc:dirty } then {
			showUnsavedPrompt();
			onRebuild();
			focusPromptSave();
			return;
		}
		onQuit();
	}

	Function is triggerPromptSave(){
		local Boolean is opening: messageMode == EditorMessageMode:CONFIRM_OPEN;
		clearMessage();
		onRebuild();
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

	Function is triggerPromptDiscard(){
		if { messageMode == EditorMessageMode:CONFIRM_OPEN } then {
			clearMessage();
			onRebuild();
			openFileDialog(mode: FileDialogMode:OPEN);
			return;
		}
		onQuit();
	}

	Function is triggerPromptCancel(){
		clearMessage();
		onRebuild();
		focusEditor();
	}

	Function is toggleMenuOrCancelPrompt(){
		if { hasMessage() } then {
			triggerPromptCancel();
			return;
		}
		if { focus:current() == EditorFocus:EDITOR } then {
			focusMenu();
		} else {
			focusEditor();
		}
	}

	Function is completeFileDialog(FileDialogMode is mode, String is path, Function is onReadyToQuit){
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

	Function is showUnsavedPrompt(){
		messageMode: EditorMessageMode:CONFIRM_QUIT;
		messageText:emit(value: EditorStrings:PROMPT_UNSAVED_QUIT);
	}

	Function is clearMessage(){
		messageMode: EditorMessageMode:NONE;
		quitAfterSave: false;
		openAfterSave: false;
		messageText:emit(value: '');
	}

	Function of Boolean is hasMessage(){ messageMode != EditorMessageMode:NONE }
}
