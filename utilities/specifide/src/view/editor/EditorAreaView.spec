#! Package specifide:view:editor
#! Pure CIMV [SuitView] rendering the tabbed [CodeEditorView], [UndoHistoryPopoverView], and [FindReplaceBarView].

## Central editor tab area driven by [IEditorCoordinator].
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

	## Initializes [EditorAreaView] with hoisted [editorCoord].
	replace Function is init(IEditorCoordinator is editorCoord){
		:editorCoord: editorCoord;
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

		return TabContainer(
			titlesEmitter: editorCoord:tabTitles(),
			selectedIndex: editorCoord:selectedTabIndex(),
			pages: Array([editorPane]),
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
