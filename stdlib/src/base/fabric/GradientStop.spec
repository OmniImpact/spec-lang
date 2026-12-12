#! Package base:fabric
#! Color stop entry for multi-band [GradientFill] ramps.

## A single stop ([offset] in `[0, 1]`, [color]) on a gradient ramp.
Class is GradientStop{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', Color]
	];

	Float is offset: 0.0;
	Color is color: ();

	## Initializes a [GradientStop] at [offset] (clamped to `[0, 1]`) with [color].
	replace Function is init(Float is offset: 0.0, Color is color: ()){
		:offset: Color:clamp01(v: offset);
		:color: color;
	}
}
