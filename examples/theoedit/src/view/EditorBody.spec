#! Package theoedit:view
#! Main scrollable text-editing pane for the Theo simple text editor.

## Pure scrollable [CodeTextArea] wrapper binding [content], [currentPath], and [onChange].
Class of Frame is EditorBody{
	replace [String] is namespace: ['theoedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['base', 'theo', [Frame, Widget, FocusTarget, Panel, CodeTextArea]]
	];

	TextEmitter is content: ();
	TextEmitter is currentPath: ();
	FocusTarget is focusTarget: ();
	Function(String) is onChange: local Function(String is nextText){};

	## Builds the scrollable editor body panel.
	##
	## @return: Root [Widget].
	replace Function of Widget is ui(){
		Panel(
			border: true,
			padding: 0,
			scrollable: true,
			child: CodeTextArea(
				value: content,
				filePath: currentPath,
				focusTarget: focusTarget,
				onChange: onChange
			)
		);
	}
}
