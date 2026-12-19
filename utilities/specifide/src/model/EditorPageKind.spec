#! Package specifide:model
#! Enumerates main-area tab page kinds hosted by [EditorAreaView].

## Discriminates file editor tabs from built-in main-area tool/browser tabs.
Enum is EditorPageKind{
	replace [String] is namespace: ['specifide', 'model'];

	EDITOR,
	LINT,
	TESTS,
	SETTINGS,
	DOCS,
	DOC_SEARCH
}
