#! Package specdraw:model
#! Active canvas pointer-drag mode enum.

## Pointer drag interaction state on the SpecDraw canvas.
Enum is DragMode{
	replace [String] is namespace: ['specdraw', 'model'];

	NONE,
	CREATE_SHAPE,
	MOVE_SELECTION,
	RESIZE_SELECTION,
	PAN,
	NODE_DRAFT,
	EDIT_HANDLE,
	ROTATE,
	GRADIENT_HANDLE
}
