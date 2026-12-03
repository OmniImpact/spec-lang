#! Package base:suit
#! Typographic role configuration whose font size is a percentage transform of [ThemeSizes:baseTextPt].
#! By default, anchors to `theme:foreground` (reflecting only its color); enabling [customFill] allows
#! a custom RGBA [color], and enabling [customMaterial] supplies a full [Material].

Class is TextStyleSpec{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [ThemeSizes, Material, MaterialBackground, MaterialEdge, MaterialLayer]]
	];

	String is name: 'Body';
	Float is sizePercent: 100.0;
	Boolean is bold: false;
	Boolean is italic: false;
	Boolean is mono: false;
	Boolean is customFill: false;
	Boolean is customMaterial: false;
	Color is color: Color(r: 28, g: 28, b: 28, a: 255);
	Material is material: Material(name: 'textStyle');

	## Initializes a new [TextStyleSpec] instance with [name], [sizePercent], [bold], [italic], ....
	replace Function is init(
		String is name: 'Body',
		Float is sizePercent: 100.0,
		Boolean is bold: false,
		Boolean is italic: false,
		Boolean is mono: false,
		Boolean is customFill: false,
		Boolean is customMaterial: false,
		Color is color: Color(r: 28, g: 28, b: 28, a: 255),
		Material is material: Material(name: 'textStyle')
	){
		:name: name;
		:sizePercent: sizePercent;
		:bold: bold;
		:italic: italic;
		:mono: mono;
		:customFill: customFill;
		:customMaterial: customMaterial;
		:color: color;
		:material: material;
	}

	## Returns the point size scaled by [sizePercent] relative to [baseTextPt].
	Function of Float is resolvedPt(Float is baseTextPt){
		return baseTextPt * (:sizePercent / 100.0);
	}

	## Converts the scaled point size to physical pixels using [sizes] and [windowScale].
	Function of Int is resolvedPx(ThemeSizes is sizes, Float is windowScale: 1.0){
		local Int is ph: sizes:px(pt: :resolvedPt(baseTextPt: sizes:baseTextPt), windowScale: windowScale);
		return if({ ph < 8 }, { 8 }, { ph });
	}

	## Returns the effective ARGB text color from [foreground] (default), [color] ([customFill]), or [material] ([customMaterial]).
	Function of Int is resolvedArgb(Material is foreground: Material()){
		if({ !:customFill }, {
			if({ foreground:name != '' }, {
				return foreground:resolvedBackground():fill:baseColorA():toArgb();
			});
			return :color:toArgb();
		});
		if({ :customMaterial }, {
			local MaterialBackground is bg: :material:resolvedBackground();
			local Color is c: bg:fill:baseColorA();
			if({ bg:opacity < 1.0 }, {
				local Int is a: ((c:alpha() as Float) * bg:opacity) as Int;
				if({ a < 0 }, { a: 0; });
				if({ a > 255 }, { a: 255; });
				return Color(r: c:red(), g: c:green(), b: c:blue(), a: a):toArgb();
			});
			return c:toArgb();
		});
		return :color:toArgb();
	}

	local Function of Int is signedPx(Float is pt, ThemeSizes is sizes, Float is windowScale){
		local Float is v: pt * sizes:uiScaleFactor * windowScale;
		if({ v >= 0.0 }, { return (v + 0.5) as Int; });
		return (v - 0.5) as Int;
	}

	## Draws [text] at ([x], [y]) using [foreground] color (default), custom [color], or full [material].
	Function is draw(
		DrawContext is ctx,
		Int is x,
		Int is y,
		String is text,
		ThemeSizes is sizes,
		Float is windowScale: 1.0,
		Material is foreground: Material()
	){
		local Int is ph: :resolvedPx(sizes: sizes, windowScale: windowScale);
		local Int is fgArgb: :resolvedArgb(foreground: foreground);
		if({ !:customFill || !:customMaterial }, {
			ctx:drawText(x: x, y: y, text: text, color: fgArgb, pixelHeight: ph, bold: :bold, italic: :italic, mono: :mono);
			return;
		});

		local MaterialEdge is ed: :material:resolvedEdge();
		local MaterialLayer is lay: :material:resolvedLayer();
		local Int is outPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is p: sizes:px(pt: ed:thicknessPt, windowScale: windowScale);
			if({ p < 1 }, { 1 }, { p })
		}, { 0 });
		local Int is outCol: ed:color:toArgb();
		local Int is shOx: :signedPx(pt: lay:shadowOffsetXPt, sizes: sizes, windowScale: windowScale);
		local Int is shOy: :signedPx(pt: lay:shadowOffsetYPt, sizes: sizes, windowScale: windowScale);
		local Int is shBlur: sizes:px(pt: lay:shadowBlurPt, windowScale: windowScale);
		local Int is shCol: lay:shadowColor:toArgb();

		if({ lay:glowBlurPt > 0.0 && lay:glowColor:alpha() > 0 }, {
			local Int is gBlur: sizes:px(pt: lay:glowBlurPt, windowScale: windowScale);
			ctx:drawTextStyled(
				x: x, y: y, text: text, color: fgArgb, pixelHeight: ph,
				bold: :bold, italic: :italic, mono: :mono,
				shadowOffsetX: 0, shadowOffsetY: 0, shadowBlur: gBlur, shadowColor: lay:glowColor:toArgb()
			);
		});
		ctx:drawTextStyled(
			x: x, y: y, text: text, color: fgArgb, pixelHeight: ph,
			bold: :bold, italic: :italic, mono: :mono,
			outlinePx: outPx, outlineColor: outCol,
			shadowOffsetX: shOx, shadowOffsetY: shOy, shadowBlur: shBlur, shadowColor: shCol
		);
	}
}