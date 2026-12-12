#! Package specdraw:coordinator
#! Sub-coordinator driving [FileDialog] open/save flows.

## Manages [FileDialog] emitter state and delegates selection to callbacks.
Class of IFileDialogCoordinator is FileDialogCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'coordinator', 'interfaces', IFileDialogCoordinator]
	];

	local BoolEmitter is openEm: (initial: false);
	local BoolEmitter is saveModeEm: (initial: false);
	local TextEmitter is titleEm: (initial: SpecDrawStrings:DIALOG_OPEN_TITLE);
	local TextEmitter is suggestedNameEm: (initial: '');
	local Function is pendingOnSelect: local Function(String is _p){};

	replace Function of BoolEmitter is getOpen(){ return openEm; }
	replace Function of BoolEmitter is getSaveMode(){ return saveModeEm; }
	replace Function of TextEmitter is getTitle(){ return titleEm; }
	replace Function of TextEmitter is getSuggestedName(){ return suggestedNameEm; }

	## Opens the dialog in Open mode.
	Function is showOpen(Function(String) is onSelect){
		pendingOnSelect: onSelect;
		saveModeEm:emit(value: false);
		titleEm:emit(value: SpecDrawStrings:DIALOG_OPEN_TITLE);
		suggestedNameEm:emit(value: '');
		openEm:emit(value: true);
	}

	## Opens the dialog in Save As mode with [suggestedName].
	Function is showSave(String is suggestedName, Function(String) is onSelect){
		pendingOnSelect: onSelect;
		saveModeEm:emit(value: true);
		titleEm:emit(value: SpecDrawStrings:DIALOG_SAVE_TITLE);
		suggestedNameEm:emit(value: suggestedName);
		openEm:emit(value: true);
	}

	replace Function is onSelected(Array of String is paths){
		openEm:emit(value: false);
		if { paths:length() > 0 } then {
			local String is p: paths:get(index: 0);
			if { p:length() > 0 } then {
				local Function(String) is cb: pendingOnSelect;
				cb(p);
			}
		}
	}

	replace Function is cancel(){
		openEm:emit(value: false);
	}
}
