#! Package base:suit
#! Semantic accessibility roles exposed by [IAccessible:accessibleRole].

Enum is AccessibleRole{
	replace [String] is namespace: ['base', 'suit'];

	NONE,
	CONTAINER,
	LABEL,
	BUTTON,
	CHECKBOX,
	RADIO,
	SLIDER,
	TEXT_INPUT,
	TEXT_AREA,
	NUMBER_INPUT,
	DROPDOWN,
	TAB_BAR,
	PROGRESS_BAR,
	MENU_BAR,
	DIALOG,
	LIST,
	TREE,
	SCROLL_AREA
}
