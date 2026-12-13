#! Package specdraw:model
#! Bounding-box resize/rotate handle positions around a selection.

## Selection bounding-box handle positions (`NW..W`, or `NONE`).
Enum is BoxHandle{
	replace [String] is namespace: ['specdraw', 'model'];

	NONE,
	NW,
	N,
	NE,
	E,
	SE,
	S,
	SW,
	W
}
