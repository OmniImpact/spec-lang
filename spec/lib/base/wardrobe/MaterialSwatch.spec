#! Package base:wardrobe
#! Live preview swatch for a [Material], rendering either a material surface sample
#! or a "Lorem ipsum" typography sample when [textPreview] is enabled.

Class of Node is MaterialSwatch{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', [Material, TextStyleSpec]],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	Material is material: Material();
	Boolean is textPreview: false;
	Float is minWidthPt: 150.0;
	Float is minHeightPt: 110.0;

	## Initializes a new [MaterialSwatch] instance with [material].
	replace Function is init(
		Material is material: Material(),
		Boolean is textPreview: false,
		Float is minWidthPt: 150.0,
		Float is minHeightPt: 110.0
	){
		:material: material;
		:textPreview: textPreview;
		:minWidthPt: minWidthPt;
		:minHeightPt: minHeightPt;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is w: :px(pt: :minWidthPt * uiSf);
		local Int is h: :px(pt: :minHeightPt * uiSf);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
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

		local Int is pad: :px(pt: 12.0 * uiSf);
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is mutedCol: :activeTheme:foreground:edge:color:toArgb();
		ctx:drawText(
			x: :bounds:x + pad,
			y: :bounds:y + :px(pt: 8.0 * uiSf),
			text: 'Swatch: ' . :material:name,
			color: mutedCol,
			pixelHeight: if({ ph > 9 }, { ph - 1 }, { ph })
		);

		if({ :textPreview }, {
			local Int is sec: :material:resolvedEdge():color:toArgb();
			local Int is textY: :bounds:y + :px(pt: 30.0 * uiSf);
			local TextStyleSpec is hSp: TextStyleSpec(sizePercent: 140.0, bold: true, customFill: true, customMaterial: true, material: :material);
			local TextStyleSpec is bSp: TextStyleSpec(sizePercent: 100.0, customFill: true, customMaterial: true, material: :material);
			local Int is hPx: hSp:resolvedPx(sizes: :activeTheme:sizes, windowScale: :activeScale:factor);
			local Int is bPx: bSp:resolvedPx(sizes: :activeTheme:sizes, windowScale: :activeScale:factor);

			ctx:setClip(x: :bounds:x + 4, y: :bounds:y + 4, w: :bounds:width - 8, h: :bounds:height - 8);
			hSp:draw(ctx: ctx, x: :bounds:x + pad, y: textY, text: 'Lorem ipsum', sizes: :activeTheme:sizes, windowScale: :activeScale:factor);
			bSp:draw(ctx: ctx, x: :bounds:x + pad, y: textY + hPx + :px(pt: 6.0 * uiSf), text: 'dolor sit amet,', sizes: :activeTheme:sizes, windowScale: :activeScale:factor);
			ctx:drawText(
				x: :bounds:x + pad,
				y: textY + hPx + bPx + :px(pt: 12.0 * uiSf),
				text: 'consectetur elit.',
				color: sec,
				pixelHeight: if({ bPx > 9 }, { bPx - 1 }, { bPx })
			);
			ctx:clearClip();
			return;
		});

		local Int is availW: :bounds:width - (pad * 2);
		local Int is availH: :bounds:height - :px(pt: 38.0 * uiSf);
		local Int is sw: :px(pt: 120.0 * uiSf);
		local Int is sh: :px(pt: 78.0 * uiSf);
		if({ sw > availW }, { sw: availW; });
		if({ sh > availH }, { sh: availH; });
		if({ sw > 4 && sh > 4 }, {
			local Int is sx: :bounds:x + ((:bounds:width - sw) / 2);
			local Int is sy: :bounds:y + :px(pt: 28.0 * uiSf) + ((availH - sh) / 2);
			:material:render(ctx: ctx, x: sx, y: sy, w: sw, h: sh, scaleFactor: sf);
		});
	}
}