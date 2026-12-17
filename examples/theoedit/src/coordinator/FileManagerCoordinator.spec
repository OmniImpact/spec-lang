#! Package theoedit:coordinator
#! Coordinator for the theoedit file manager dialog (Open / Save As).
#! Uses [DirectoryScanner] and [PathTransformer] to transform the pure
#! [DirectoryListing] model for [IFileManagerCoordinator].

## Implements [IFileManagerCoordinator] to drive [FileManagerFrame].
Class of IFileManagerCoordinator is FileManagerCoordinator{
	replace [String] is namespace: ['theoedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, EnumEmitter, ListEmitter, TextEmitter]],
		['theoedit', 'coordinator', InMemoryFileStore],
		['theoedit', 'coordinator', 'interfaces', [IFileManagerCoordinator, IFileStore]],
		['theoedit', 'model', DirectoryListing],
		['theoedit', 'util', [EditorStrings, FileDialogMode, FileManagerFocus, PathTransformer]]
	];

	IFileStore is scanner: InMemoryFileStore();
	PathTransformer is paths: ();
	DirectoryListing is listing: ();
	FileDialogMode is mode: FileDialogMode:OPEN;
	String is curDir: '.';
	TextEmitter is fileNameEmitter: (initial: '');
	ListEmitter of String is entriesEmitter: ();
	TextEmitter is headerTitleEmitter: (initial: EditorStrings:FILE_MANAGER_TITLE);
	EnumEmitter of FileManagerFocus is focusEmitter: (initial: FileManagerFocus:LIST);
	EnumEmitter of FileManagerFocus is hoverEmitter: (initial: FileManagerFocus:NONE);
	BoolEmitter is listFocusActive: (initial: true);
	BoolEmitter is inputFocusActive: (initial: false);
	BoolEmitter is okFocusActive: (initial: false);
	BoolEmitter is cancelFocusActive: (initial: false);
	Function(String) is onConfirm: local Function(String is chosenPath){};
	Function() is onCancel: {};

	## Initializes the file manager coordinator in [mode] starting at [initialDir].
	##
	## @param mode: Dialog mode (`OPEN` or `SAVE_AS`).
	## @param initialDir: Initial directory path to scan.
	## @param initialName: Initial filename pre-populated in Save As mode.
	## @param onConfirm: Callback invoked with the resolved target file path.
	## @param onCancel: Callback invoked when the dialog is cancelled.
	## @param fileStore: Outbound [IFileStore] port for directory scanning.
	replace Function is init(
		FileDialogMode is mode: FileDialogMode:OPEN,
		String is initialDir: '.',
		String is initialName: '',
		Function(String) is onConfirm: local Function(String is chosenPath){},
		Function() is onCancel: {},
		IFileStore is fileStore: InMemoryFileStore()
	){
		:mode: mode;
		scanner: fileStore;
		fileNameEmitter:emit(value: initialName);
		:onConfirm: onConfirm;
		:onCancel: onCancel;
		if { isSaveAs() } then {
			emitFocus(target: FileManagerFocus:INPUT);
		} else {
			syncFocusActive(cur: FileManagerFocus:LIST);
		}
		navigateTo(nextDir: initialDir);
	}

	## Returns `true` when operating in Save As mode.
	##
	## @return: Save As mode flag.
	replace Function of Boolean is isSaveAs(){ mode == FileDialogMode:SAVE_AS }

	## Returns the primary confirm button label (`Save` or `Open`).
	##
	## @return: Button label string.
	replace Function of String is actionLabel(){
		if { isSaveAs() } then { return EditorStrings:LABEL_SAVE; }
		return EditorStrings:LABEL_OPEN;
	}

	## Returns the shortcut key character for the primary confirm button.
	##
	## @return: Shortcut key string.
	replace Function of String is actionKey(){
		if { isSaveAs() } then { return EditorStrings:KEY_SAVE; }
		return EditorStrings:KEY_OPEN;
	}

	## Returns the reactive filename input emitter.
	##
	## @return: Filename [TextEmitter].
	replace Function of TextEmitter is fileName(){ fileNameEmitter }

	## Returns the reactive directory-entries list emitter.
	##
	## @return: Directory entries [ListEmitter].
	replace Function of ListEmitter of String is entries(){ entriesEmitter }

	## Returns the reactive header title emitter.
	##
	## @return: Header title [TextEmitter].
	replace Function of TextEmitter is headerTitle(){ headerTitleEmitter }

	## Returns the reactive focus emitter for file manager controls.
	##
	## @return: Focus [EnumEmitter].
	replace Function of EnumEmitter of FileManagerFocus is focus(){ focusEmitter }

	## Returns a reactive active-focus [BoolEmitter] for [target].
	##
	## @param target: Target [FileManagerFocus] control.
	## @return: Active state [BoolEmitter].
	replace Function of BoolEmitter is focusActive(FileManagerFocus is target){
		match target when [
			FileManagerFocus:LIST: { return listFocusActive; },
			FileManagerFocus:INPUT: { return inputFocusActive; },
			FileManagerFocus:OK: { return okFocusActive; },
			FileManagerFocus:CANCEL: { return cancelFocusActive; },
			FileManagerFocus:NONE: { return BoolEmitter(initial: false); }
		];
	}

	local Function is syncFocusActive(FileManagerFocus is cur){
		listFocusActive:emit(value: cur == FileManagerFocus:LIST);
		inputFocusActive:emit(value: cur == FileManagerFocus:INPUT);
		okFocusActive:emit(value: cur == FileManagerFocus:OK);
		cancelFocusActive:emit(value: cur == FileManagerFocus:CANCEL);
	}

	## Scans [nextDir] and updates [entriesEmitter] and [headerTitleEmitter].
	##
	## @param nextDir: Directory path to scan.
	Function is navigateTo(String is nextDir){
		listing: scanner:scan(dir: nextDir);
		curDir: listing:dir;
		local [String] is nextEntries: [];
		listing:entries:each(action: local Function(String is item){
			nextEntries:push(item: item);
		});
		entriesEmitter:emit(value: nextEntries);
		headerTitleEmitter:emit(value: EditorStrings:fileManagerTitle(dir: curDir));
	}

	## Activates a directory or file [entry] from the listing.
	##
	## @param entry: Selected list entry string.
	replace Function is activateEntry(String is entry){
		if { entry == '..' } then {
			navigateTo(nextDir: paths:parentDir(dir: curDir));
			return;
		}
		if { entry:endsWith(suffix: '/') } then {
			navigateTo(nextDir: paths:childDir(dir: curDir, entry: entry));
			return;
		}
		fileNameEmitter:emit(value: entry);
		confirm(typedName: entry);
	}

	## Updates the filename input when a non-directory [entry] is highlighted.
	##
	## @param entry: Highlighted list entry string.
	replace Function is selectEntry(String is entry){
		if { !paths:isDirectoryEntry(entry: entry) } then {
			fileNameEmitter:emit(value: entry);
		}
	}

	## Updates the pending filename from [typedName].
	##
	## @param typedName: Current text input value.
	replace Function is onNameChanged(String is typedName){
		fileNameEmitter:emit(value: typedName);
	}

	## Confirms the file dialog with the current [fileNameEmitter] value.
	replace Function is confirmCurrent(){
		confirm(typedName: fileNameEmitter:current());
	}

	## Confirms the file dialog with [typedName].
	##
	## @param typedName: Filename or path to confirm.
	replace Function is confirm(String is typedName){
		local String is full: paths:resolveTargetPath(dir: curDir, typedName: typedName);
		if { full == '' } then { return; }
		onConfirm(full);
	}

	## Cancels and dismisses the file dialog.
	replace Function is cancel(){
		onCancel();
	}

	local Function is emitFocus(FileManagerFocus is target){
		focusEmitter:emit(value: target);
		syncFocusActive(cur: target);
	}

	## Updates the active focus target to [target].
	##
	## @param target: Target [FileManagerFocus] control.
	replace Function is setFocus(FileManagerFocus is target){
		if { focusEmitter:current() != target } then {
			emitFocus(target: target);
		}
	}

	## Updates hover state for [target].
	##
	## @param target: Hovered [FileManagerFocus] control.
	## @param isHovered: `true` when pointer entered, `false` when exited.
	replace Function is setHover(FileManagerFocus is target, Boolean is isHovered){
		if { isHovered } then {
			if { hoverEmitter:current() != target } then {
				hoverEmitter:emit(value: target);
			}
			return;
		}
		if { hoverEmitter:current() == target } then {
			hoverEmitter:emit(value: FileManagerFocus:NONE);
		}
	}

	## Handles `Esc` key press in the file manager.
	replace Function is handleEscKey(){
		cancel();
	}

	## Cycles focus between the directory/input area and action buttons.
	replace Function is handleMenuKey(){
		local FileManagerFocus is cur: focusEmitter:current();
		if { cur == FileManagerFocus:OK || cur == FileManagerFocus:CANCEL } then {
			if { isSaveAs() } then {
				emitFocus(target: FileManagerFocus:INPUT);
			} else {
				emitFocus(target: FileManagerFocus:LIST);
			}
			return;
		}
		emitFocus(target: FileManagerFocus:OK);
	}

	## Toggles focus between the directory list and filename input.
	replace Function is handleFocusToggleKey(){
		if { focusEmitter:current() == FileManagerFocus:LIST } then {
			emitFocus(target: FileManagerFocus:INPUT);
		} else {
			emitFocus(target: FileManagerFocus:LIST);
		}
	}

	## Moves focus up from action buttons to the filename input when applicable.
	##
	## @return: `true` if focus changed.
	replace Function of Boolean is handleUpFromActions(){
		local FileManagerFocus is cur: focusEmitter:current();
		if { cur == FileManagerFocus:OK || cur == FileManagerFocus:CANCEL } then {
			emitFocus(target: FileManagerFocus:INPUT);
			return true;
		}
		return false;
	}

	## Routes a file manager key event to dialog shortcuts.
	##
	## @param key: Key character string.
	## @param ctrl: `true` when Ctrl is held.
	## @param alt: `true` when Alt is held.
	## @param isEsc: `true` when Esc was pressed.
	## @param isUp: `true` when Up arrow was pressed.
	## @return: `true` if handled.
	replace Function of Boolean is handleKey(String is key, Boolean is ctrl, Boolean is alt, Boolean is isEsc, Boolean is isUp){
		if { isEsc } then {
			handleEscKey();
			return true;
		}
		if { (ctrl || alt) && key == 'm' } then {
			handleMenuKey();
			return true;
		}
		if { (ctrl || alt) && key == 'f' } then {
			handleFocusToggleKey();
			return true;
		}
		if { isUp } then {
			return handleUpFromActions();
		}
		false;
	}
}
