#! Package base:scrap
#! Theme- and material-tintable monochrome SVG icon widget and inline drawing helper.

Class of Node is Icon{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'suit', SuitCanvas],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'fabric', 'svg', [SvgAsset, SvgRenderer, SvgBitmap, SvgFadeTracker]],
		['base', 'suit', [EffectConfig, Material, MaterialBackground, MaterialEdge, MaterialLayer, MaterialBlendMode]],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	held Material is DEFAULT_TINT: (name: '__iconDefaultTint__');

	String is svg: '';
	SvgAsset is asset: ();
	Float is sizePt: 0.0;
	Material is tintMaterial: Icon:DEFAULT_TINT;
	Boolean is hasTintMaterial: false;
	Boolean is muted: false;
	Int is color: 0;
	local SvgFadeTracker is svgFade: ();

	## Updates [svg] and [asset] from a [String] or pre-parsed [SvgAsset].
	Function is setSvg(String | SvgAsset is next){
		asset: SvgAsset:from(svg: next);
		svg: asset:svgSrc;
	}

	## Initializes a new [Icon] instance with [svg], [sizePt], [tintMaterial], [muted], ....
	replace Function is init(
		String | SvgAsset is svg: '',
		Float is sizePt: 0.0,
		Material is tintMaterial: Icon:DEFAULT_TINT,
		Boolean is muted: false,
		Int is color: 0,
		String is tooltip: ''
	){
		setSvg(next: svg);
		:sizePt: sizePt;
		local Int is tintAddr: Mem:objToAddr(obj: tintMaterial);
		:tintMaterial: if({ tintAddr != 0 }, { tintMaterial }, { Icon:DEFAULT_TINT });
		hasTintMaterial: tintAddr != 0 && tintAddr != Mem:objToAddr(obj: Icon:DEFAULT_TINT);
		:muted: muted;
		:color: color;
		:tooltip: tooltip;
		pointerTransparent: true;
	}

	## Inline helper that draws [svg] tinted by [tint] (with optional [effect]) into ([x], [y], [w], [h]).
	held Function is draw(
		DrawContext is ctx,
		String | SvgAsset is svg,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Material is tint,
		EffectConfig is effect: (),
		Int is opacity: 255
	){
		local SvgAsset is resolved: SvgAsset:from(svg: svg);
		Conditional:if({ resolved:isEmpty() || w <= 0 || h <= 0 || opacity <= 0 }, { return; });
		local SvgBitmap is bmpCheck: SvgRenderer:shared:tryGetAssetBitmap(asset: resolved, widthPx: w, heightPx: h);
		Conditional:if({ bmpCheck:width <= 0 || bmpCheck:height <= 0 }, { return; });
		local MaterialBackground is bg: tint:resolvedBackground();
		local Boolean is needsBuf: !bg:fill:isSolid() || (bg:blendMode != MaterialBlendMode:NONE && tint:hasAnchor());
		Conditional:if({ needsBuf }, {
			local SvgBitmap is bmp: bmpCheck;
			local SuitCanvas is tintCanvas: (width: w, height: h);
			tintCanvas:clear(color: 0);
			local DrawContext is tCtx: (canvas: tintCanvas);
			local Material is fillMat: (
				name: 'iconTintFill',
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
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is pt: if({ sizePt > 0.0 }, { sizePt }, { activeTheme:sizes:baseTextPt * 1.2 });
		local Int is s: px(pt: pt * uiSf);
		if { s < 8 } then { s: 8; }
		return Size(width: c:clampW(w: s), height: c:clampH(h: s));
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		return svgFade:isAnimating(nowMs: nowMs);
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Int is opacity: svgFade:resolveAssetOpacity(asset: asset, w: bounds:width, h: bounds:height);
		if { opacity <= 0 } then { return; }
		if { color != 0 } then {
			SvgRenderer:shared:drawAsset(
				ctx: ctx,
				asset: asset,
				x: bounds:x,
				y: bounds:y,
				widthPx: bounds:width,
				heightPx: bounds:height,
				tintColor: color,
				useTint: true,
				opacity: opacity
			);
			return;
		}
		if { hasTintMaterial } then {
			Icon:draw(
				ctx: ctx,
				svg: asset,
				x: bounds:x,
				y: bounds:y,
				w: bounds:width,
				h: bounds:height,
				tint: tintMaterial,
				opacity: opacity
			);
			return;
		}
		local Int is effColor: if({ muted }, {
			activeTheme:foreground:edge:color:toArgb()
		}, {
			activeTheme:foreground:background:fill:baseColorA():toArgb()
		});
		SvgRenderer:shared:drawAsset(
			ctx: ctx,
			asset: asset,
			x: bounds:x,
			y: bounds:y,
			widthPx: bounds:width,
			heightPx: bounds:height,
			tintColor: effColor,
			useTint: true,
			opacity: opacity
		);
	}
}
