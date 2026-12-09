#! Package theoedit:view
#! Dynamic message/prompt panel shown between the editor and bottom action bar.

## Pure prompt banner binding [messageText] and Save / Discard / Cancel callbacks.
Class of Frame is MessagePanel{
	replace [String] is namespace: ['theoedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['base', 'theo', [Frame, Widget, FocusTarget, KeyEvent, Panel, Row, Spacer, TextLine, Button]],
		['theoedit', 'util', EditorStrings]
	];

	TextEmitter is messageText: ();
	FocusTarget is saveFocus: ();
	FocusTarget is discardFocus: ();
	FocusTarget is cancelFocus: ();
	Function() is onSave: local Function(){};
	Function() is onDiscard: local Function(){};
	Function() is onCancel: local Function(){};

	## Cancels the active prompt when `Esc` is pressed on any prompt button.
	##
	## @param event: Incoming [KeyEvent].
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		if { (saveFocus:focused || discardFocus:focused || cancelFocus:focused) && event:isEsc() } then {
			onCancel();
			return true;
		}
		false;
	}

	## Builds the message/prompt banner panel.
	##
	## @return: Root [Widget].
	replace Function of Widget is ui(){
		Panel(
			border: true,
			padX: 1,
			padY: 0,
			child: Row(
				gap: 1,
				arrowFocus: true,
				children: Array([
					TextLine(
						value: messageText,
						color: activeTheme:titleColor,
						bold: true
					),
					Spacer(weight: 1.0),
					Button(
						label: EditorStrings:LABEL_SAVE,
						shortcutKey: EditorStrings:KEY_SAVE,
						focusTarget: saveFocus,
						onClick: onSave
					),
					Button(
						label: EditorStrings:LABEL_DISCARD,
						shortcutKey: EditorStrings:KEY_DISCARD,
						focusTarget: discardFocus,
						onClick: onDiscard
					),
					Button(
						label: EditorStrings:LABEL_CANCEL,
						shortcutKey: EditorStrings:KEY_CANCEL,
						focusTarget: cancelFocus,
						onClick: onCancel
					)
				])
			)
		);
	}
}
