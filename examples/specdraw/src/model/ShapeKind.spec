#! Package specdraw:model
#! Geometric shape kind enum for vector primitives.

## Supported primitive shape types on a [DrawLayer].
Enum is ShapeKind{
	replace [String] is namespace: ['specdraw', 'model'];

	RECTANGLE,
	CIRCLE,
	POLYGON,
	CURVE,
	IMAGE,
	TEXT,
	TEXT_BOX
}
