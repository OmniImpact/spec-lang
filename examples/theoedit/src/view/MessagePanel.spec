#! Package theoedit:view
#! Dynamic message/prompt panel shown between the editor and bottom action bar.

## Pure prompt banner binding [messageText], reactive [visible], and Save / Discard / Cancel callbacks.
Class of Frame is MessagePanel{
	replace [String] is namespace: ['theoedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'theo', [Frame, Widget, TheoBind, FocusTarget, KeyEvent, Panel, Row, Spacer, TextLine, Button]],
		['theoedit', 'util', EditorStrings]
	];

	TextEmitter is messageText: ();
	FocusTarget is saveFocus: ();
	FocusTarget is discardFocus: ();
	FocusTarget is cancelFocus: ();
	Function() is onSave: {};
	Function() is onDiscard: {};
	Function() is onCancel: {};
	Function of Boolean(Boolean) is onKeyIntent: local Function of Boolean(Boolean is isEsc){ false };

	## Initializes the message panel with reactive [visible] and action callbacks.
	replace Function is init(
		TextEmitter is messageText: (),
		FocusTarget is saveFocus: (),
		FocusTarget is discardFocus: (),
		FocusTarget is cancelFocus: (),
		Function() is onSave: {},
		Function() is onDiscard: {},
		Function() is onCancel: {},
		Function of Boolean(Boolean) is onKeyIntent: local Function of Boolean(Boolean is isEsc){ false },
		Boolean | BoolEmitter is visible: true
	){
		:messageText: messageText;
		:saveFocus: saveFocus;
		:discardFocus: discardFocus;
		:cancelFocus: cancelFocus;
		:onSave: onSave;
		:onDiscard: onDiscard;
		:onCancel: onCancel;
		:onKeyIntent: onKeyIntent;
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
	}

	## Routes key events to [onKeyIntent].
	replace Function of Boolean is onKey(KeyEvent is event){
		onKeyIntent(event:isEsc());
	}

	## Builds the message/prompt banner panel.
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
