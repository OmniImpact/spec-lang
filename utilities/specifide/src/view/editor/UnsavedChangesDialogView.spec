#! Package specifide:view:editor
#! Pure declarative confirmation dialog for unsaved editor changes.

## Modal dialog offering Save, Discard, and Cancel when closing dirty tabs/project or quitting.
Class of Dialog is UnsavedChangesDialogView{
	replace [String] is namespace: ['specifide', 'view', 'editor'];

	merge [[String]] is using: [
		['base', 'stitch', [Button, Dialog, Label]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node, Row]],
		['specifide', 'coordinator', 'interfaces', IEditorCoordinator]
	];

	## Initializes [UnsavedChangesDialogView] bound to [editorCoord].
	merge Function is init(IEditorCoordinator is editorCoord){
		local Node is body: Column(
			gapPt: 12.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Label(text: editorCoord:unsavedDialogMessage(), wrap: true) as Node,
				Row(
					gapPt: 8.0,
					flexFlags: Array([true, false, false, false]),
					children: Array([
						Label(text: '') as Node,
						Button(label: 'Cancel', onClick: editorCoord:cancelUnsavedDialog) as Node,
						Button(label: 'Discard', onClick: editorCoord:confirmDiscardAndContinue) as Node,
						Button(label: 'Save', onClick: editorCoord:confirmSaveAndContinue) as Node
					])
				) as Node
			])
		) as Node;
		(
			title: 'Unsaved Changes',
			open: editorCoord:unsavedDialogOpen(),
			widthPt: 400.0,
			heightPt: 150.0,
			hasContent: true,
			content: body,
			onClose: editorCoord:cancelUnsavedDialog
		);
	}
}
