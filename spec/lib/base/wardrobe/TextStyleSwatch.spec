#! Package base:wardrobe
#! Live "Lorem ipsum" preview swatch for a [TextStyleSpec].

Class of Node is TextStyleSwatch{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', TextStyleSpec],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	TextStyleSpec is spec: TextStyleSpec();

	## Initializes a new [TextStyleSwatch] instance with [spec].
	replace Function is init(TextStyleSpec is spec: TextStyleSpec()){
		:spec: spec;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		return Size(width: c:clampW(w: :px(pt: 165.0 * uiSf)), height: c:clampH(h: :px(pt: 120.0 * uiSf)));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		:activeTheme:groove:render(
			ctx: ctx,
			x: :bounds:x,
			y: :bounds:y,
			w: :bounds:width,
			h: :bounds:height,
			scaleFactor: sf
		);

		local TextStyleSpec is sp: :spec;
		local Int is pad: :px(pt: 12.0 * uiSf);
		local Int is infoPh: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is mutedCol: :activeTheme:foreground:edge:color:toArgb();

		ctx:setClip(x: :bounds:x + 4, y: :bounds:y + 4, w: :bounds:width - 8, h: :bounds:height - 8);
		ctx:drawText(
			x: :bounds:x + pad,
			y: :bounds:y + :px(pt: 8.0 * uiSf),
			text: sp:name . ' (' . ((sp:sizePercent as Int) as String) . '%)',
			color: mutedCol,
			pixelHeight: if({ infoPh > 9 }, { infoPh - 1 }, { infoPh })
		);
		local Int is ph: sp:resolvedPx(sizes: :activeTheme:sizes, windowScale: :activeScale:factor);
		local Int is y0: :bounds:y + :px(pt: 32.0 * uiSf);
		sp:draw(ctx: ctx, x: :bounds:x + pad, y: y0, text: 'Lorem ipsum', sizes: :activeTheme:sizes, windowScale: :activeScale:factor, foreground: :activeTheme:foreground);
		sp:draw(ctx: ctx, x: :bounds:x + pad, y: y0 + ph + :px(pt: 6.0 * uiSf), text: 'dolor sit amet', sizes: :activeTheme:sizes, windowScale: :activeScale:factor, foreground: :activeTheme:foreground);
		ctx:clearClip();
	}
}