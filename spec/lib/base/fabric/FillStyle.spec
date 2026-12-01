#! Package base:fabric
#! Interface for composable fill styles (solid, gradients, procedural noise, and color effects).

Class is FillStyle{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'fabric', Color],
		['base', 'fabric', FillMode]
	];

	## Returns the [FillMode] discriminant for this fill style.
	Function of FillMode is fillMode();

	## Returns `true` when this fill is a uniform solid color.
	Function of Boolean is isSolid();

	## Returns `true` when this fill is a procedural texture that should be cached at window size.
	Function of Boolean is isScreenSpace();

	## Returns a compact string key uniquely identifying this fill's parameters for texture caching.
	Function of String is cacheKey();

	## Returns the primary color.
	Function of Color is baseColorA();

	## Returns the secondary color (may equal primary for solid fills).
	Function of Color is baseColorB();

	## Returns the brightness effect adjustment in [-1, 1].
	Function of Float is effectBrightness();

	## Returns the hue rotation effect in degrees.
	Function of Float is effectTintShiftDeg();

	## Returns the saturation shift effect in [-1, 1].
	Function of Float is effectSaturationShift();

	## Returns the smoothness factor in [0, 1] (0 = crisp/stepped, 0.5 = balanced, 1 = smooth).
	Function of Float is effectSmooth();

	## Applies this style's brightness, tint, and saturation effects to [c].
	Function of Color is applyEffects(Color is c);

	## Samples the fill at normalized coordinates ([u], [v]) in [0, 1] x [0, 1].
	Function of Color is sampleAt(Float is u, Float is v);

	## Samples the fill at local pixel coordinates ([lx], [ly]) within a ([w], [h]) box.
	Function of Color is sampleAtPx(Int is lx, Int is ly, Int is w, Int is h);

	## Returns a copy of this fill style with updated color-effect parameters.
	Function of FillStyle is withEffects(Float is brightness, Float is tintShiftDeg, Float is saturationShift);

	## Serializes this fill style to a JSON-compatible map.
	Function of Map of String to Any is toJsonMap();

	## Renders rows [yStart]..[yEnd) into [pixelsPtr] (stride [strideW]) for a rounded box
	## ([x], [y], [w], [h], corner radius [r]) clipped to ([cX0], [cY0], [cX1], [cY1]).
	Function is renderRows(
		Int is pixelsPtr, Int is strideW,
		Int is x, Int is y, Int is w, Int is h,
		Int is yStart, Int is yEnd,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is r
	);
}
