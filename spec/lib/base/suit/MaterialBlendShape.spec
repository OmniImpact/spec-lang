#! Package base:suit
#! Spatial blend distribution when blending a [Material] into its anchor material.

Enum is MaterialBlendShape{
	replace [String] is namespace: ['base', 'suit'];

	UNIFORM,
	LINEAR,
	RADIAL
}
