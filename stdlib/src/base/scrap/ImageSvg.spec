#! Package base:scrap
#! Point-sized SVG image widget backed by [SvgRenderer] with optional [Material] tinting.

Class of Node is ImageSvg{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'suit', SuitCanvas],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'fabric', 'svg', [SvgAsset, SvgRenderer, SvgBitmap, SvgFadeTracker]],
		['base', 'suit', [EffectConfig, Material, MaterialBackground, MaterialEdge, MaterialLayer, MaterialBlendMode]],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	held Material is DEFAULT_TINT: (name: '__imageSvgDefaultTint__');

	String is svg: '';
	SvgAsset is asset: ();
	Float is widthPt: 0.0;
	Float is heightPt: 0.0;
	Material is tintMaterial: ImageSvg:DEFAULT_TINT;
	Boolean is hasTintMaterial: false;
	Boolean is useTint: false;
	local SvgFadeTracker is svgFade: ();

	## Updates [svg] and [asset] from a [String] or pre-parsed [SvgAsset].
	Function is setSvg(String | SvgAsset is next){
		asset: SvgAsset:from(svg: next);
		svg: asset:svgSrc;
	}

	## Initializes a new [ImageSvg] instance with [svg], [widthPt], [heightPt], [tintMaterial], ....
	replace Function is init(
		String | SvgAsset is svg: '',
		Float is widthPt: 0.0,
		Float is heightPt: 0.0,
		Material is tintMaterial: ImageSvg:DEFAULT_TINT,
		Boolean is useTint: false,
		String is tooltip: ''
	){
		setSvg(next: svg);
		:widthPt: widthPt;
		:heightPt: heightPt;
		local Int is tintAddr: Mem:objToAddr(obj: tintMaterial);
		:tintMaterial: if({ tintAddr != 0 }, { tintMaterial }, { ImageSvg:DEFAULT_TINT });
		hasTintMaterial: tintAddr != 0 && tintAddr != Mem:objToAddr(obj: ImageSvg:DEFAULT_TINT);
		:useTint: useTint;
		:tooltip: tooltip;
		pointerTransparent: true;
	}

	## Inline helper that draws [svg] either untinted or tinted by [tint] when [useTint] is `true`.
	held Function is draw(
		DrawContext is ctx,
		String | SvgAsset is svg,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Material is tint: ImageSvg:DEFAULT_TINT,
		Boolean is hasTint: false,
		Boolean is useTint: false,
		EffectConfig is effect: (),
		Int is opacity: 255
	){
		local SvgAsset is resolved: SvgAsset:from(svg: svg);
		Conditional:if({ resolved:isEmpty() || w <= 0 || h <= 0 || opacity <= 0 }, { return; });
		local SvgBitmap is bmpCheck: SvgRenderer:shared:tryGetAssetBitmap(asset: resolved, widthPx: w, heightPx: h);
		Conditional:if({ bmpCheck:width <= 0 || bmpCheck:height <= 0 }, { return; });
		local Boolean is explicitTint: hasTint || (Mem:objToAddr(obj: tint) != Mem:objToAddr(obj: ImageSvg:DEFAULT_TINT));
		local Boolean is doTint: useTint || explicitTint;
		Conditional:if({ doTint }, {
			local MaterialBackground is bg: tint:resolvedBackground();
			local Boolean is needsBuf: explicitTint && (!bg:fill:isSolid() || (bg:blendMode != MaterialBlendMode:NONE && tint:hasAnchor()));
			Conditional:if({ needsBuf }, {
				local SvgBitmap is bmp: bmpCheck;
				local SuitCanvas is tintCanvas: (width: w, height: h);
				tintCanvas:clear(color: 0);
				local DrawContext is tCtx: (canvas: tintCanvas);
				local Material is fillMat: (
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
				SvgRenderer:shared:drawAsset(
					ctx: ctx,
					asset: resolved,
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
			SvgRenderer:shared:drawAsset(
				ctx: ctx,
				asset: resolved,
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
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is defPt: activeTheme:sizes:baseTextPt * 1.6;
		local Int is w: px(pt: if({ widthPt > 0.0 }, { widthPt }, { defPt }) * uiSf);
		local Int is h: px(pt: if({ heightPt > 0.0 }, { heightPt }, { defPt }) * uiSf);
		if { w < 8 } then { w: 8; }
		if { h < 8 } then { h: 8; }
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		return svgFade:isAnimating(nowMs: nowMs);
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Int is opacity: svgFade:resolveAssetOpacity(asset: asset, w: bounds:width, h: bounds:height);
		if { opacity <= 0 } then { return; }
		local Boolean is doTint: useTint || hasTintMaterial;
		if { doTint } then {
			local Material is mat: if({ hasTintMaterial }, { tintMaterial }, { activeTheme:foreground });
			ImageSvg:draw(
				ctx: ctx,
				svg: asset,
				x: bounds:x,
				y: bounds:y,
				w: bounds:width,
				h: bounds:height,
				tint: mat,
				hasTint: hasTintMaterial,
				useTint: true,
				opacity: opacity
			);
		} else {
			SvgRenderer:shared:drawAsset(
				ctx: ctx,
				asset: asset,
				x: bounds:x,
				y: bounds:y,
				widthPx: bounds:width,
				heightPx: bounds:height,
				useTint: false,
				opacity: opacity
			);
		}
	}
}
