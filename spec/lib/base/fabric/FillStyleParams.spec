#! Package base:fabric
#! Parameter bundle passed to [FillStyleProvider] factories when constructing [FillStyle] instances.

Class is FillStyleParams{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'fabric', GradientBounds]
	];

	GradientBounds is bounds: GradientBounds:INSCRIBE;
	Color is colorA: Color(r: 40, g: 44, b: 56);
	Color is colorB: Color(r: 90, g: 150, b: 235);
	Float is centerX: 0.5;
	Float is centerY: 0.5;
	Float is angleDeg: 0.0;
	Float is blendWidth: 0.5;
	Boolean is reflected: false;
	Float is smooth: 0.5;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [FillStyleParams] instance with [bounds], [colorA].
	replace Function is init(
		GradientBounds is bounds: GradientBounds:INSCRIBE,
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is centerX: 0.5,
		Float is centerY: 0.5,
		Float is angleDeg: 0.0,
		Float is blendWidth: 0.5,
		Boolean is reflected: false,
		Float is smooth: 0.5,
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:bounds: bounds;
		:colorA: colorA;
		:colorB: colorB;
		:centerX: centerX;
		:centerY: centerY;
		:angleDeg: angleDeg;
		:blendWidth: blendWidth;
		:reflected: reflected;
		:smooth: smooth;
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}
}
