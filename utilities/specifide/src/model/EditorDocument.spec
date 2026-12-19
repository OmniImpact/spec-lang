#! Package specifide:model
#! In-memory state for a single open editor document tab in `specifide`.

## Tracks the path, content, dirty flag, language override, and cursor status of an open file.
Class is EditorDocument{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['specifide', 'model', EditorPageKind],
		['specifide', 'util', IdePaths]
	];

	String is filePath: '';
	String is customTitle: '';
	EditorPageKind is pageKind: EditorPageKind:EDITOR;
	String is savedText: '';
	String is text: '';
	Boolean is dirty: false;
	String is langOverride: '';
	String is cursorStatus: 'Ln 1, Col 1';

	## Initializes an [EditorDocument] for [filePath] with initial [text].
	replace Function is init(String is filePath: '', String is text: '', String is customTitle: '', EditorPageKind is pageKind: EditorPageKind:EDITOR){
		:filePath: filePath;
		:customTitle: customTitle;
		:pageKind: pageKind;
		:text: text;
		savedText: text;
		dirty: false;
		langOverride: '';
		cursorStatus: 'Ln 1, Col 1';
	}

	## Returns the display tab title, appending `•` when [dirty].
	Function of String is tabTitle(){
		if { customTitle != '' } then { return customTitle; }
		local String is name: IdePaths:baseName(path: filePath);
		if { name == '' } then { name: 'Untitled'; }
		if { dirty } then { return "{{name}} •"; }
		return name;
	}

	## Updates the document buffer to [next] and recomputes [dirty].
	Function is setText(String is next){
		text: next;
		dirty: text != savedText;
	}

	## Marks the current [text] as saved at [newPath] (or keeps [filePath] if empty).
	Function is markSaved(String is newPath: ''){
		if { newPath != '' } then {
			filePath: newPath;
		}
		savedText: text;
		dirty: false;
	}
}
