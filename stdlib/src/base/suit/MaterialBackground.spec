#! Package base:suit
#! Background texture, colors, and anchor-blending configuration for a [Material].

Class is MaterialBackground{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['base', 'suit', [MaterialBlendMode, MaterialBlendShape, Fill]]
	];

	FillStyle is fill: SolidFill(colorA: Color(r: 238, g: 238, b: 238, a: 255));
	MaterialBlendMode is blendMode: MaterialBlendMode:NONE;
	MaterialBlendShape is blendShape: MaterialBlendShape:UNIFORM;
	Float is opacity: 1.0;
	Float is endOpacity: 1.0;
	Float is angleDeg: 90.0;
	Float is smooth: 0.5;
	Boolean is inheritFill: false;

	## Initializes a new [MaterialBackground] instance with [fill].
	replace Function is init(
		FillStyle is fill: SolidFill(colorA: Color(r: 238, g: 238, b: 238, a: 255)),
		MaterialBlendMode is blendMode: MaterialBlendMode:NONE,
		MaterialBlendShape is blendShape: MaterialBlendShape:UNIFORM,
		Float is opacity: 1.0,
		Float is endOpacity: 1.0,
		Float is angleDeg: 90.0,
		Float is smooth: 0.5,
		Boolean is inheritFill: false
	){
		:fill: fill;
		:blendMode: blendMode;
		:blendShape: blendShape;
		:opacity: opacity;
		:endOpacity: endOpacity;
		:angleDeg: angleDeg;
		:smooth: smooth;
		:inheritFill: inheritFill;
	}

	## Creates a [MaterialBackground] from a self-describing [Fill].
	held Function of MaterialBackground is fromFill(
		Fill is fillDef,
		MaterialBlendMode is blendMode: MaterialBlendMode:NONE,
		MaterialBlendShape is blendShape: MaterialBlendShape:UNIFORM,
		Float is opacity: 1.0,
		Float is endOpacity: 1.0,
		Float is angleDeg: 90.0,
		Float is smooth: 0.5
	){
		return MaterialBackground(
			fill: fillDef:toFillStyle(),
			blendMode: blendMode,
			blendShape: blendShape,
			opacity: opacity,
			endOpacity: endOpacity,
			angleDeg: angleDeg,
			smooth: smooth
		);
	}
}
