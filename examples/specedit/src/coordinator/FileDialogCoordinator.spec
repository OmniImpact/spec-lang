#! Package specedit:coordinator
#! Coordinator owning the SpecEdit [FileDialog] open/save/directory-pin state and callbacks.

Class of BaseCoordinator, IFileDialogCoordinator is FileDialogCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', IFileDialogCoordinator]
	];

	BoolEmitter is open: (initial: false);
	BoolEmitter is saveMode: (initial: false);
	BoolEmitter is dirMode: (initial: false);
	TextEmitter is title: (initial: SpecEditStrings:FILE_DIALOG_TITLE);
	TextEmitter is suggestedName: (initial: '');
	Boolean is allowMultiple: false;
	Boolean is pinMode: false;

	Function is selectedHandler: local Function(Array of String is _paths){};

	replace Function is init(Function is onSelected: local Function(Array of String is _paths){}){
		selectedHandler: onSelected;
	}

	replace Function of BoolEmitter is getOpen(){ open }
	replace Function of BoolEmitter is getSaveMode(){ saveMode }
	replace Function of BoolEmitter is getDirectoryMode(){ dirMode }
	replace Function of TextEmitter is getTitle(){ title }
	replace Function of TextEmitter is getSuggestedName(){ suggestedName }
	replace Function of Boolean is isAllowMultiple(){ allowMultiple }

	## Opens the dialog in multi-file open mode.
	Function is openForFiles(){
		pinMode: false;
		allowMultiple: true;
		saveMode:emit(value: false);
		dirMode:emit(value: false);
		title:emit(value: SpecEditStrings:FILE_DIALOG_TITLE);
		suggestedName:emit(value: '');
		open:emit(value: true);
	}

	## Opens the dialog in Save As mode with [suggested].
	Function is openForSave(String is suggested){
		pinMode: false;
		allowMultiple: false;
		saveMode:emit(value: true);
		dirMode:emit(value: false);
		title:emit(value: SpecEditStrings:SAVE_DIALOG_TITLE);
		suggestedName:emit(value: suggested);
		open:emit(value: true);
	}

	## Opens the dialog in folder-selection mode for pinning a location.
	Function is openForPinDir(){
		pinMode: true;
		allowMultiple: false;
		saveMode:emit(value: false);
		dirMode:emit(value: true);
		title:emit(value: SpecEditStrings:PIN_LOCATION_DIALOG_TITLE);
		suggestedName:emit(value: '');
		open:emit(value: true);
	}

	replace Function is onSelected(Array of String is paths){
		open:emit(value: false);
		selectedHandler(paths);
	}

	replace Function is cancel(){
		pinMode: false;
		open:emit(value: false);
	}
}
