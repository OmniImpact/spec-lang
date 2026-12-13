#! Package specdraw:model
#! Sum-type enum identifying a draggable gradient overlay handle on the canvas.

## Identifies which gradient handle is being dragged on a selected shape.
Enum is GradHandle{
	replace [String] is namespace: ['specdraw', 'model'];

	NONE,
	START_OR_CENTER,
	END_OR_RX,
	RADIAL_RY,
	STOP(Int is index)
}
