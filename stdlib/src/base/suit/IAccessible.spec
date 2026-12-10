#! Package base:suit
#! Standard keyboard navigation and accessibility contract implemented by [Node] and all Suit widgets.

Interface is IAccessible{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', AccessibleRole]
	];

	## Returns `true` when this element can receive keyboard focus.
	Function of Boolean is canFocus();

	## Returns `true` when this element currently holds keyboard focus.
	Function of Boolean is isFocused();

	## Updates keyboard focus state to [next].
	Function is setFocused(Boolean is next);

	## Returns the semantic [AccessibleRole] of this element.
	Function of AccessibleRole is accessibleRole();

	## Returns a human-readable accessibility label for this element.
	Function of String is accessibleLabel();

	## Returns tooltip text at ([x], [y]), or `''` if none.
	Function of String is tooltipAt(Int is x, Int is y);

	## Returns this element's own tooltip text.
	Function of String is getTooltip();

	## Updates this element's tooltip text.
	Function is setTooltip(String is text);

	## Returns keyboard tab-order priority (higher values come first).
	Function of Int is getFocusPriority();

	## Updates keyboard tab-order priority.
	Function is setFocusPriority(Int is priority);
}
