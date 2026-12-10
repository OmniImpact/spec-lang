#! Package base:suit
#! Standard visibility capability contract implemented by [Node] and all Suit widgets.

Interface is IVisible{
	replace [String] is namespace: ['base', 'suit'];

	## Returns `true` when this element is currently visible.
	Function of Boolean is isVisible();

	## Updates visibility to [next] and invalidates layout when changed.
	Function is setVisible(Boolean is next);
}
