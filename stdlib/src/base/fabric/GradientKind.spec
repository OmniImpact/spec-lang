#! Package base:fabric
#! Gradient geometry mode enum for [GradientFill] (`LINEAR`, `RADIAL`, `CONICAL`).

## Supported gradient coordinate modes.
Enum is GradientKind{
	replace [String] is namespace: ['base', 'fabric'];

	LINEAR,
	RADIAL,
	CONICAL
}
