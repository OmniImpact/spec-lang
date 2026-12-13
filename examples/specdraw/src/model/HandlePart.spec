#! Package specdraw:model
#! Selected manipulate-tool handle part enum.

## Which control handle is being dragged in Manipulate mode.
Enum is HandlePart{
	replace [String] is namespace: ['specdraw', 'model'];

	ANCHOR,
	CTRL_IN,
	CTRL_OUT,
	CORNER_RADIUS
}
