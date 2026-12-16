#! Package specwidgets:model
#! Handle kind for interactive canvas selection, move, and resize operations.

## Enumerates interactive drag handles on canvas items.
Enum is CanvasHandleKind{
	replace [String] is namespace: ['specwidgets', 'model'];

	NONE,
	MOVE,
	SURF_NW,
	SURF_NE,
	SURF_SE,
	SURF_SW,
	SURF_RADIUS,
	LINE_START,
	LINE_END,
	TEXT_SIZE
}
