#! Package base:fabric
#! Gradient out-of-bounds spread mode enum for [GradientFill] (`PAD`, `REFLECT`, `REPEAT`).

## SVG-compatible spread behavior outside `[0, 1]`.
Enum is GradientSpread{
	replace [String] is namespace: ['base', 'fabric'];

	PAD,
	REFLECT,
	REPEAT
}
