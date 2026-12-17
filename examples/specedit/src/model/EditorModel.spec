#! Package specedit:model
#! Pure domain model for SpecEdit (no UI or toolkit dependencies).

Class is EditorModel{
	replace [String] is namespace: ['specedit', 'model'];

	String is filePath: '';
	String is documentName: 'Untitled';
	Boolean is dirty: false;
	String is text: '';
	String is diskText: '';
	Int is diskSize: -1;
	Boolean is conflictPending: false;
	Boolean is readOnly: false;
	String is languageOverride: '';
	Int is savedCursor: 0;
}
