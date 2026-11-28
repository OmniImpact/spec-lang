#! Package specedit:model
#! Pure domain model for SpecEdit (no UI or toolkit dependencies).

Class is EditorModel{
	replace [String] is namespace: ['specedit', 'model'];

	replace [[String]] is using: [
		['base', 'scrap', UndoHistory],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings]
	];

	String is filePath: '';
	String is documentName: SpecEditStrings:UNTITLED;
	Boolean is dirty: false;
	String is text: '';
	String is diskText: '';
	Int is diskSize: -1;
	Boolean is conflictPending: false;
	Boolean is readOnly: false;
	String is languageOverride: '';
	Int is savedCursor: 0;
	UndoHistory is undoHistory: UndoHistory(maxSteps: SpecEditNumerics:UNDO_LIMIT_DEFAULT, useLineCol: true);

	replace Function is init(String is documentName: SpecEditStrings:UNTITLED, Int is undoLimit: SpecEditNumerics:UNDO_LIMIT_DEFAULT){
		:filePath: '';
		:documentName: documentName;
		dirty: false;
		text: '';
		diskText: '';
		diskSize: -1;
		conflictPending: false;
		readOnly: false;
		languageOverride: '';
		:savedCursor: 0;
		:undoHistory: UndoHistory(maxSteps: undoLimit, useLineCol: true);
	}
}
