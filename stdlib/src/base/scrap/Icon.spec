#! Package base:scrap
#! Theme- and material-tintable monochrome SVG icon widget backed by [Patch] and inline drawing helper.

Class of Node is Icon{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'suit', SuitCanvas],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'fabric', 'svg', [SvgAsset, SvgRenderer, SvgBitmap]],
		['base', 'suit', [EffectConfig, Material, MaterialBackground, MaterialEdge, MaterialLayer, MaterialBlendMode, Theme]],
		['base', 'suit', 'layout', [Node, Size, Constraints, Scale]],
		['base', 'scrap', Patch]
	];

	held Material is DEFAULT_TINT: (name: '__iconDefaultTint__');

	String is svg: '';
	SvgAsset is asset: ();
	Float is sizePt: 0.0;
	Material is tintMaterial: Icon:DEFAULT_TINT;
	Boolean is hasTintMaterial: false;
	Boolean is muted: false;
	Int is color: 0;
	local Patch is patch: ();

	local Function is bindPatchDrawer(SvgAsset is target){
		local SvgAsset is capAsset: target;
		patch:onDraw: local Function(DrawContext is ctx, Int is w, Int is h, Float is _sf){
			if { capAsset:isEmpty() || w <= 0 || h <= 0 } then { return; }
			local SvgBitmap is bmp: SvgRenderer:shared:rasterizeAsset(asset: capAsset, widthPx: w, heightPx: h);
			if { bmp:width <= 0 || bmp:height <= 0 || bmp:argbAddr == 0 } then { return; }
			local Int is dstPtr: ctx:canvas:pixelsAddr();
			if { dstPtr != 0 && bmp:width == w && bmp:height == h } then {
				Mem:copy(dst: dstPtr, src: bmp:argbAddr, bytes: w * h * 4);
			} else {
				ctx:blendArgbBuffer(x: 0, y: 0, w: bmp:width, h: bmp:height, argbAddr: bmp:argbAddr, opacity: 255);
			}
		};
	}

	## Updates [svg] and [asset] from a [String] or pre-parsed [SvgAsset].
	Function is setSvg(String | SvgAsset is next){
		match next when [
			String: { (String is s)
				if { s == svg } then { return; }
				asset: SvgAsset(svgSrc: s);
			},
			SvgAsset: { (SvgAsset is a)
				if { a:svgSrc == svg } then { return; }
				asset: a;
			}
		]
		svg: asset:svgSrc;
		bindPatchDrawer(target: asset);
		patch:markDirty();
	}

	replace Function is applyTheme(Theme is theme){
		activeTheme: theme;
		patch:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		activeScale: scale;
		layoutDirty: true;
		patch:setScale(scale: scale);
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
		patch: Patch(fadeIn: true, useTint: true, pointerTransparent: true);
		asset: SvgAsset:from(svg: svg);
		:svg: asset:svgSrc;
		bindPatchDrawer(target: asset);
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

	replace Function is onDispose(){
		patch:onDispose();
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
		return patch:stepAnimations(nowMs: nowMs);
	}

	## Paints this node onto [ctx] via its embedded async [Patch].
	replace Function is onPaint(DrawContext is ctx){
		if { asset:isEmpty() || bounds:width <= 0 || bounds:height <= 0 } then { return; }
		if { hasTintMaterial } then {
			local MaterialBackground is bg: tintMaterial:resolvedBackground();
			local Boolean is needsBuf: !bg:fill:isSolid() || (bg:blendMode != MaterialBlendMode:NONE && tintMaterial:hasAnchor());
			if { needsBuf } then {
				Icon:draw(
					ctx: ctx,
					svg: asset,
					x: bounds:x,
					y: bounds:y,
					w: bounds:width,
					h: bounds:height,
					tint: tintMaterial,
					opacity: 255
				);
				return;
			}
		}
		local Int is effColor: color;
		if { effColor == 0 } then {
			if { hasTintMaterial } then {
				effColor: tintMaterial:resolvedBackground():fill:baseColorA():toArgb();
			} else if { muted } then {
				effColor: activeTheme:foreground:edge:color:toArgb();
			} else {
				effColor: activeTheme:foreground:background:fill:baseColorA():toArgb();
			}
		}
		patch:bounds: bounds;
		patch:useTint: true;
		patch:tintColor: effColor;
		patch:paint(ctx: ctx);
	}
}
