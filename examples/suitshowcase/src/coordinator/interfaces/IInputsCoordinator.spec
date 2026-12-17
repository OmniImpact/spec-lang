#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [InputsView].

Interface is IInputsCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter]
	];

	## Returns the reactive inputs status text emitter.
	Function of TextEmitter is statusText();

	## Returns the reactive decorated text input value emitter.
	Function of TextEmitter is decoratedText();

	## Handles animation checkbox changes.
	Function is onAnimationsChanged(Boolean is next);

	## Handles compact checkbox changes.
	Function is onCompactChanged(Boolean is next);

	## Handles radio group selection changes.
	Function is onRadioSelected(Int is idx);

	## Handles auto-save switch changes.
	Function is onAutoSaveChanged(Boolean is next);

	## Handles verbose switch changes.
	Function is onVerboseChanged(Boolean is next);

	## Handles plain text input changes.
	Function is onTextInputChanged(String is next);

	## Handles decorated text input changes.
	Function is onDecoratedChanged(String is next);

	## Copies the decorated input text to the clipboard.
	Function is onCopyDecorated();

	## Pastes clipboard text into the decorated input.
	Function is onPasteDecorated();

	## Handles number input changes.
	Function is onNumberChanged(Float is next);

	## Handles multi-line text area changes.
	Function is onNotesChanged(String is _next);
}
