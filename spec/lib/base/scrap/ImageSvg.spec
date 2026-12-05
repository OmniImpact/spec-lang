#! Package base:scrap
#! Point-sized SVG image widget backed by [SvgRenderer] with optional [Material] tinting.

Class of Node is ImageSvg{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Mem()],
		['base', 'suit', SuitCanvas],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'fabric', 'svg', [SvgRenderer, SvgBitmap, SvgFadeTracker]],
		['base', 'suit', [EffectConfig, Material, MaterialBackground, MaterialEdge, MaterialLayer, MaterialBlendMode]],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	held Material is DEFAULT_TINT: Material(name: '__imageSvgDefaultTint__');

	String is svg: '';
	Float is widthPt: 0.0;
	Float is heightPt: 0.0;
	Material is tintMaterial: ImageSvg:DEFAULT_TINT;
	Boolean is hasTintMaterial: false;
	Boolean is useTint: false;
	local SvgFadeTracker is svgFade: SvgFadeTracker();

	## Initializes a new [ImageSvg] instance with [svg], [widthPt], [heightPt], [tintMaterial], ....
	replace Function is init(
		String is svg: '',
		Float is widthPt: 0.0,
		Float is heightPt: 0.0,
		Material is tintMaterial: ImageSvg:DEFAULT_TINT,
		Boolean is useTint: false,
		String is tooltip: ''
	){
		:svg: svg;
		:widthPt: widthPt;
		:heightPt: heightPt;
		local Int is tintAddr: Mem:objToAddr(obj: tintMaterial);
		:tintMaterial: if({ tintAddr != 0 }, { tintMaterial }, { ImageSvg:DEFAULT_TINT });
		:hasTintMaterial: tintAddr != 0 && tintAddr != Mem:objToAddr(obj: ImageSvg:DEFAULT_TINT);
		:useTint: useTint;
		:tooltip: tooltip;
		:pointerTransparent: true;
	}

	## Inline helper that draws [svg] either untinted or tinted by [tint] when [useTint] is `true`.
	held Function is draw(
		DrawContext is ctx,
		String is svg,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Material is tint: ImageSvg:DEFAULT_TINT,
		Boolean is hasTint: false,
		Boolean is useTint: false,
		EffectConfig is effect: EffectConfig(),
		Int is opacity: 255
	){
		Conditional:if({ svg == '' || w <= 0 || h <= 0 || opacity <= 0 }, { return; });
		local SvgBitmap is bmpCheck: SvgRenderer:shared:tryGetBitmap(svgSrc: svg, widthPx: w, heightPx: h);
		Conditional:if({ bmpCheck:width <= 0 || bmpCheck:height <= 0 }, { return; });
		local Boolean is explicitTint: hasTint || (Mem:objToAddr(obj: tint) != Mem:objToAddr(obj: ImageSvg:DEFAULT_TINT));
		local Boolean is doTint: useTint || explicitTint;
		Conditional:if({ doTint }, {
			local MaterialBackground is bg: tint:resolvedBackground();
			local Boolean is needsBuf: explicitTint && (!bg:fill:isSolid() || (bg:blendMode != MaterialBlendMode:NONE && tint:hasAnchor()));
			Conditional:if({ needsBuf }, {
				local SvgBitmap is bmp: bmpCheck;
				local SuitCanvas is tintCanvas: SuitCanvas(width: w, height: h);
				tintCanvas:clear(color: 0);
				local DrawContext is tCtx: DrawContext(canvas: tintCanvas);
				local Material is fillMat: Material(
					name: 'imageSvgTintFill',
					background: bg,
					edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0),
					layer: MaterialLayer()
				);
				Conditional:if({ tint:hasAnchor() }, { fillMat:setAnchor(anchor: tint:anchorMaterial()); });
				fillMat:render(ctx: tCtx, x: 0, y: 0, w: w, h: h, scaleFactor: 1.0, effect: effect, useCache: false);
				ctx:blendTintedArgbBufferFromBuffer(x: x, y: y, w: bmp:width, h: bmp:height, argbAddr: bmp:argbAddr, tintAddr: tintCanvas:pixelsAddr());
				tintCanvas:dispose();
			}, {
				local Color is c: effect:applyToColor(c: bg:fill:baseColorA());
				SvgRenderer:shared:draw(
					ctx: ctx,
					svgSrc: svg,
					x: x,
					y: y,
					widthPx: w,
					heightPx: h,
					tintColor: c:toArgb(),
					useTint: true,
					opacity: opacity
				);
			});
		}, {
			SvgRenderer:shared:draw(
				ctx: ctx,
				svgSrc: svg,
				x: x,
				y: y,
				widthPx: w,
				heightPx: h,
				useTint: false,
				opacity: opacity
			);
		});
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is defPt: :activeTheme:sizes:baseTextPt * 1.6;
		local Int is w: :px(pt: if({ :widthPt > 0.0 }, { :widthPt }, { defPt }) * uiSf);
		local Int is h: :px(pt: if({ :heightPt > 0.0 }, { :heightPt }, { defPt }) * uiSf);
		if({ w < 8 }, { w: 8; });
		if({ h < 8 }, { h: 8; });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		return :svgFade:isAnimating(nowMs: nowMs);
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Int is opacity: :svgFade:resolveOpacity(svg: :svg, w: :bounds:width, h: :bounds:height);
		if({ opacity <= 0 }, { return; });
		local Boolean is doTint: :useTint || :hasTintMaterial;
		if({ doTint }, {
			local Material is mat: if({ :hasTintMaterial }, { :tintMaterial }, { :activeTheme:foreground });
			ImageSvg:draw(
				ctx: ctx,
				svg: :svg,
				x: :bounds:x,
				y: :bounds:y,
				w: :bounds:width,
				h: :bounds:height,
				tint: mat,
				hasTint: :hasTintMaterial,
				useTint: true,
				opacity: opacity
			);
		}, {
			SvgRenderer:shared:draw(
				ctx: ctx,
				svgSrc: :svg,
				x: :bounds:x,
				y: :bounds:y,
				widthPx: :bounds:width,
				heightPx: :bounds:height,
				useTint: false,
				opacity: opacity
			);
		});
	}
}
