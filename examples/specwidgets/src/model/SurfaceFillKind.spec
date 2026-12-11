#! Package specwidgets:model
#! Fill mode for a surface item.

## Enumerates supported surface fill styles.
Enum is SurfaceFillKind{
	replace [String] is namespace: ['specwidgets', 'model'];

	SOLID,
	LINEAR,
	RADIAL
}
