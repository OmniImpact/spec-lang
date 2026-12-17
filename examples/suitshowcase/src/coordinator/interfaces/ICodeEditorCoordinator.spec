#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [CodeEditorPage].

Interface is ICodeEditorCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'fabric', FillStyle]
	];

	## Returns the reactive editor document text emitter.
	Function of TextEmitter is docText();

	## Returns the reactive syntax language emitter.
	Function of TextEmitter is language();

	## Returns the reactive line-wrap emitter.
	Function of BoolEmitter is wrap();

	## Returns the reactive horizontal-scroll emitter (inverse of wrap).
	Function of BoolEmitter is horizontalScroll();

	## Returns the reactive line-numbers visibility emitter.
	Function of BoolEmitter is lineNumbers();

	## Returns the reactive monospace font emitter.
	Function of BoolEmitter is monospace();

	## Returns the reactive background visibility emitter.
	Function of BoolEmitter is showBackground();

	## Returns the reactive cursor status text emitter.
	Function of TextEmitter is cursorStatus();

	## Returns the available syntax highlighting language names.
	Function of Array of String is languages();

	## Returns the gutter line background [FillStyle] for demo lines.
	Function of FillStyle is demoGutterFill();

	## Updates line-wrap and horizontal scroll state.
	Function is setWrap(Boolean is next);

	## Updates line-number visibility.
	Function is setLineNumbers(Boolean is next);

	## Updates monospace font mode.
	Function is setMonospace(Boolean is next);

	## Updates editor background visibility.
	Function is setShowBackground(Boolean is next);

	## Selects syntax language by dropdown index [idx].
	Function is selectLanguage(Int is idx);
}
