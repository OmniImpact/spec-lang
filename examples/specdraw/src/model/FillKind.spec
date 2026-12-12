#! Package specdraw:model
#! Fill style mode enum for [DrawShape] (solid, linear gradient, radial gradient).

## Supported fill modes for vector shapes.
Enum is FillKind{
	replace [String] is namespace: ['specdraw', 'model'];

	SOLID,
	LINEAR_GRADIENT,
	RADIAL_GRADIENT,
	CONICAL_GRADIENT
}
