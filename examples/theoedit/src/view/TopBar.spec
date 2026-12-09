#! Package theoedit:view
#! Top bar frame displaying the active file name and status hint.

## Pure status header binding [title] and [status] emitters.
Class of Frame is TopBar{
	replace [String] is namespace: ['theoedit', 'view'];

	merge [[String]] is using: [
		['base', 'theo', [Frame, Widget, Panel, Row, Spacer, TextLine]],
		['base', 'signal', TextEmitter]
	];

	TextEmitter is title: ();
	TextEmitter is status: ();

	## Builds the top bar panel.
	##
	## @return: Root [Widget].
	replace Function of Widget is ui(){
		Panel(
			border: true,
			padX: 1,
			padY: 0,
			child: Row(
				children: Array([
					TextLine(
						value: title,
						color: activeTheme:titleColor,
						bold: true
					),
					Spacer(weight: 1.0),
					TextLine(
						value: status,
						color: activeTheme:mutedColor
					)
				])
			)
		);
	}
}
