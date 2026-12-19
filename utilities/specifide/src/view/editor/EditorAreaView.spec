#! Package specifide:view:editor
#! Pure CIMV [SuitView] rendering the main-area tabs (`CodeEditorView`, `LintView`, `TestsView`, `SettingsView`, `DocsPageView`).

## Central main-area tab host driven by [IEditorCoordinator].
Class of SuitView is EditorAreaView{
	replace [String] is namespace: ['specifide', 'view', 'editor'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'struct', Array],
		['base', 'stitch', [ScrollView, SuitView, TabContainer]],
		['base', 'suit', 'layout', [Align, Column, Node]],
		['base', 'wardrobe', CodeEditorView],
		['specifide', 'coordinator', 'interfaces', IEditorCoordinator],
		['specifide', 'view', 'editor', [FindReplaceBarView, UndoHistoryPopoverView]]
	];

	IEditorCoordinator is editorCoord;
	local CodeEditorView is editorBody: ();
	local Node is lintPage: ();
	local Node is testsPage: ();
	local Node is settingsPage: ();
	local Node is docsPage: ();

	## Initializes [EditorAreaView] with hoisted [editorCoord] and optional main-area tool pages.
	replace Function is init(
		IEditorCoordinator is editorCoord,
		Node is lintPage: (),
		Node is testsPage: (),
		Node is settingsPage: (),
		Node is docsPage: ()
	){
		:editorCoord: editorCoord;
		:lintPage: lintPage;
		:testsPage: testsPage;
		:settingsPage: settingsPage;
		:docsPage: docsPage;
	}

	## Releases the embedded [CodeEditorView] and owned tool views during workspace teardown.
	replace Function is onDestroy(){
		editorBody:dispose();
	}

	## Returns the shared [CodeEditorView] instance for [EditorHostAdapter] wiring.
	Function of CodeEditorView is getEditorBody(){ return editorBody; }

	replace Function of Node is onCreate(){
		editorBody: CodeEditorView(
			text: editorCoord:documentText(),
			filePath: editorCoord:activeFilePath(),
			language: editorCoord:activeLanguage(),
			wrap: editorCoord:wrapEnabled(),
			lineNumbers: editorCoord:lineNumbersEnabled(),
			monospace: editorCoord:monospaceEnabled(),
			showBackground: BoolEmitter(initial: false),
			cursorStatus: editorCoord:cursorStatus(),
			focused: editorCoord:editorFocused(),
			onTextChange: editorCoord:onDocumentEdited,
			onRightClickMenu: editorCoord:showEditorContextMenu,
			defaultContextMenu: false
		);

		local Node is editorPane: Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			visible: editorCoord:activePageIsEditor(),
			flexFlags: Array([true, false]),
			children: Array([
				UndoHistoryPopoverView:build(
					coord: editorCoord:undoHistory(),
					anchor: ScrollView(
						child: editorBody as Node,
						horizontal: editorCoord:horizontalScroll(),
						compact: true,
						showEndCaps: true,
						showJumpButtons: true
					) as Node
				) as Node,
				FindReplaceBarView:build(coord: editorCoord:findReplace())
			])
		) as Node;

		local Node is lintSlot: Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			visible: editorCoord:activePageIsLint(),
			flexFlags: Array([true]),
			children: Array([lintPage])
		) as Node;

		local Node is testsSlot: Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			visible: editorCoord:activePageIsTests(),
			flexFlags: Array([true]),
			children: Array([testsPage])
		) as Node;

		local Node is settingsSlot: Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			visible: editorCoord:activePageIsSettings(),
			flexFlags: Array([true]),
			children: Array([settingsPage])
		) as Node;

		local Node is docsSlot: Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			visible: editorCoord:activePageIsDocs(),
			flexFlags: Array([true]),
			children: Array([docsPage])
		) as Node;

		local Node is mainStack: Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, true, true, true, true]),
			children: Array([editorPane, lintSlot, testsSlot, settingsSlot, docsSlot])
		) as Node;

		return TabContainer(
			titlesEmitter: editorCoord:tabTitles(),
			selectedIndex: editorCoord:selectedTabIndex(),
			pages: Array([mainStack]),
			visible: editorCoord:hasOpenDoc(),
			draggable: true,
			closable: true,
			useBackgroundSurface: true,
			contentPaddingPt: 0.0,
			onTabChange: editorCoord:selectTab,
			onReorder: editorCoord:reorderTab,
			onRightClickTab: editorCoord:showTabContextMenu,
			onCloseTab: editorCoord:requestCloseTab
		) as Node;
	}
}
