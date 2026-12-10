#! Package base:suit
#! Standard pointer hit-testing, input event dispatch, and cursor contract implemented by [Node] and all Suit widgets.

Interface is IInteractive{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent]
	];

	## Returns `true` when ([x], [y]) hits this element or a visible descendant.
	Function of Boolean is hitTest(Int is x, Int is y);

	## Routes a unified [InputEvent]; returns `true` when consumed.
	Function of Boolean is onEvent(InputEvent is ev);

	## Routes an [InputEvent] to active floating overlays before normal children; returns `true` when consumed.
	Function of Boolean is onOverlayEvent(InputEvent is ev);

	## Returns the native cursor shape id at ([x], [y]) (`0` = default).
	Function of Int is cursorAt(Int is x, Int is y);

	## Returns `true` when this element accepts user interaction.
	Function of Boolean is isEnabled();

	## Enables or disables user interaction on this element.
	Function is setEnabled(Boolean is next);

	## Returns `true` when pointer hits pass through this element.
	Function of Boolean is isPointerTransparent();

	## Updates pointer transparency for hit-testing and click routing.
	Function is setPointerTransparent(Boolean is next);
}
