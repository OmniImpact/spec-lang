#! Package base:suit
#! Standard OS cursor shape identifiers for [SuitWindow], [SuitApp], and [Node:cursorAt].

Enum of Int is CursorKind{
	replace [String] is namespace: ['base', 'suit'];

	DEFAULT: 0,
	IBEAM: 1,
	HAND: 2,
	EW_RESIZE: 3,
	NS_RESIZE: 4,
	NWSE_RESIZE: 5,
	NESW_RESIZE: 6,
	CROSSHAIR: 7,
	MOVE: 8,
	WAIT: 9,
	NOT_ALLOWED: 10,
	HIDDEN: 11
}
