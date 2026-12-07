#! Package base:suit
#! Composable UI material combining [MaterialBackground], [MaterialEdge], [MaterialLayer], and an optional [anchor] Material.

Class is Material{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'suit', SuitCanvas],
		['base', 'fabric', [Color, FillStyle, StrokeStyle, DrawContext]],
		['base', 'suit', [MaterialBackground, MaterialEdge, MaterialLayer, MaterialBlendMode, MaterialBlendShape, EffectConfig, MaterialTexEntry]]
	];

	String is name: '';
	MaterialBackground is background: MaterialBackground();
	MaterialEdge is edge: MaterialEdge();
	MaterialLayer is layer: MaterialLayer();
	local [Material] is anchorSlot: [];
	local Array of MaterialTexEntry is texCache: Array();
	local Array of MaterialTexEntry is innerCache: Array();
	Int is texCacheHits: 0;
	Int is texCacheMisses: 0;

	## Initializes a new [Material] instance with [name], [background].
	replace Function is init(
		String is name: '',
		MaterialBackground is background: MaterialBackground(),
		MaterialEdge is edge: MaterialEdge(),
		MaterialLayer is layer: MaterialLayer()
	){
		:name: name;
		:background: background;
		:edge: edge;
		:layer: layer;
		anchorSlot: [];
		texCache: Array();
		innerCache: Array();
		texCacheHits: 0;
		texCacheMisses: 0;
	}

	## Attaches [anchor] as this material's inheritance/blending anchor.
	Function is setAnchor(Material is anchor){
		anchorSlot: [anchor];
	}

	## Clears the anchor reference.
	Function is clearAnchor(){
		anchorSlot: [];
	}

	## True when this material has a non-null anchor material.
	Function of Boolean is hasAnchor(){
		return anchorSlot:length() > 0;
	}

	## Returns the anchor [Material] (check [hasAnchor] first).
	Function of Material is anchorMaterial(){
		return anchorSlot:get(index: 0, default: :);
	}

	local Function of Boolean is visitedContains(Array of Int is visited, Int is addr){
		local Int is i: 0;
		while { i < visited:length() } {
			if { visited:get(index: i, default: 0) == addr } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Resolves [MaterialBackground] along the cycle-guarded anchor chain.
	Function of MaterialBackground is resolvedBackground(){
		local Array of Int is visited: Array();
		local Material is cur: :;
		while { cur:background:inheritFill && cur:hasAnchor() } {
			local Int is addr: Mem:objToAddr(obj: cur);
			if { visitedContains(visited: visited, addr: addr) } then {
				return cur:background;
			}
			visited:add(item: addr);
			cur: cur:anchorMaterial();
		}
		return cur:background;
	}

	## Resolves [MaterialEdge] along the cycle-guarded anchor chain.
	Function of MaterialEdge is resolvedEdge(){
		local Array of Int is visited: Array();
		local Material is cur: :;
		while { cur:edge:inheritFromAnchor && cur:hasAnchor() } {
			local Int is addr: Mem:objToAddr(obj: cur);
			if { visitedContains(visited: visited, addr: addr) } then {
				return cur:edge;
			}
			visited:add(item: addr);
			cur: cur:anchorMaterial();
		}
		return cur:edge;
	}

	## Resolves [MaterialLayer] along the cycle-guarded anchor chain.
	Function of MaterialLayer is resolvedLayer(){
		local Array of Int is visited: Array();
		local Material is cur: :;
		while { cur:layer:inheritFromAnchor && cur:hasAnchor() } {
			local Int is addr: Mem:objToAddr(obj: cur);
			if { visitedContains(visited: visited, addr: addr) } then {
				return cur:layer;
			}
			visited:add(item: addr);
			cur: cur:anchorMaterial();
		}
		return cur:layer;
	}

	local Function of Int is px(Float is pt, Float is scaleFactor){
		local Float is v: pt * scaleFactor;
		if { v <= 0.0 } then { return 0; }
		return (v + 0.5) as Int;
	}

	local Function of FillStyle is applyEffectToFill(FillStyle is f, EffectConfig is fx){
		if { fx:brightness == 0.0 && fx:saturationShift == 0.0 && fx:tintShiftDeg == 0.0 } then {
			return f;
		}
		return f:withEffects(
			brightness: f:effectBrightness() + fx:brightness,
			tintShiftDeg: f:effectTintShiftDeg() + fx:tintShiftDeg,
			saturationShift: f:effectSaturationShift() + fx:saturationShift
		);
	}

	local Function of Int is blendPixel(Int is dstPx, Int is srcPx, Float is factor, MaterialBlendMode is mode){
		local Float is t: if({ factor < 0.0 }, { 0.0 }, { if({ factor > 1.0 }, { 1.0 }, { factor }) });
		if { t <= 0.001 } then { return dstPx; }
		local Int is sr: (srcPx >> 16) & 255;
		local Int is sg: (srcPx >> 8) & 255;
		local Int is sb: srcPx & 255;
		local Int is dr: (dstPx >> 16) & 255;
		local Int is dg: (dstPx >> 8) & 255;
		local Int is db: dstPx & 255;
		local Int is mr: sr;
		local Int is mg: sg;
		local Int is mb: sb;
		if { mode == MaterialBlendMode:MULTIPLY } then {
			mr: (sr * dr) / 255;
			mg: (sg * dg) / 255;
			mb: (sb * db) / 255;
		} else {
			if { mode == MaterialBlendMode:SCREEN } then {
				mr: 255 - (((255 - sr) * (255 - dr)) / 255);
				mg: 255 - (((255 - sg) * (255 - dg)) / 255);
				mb: 255 - (((255 - sb) * (255 - db)) / 255);
			} else {
				if { mode == MaterialBlendMode:OVERLAY } then {
					mr: if({ dr < 128 }, { (2 * sr * dr) / 255 }, { 255 - ((2 * (255 - sr) * (255 - dr)) / 255) });
					mg: if({ dg < 128 }, { (2 * sg * dg) / 255 }, { 255 - ((2 * (255 - sg) * (255 - dg)) / 255) });
					mb: if({ db < 128 }, { (2 * sb * db) / 255 }, { 255 - ((2 * (255 - sb) * (255 - db)) / 255) });
				}
			}
		}
		local Int is da: (dstPx >> 24) & 255;
		local Int is or: ((dr as Float) + ((mr - dr) as Float) * t + 0.5) as Int;
		local Int is og: ((dg as Float) + ((mg - dg) as Float) * t + 0.5) as Int;
		local Int is ob: ((db as Float) + ((mb - db) as Float) * t + 0.5) as Int;
		return (da << 24) | ((or & 255) << 16) | ((og & 255) << 8) | (ob & 255);
	}

	local Function is applyRoundRectMask(SuitCanvas is canvas, Int is w, Int is h, Int is radiusPx){
		if { radiusPx <= 0 || w <= 0 || h <= 0 } then { return; }
		local Int is ptr: canvas:pixelsAddr();
		if { ptr == 0 } then { return; }
		local Float is hw: (w as Float) * 0.5;
		local Float is hh: (h as Float) * 0.5;
		local Float is maxR: if({ hw < hh }, { hw }, { hh });
		local Float is r: radiusPx as Float;
		if { r > maxR } then { r: maxR; }
		local Int is py: 0;
		while { py < h } {
			local Int is pxIdx: 0;
			while { pxIdx < w } {
				local Float is d: sdfRoundRect(px: (pxIdx as Float) + 0.5, py: (py as Float) + 0.5, hw: hw, hh: hh, r: r);
				local Float is cov: 0.5 - d;
				if { cov < 1.0 } then {
					local Int is off: (py * w + pxIdx) * 4;
					if { cov <= 0.0 } then {
						Mem:storeI32(ptr: ptr, byteOffset: off, val: 0);
					} else {
						local Int is px: Mem:loadI32(ptr: ptr, byteOffset: off);
						local Int is a: (px >> 24) & 255;
						local Int is na: (((a as Float) * cov) + 0.5) as Int;
						Mem:storeI32(ptr: ptr, byteOffset: off, val: (na << 24) | (px & 16777215));
					}
				}
				pxIdx: pxIdx + 1;
			}
			py: py + 1;
		}
	}

	local Function is renderBlendedWithAnchor(
		SuitCanvas is targetCanvas,
		Int is w, Int is h, Int is radiusPx,
		FillStyle is fgFill,
		MaterialBackground is bg,
		Material is anchorMat
	){
		local MaterialBackground is anchorBg: anchorMat:resolvedBackground();
		local SuitCanvas is srcBuf: SuitCanvas(width: w, height: h);
		local DrawContext is dstCtx: DrawContext(canvas: targetCanvas);
		local DrawContext is srcCtx: DrawContext(canvas: srcBuf);
		dstCtx:fillRoundRectStyled(x: 0, y: 0, w: w, h: h, radius: 0, fill: anchorBg:fill);
		srcCtx:fillRoundRectStyled(x: 0, y: 0, w: w, h: h, radius: 0, fill: fgFill);

		local Int is dstPtr: targetCanvas:pixelsAddr();
		local Int is srcPtr: srcBuf:pixelsAddr();
		local Float is angRad: bg:angleDeg * 0.017453292519943295;
		local Float is dx: Math:cos(value: angRad);
		local Float is dy: Math:sin(value: angRad);
		local Float is wf: w as Float;
		local Float is hf: h as Float;
		local Float is halfW: wf * 0.5;
		local Float is halfH: hf * 0.5;

		local Int is py: 0;
		while { py < h } {
			local Int is pxIdx: 0;
			while { pxIdx < w } {
				local Int is off: (py * w + pxIdx) * 4;
				local Int is sp: Mem:loadI32(ptr: srcPtr, byteOffset: off);
				local Int is sa: (sp >> 24) & 255;
				if { sa > 0 } then {
					local Int is dp: Mem:loadI32(ptr: dstPtr, byteOffset: off);
					local Float is t: 0.0;
					if { bg:blendShape == MaterialBlendShape:UNIFORM } then {
						t: bg:opacity;
					} else {
						if { bg:blendShape == MaterialBlendShape:RADIAL } then {
							local Float is nx: ((pxIdx as Float) - halfW) / if({ halfW > 1.0 }, { halfW }, { 1.0 });
							local Float is ny: ((py as Float) - halfH) / if({ halfH > 1.0 }, { halfH }, { 1.0 });
							local Float is dist: Math:sqrt(value: nx * nx + ny * ny);
							if { dist > 1.0 } then { dist: 1.0; }
							t: 1.0 - dist;
						} else {
							local Float is ux: ((pxIdx as Float) / if({ wf > 1.0 }, { wf }, { 1.0 })) - 0.5;
							local Float is uy: ((py as Float) / if({ hf > 1.0 }, { hf }, { 1.0 })) - 0.5;
							local Float is proj: (ux * dx + uy * dy) + 0.5;
							if { proj < 0.0 } then { proj: 0.0; }
							if { proj > 1.0 } then { proj: 1.0; }
							t: proj;
						}
					}
					local Float is op: bg:opacity + (bg:endOpacity - bg:opacity) * t;
					local Int is outPx: blendPixel(dstPx: dp, srcPx: sp, factor: op * ((sa as Float) / 255.0), mode: bg:blendMode);
					Mem:storeI32(ptr: dstPtr, byteOffset: off, val: outPx);
				}
				pxIdx: pxIdx + 1;
			}
			py: py + 1;
		}

		applyRoundRectMask(canvas: targetCanvas, w: w, h: h, radiusPx: radiusPx);
		srcBuf:dispose();
	}

	local Function of Int is signedPx(Float is pt, Float is scaleFactor){
		local Float is v: pt * scaleFactor;
		if { v >= 0.0 } then { return (v + 0.5) as Int; }
		return (v - 0.5) as Int;
	}

	local Function of MaterialTexEntry is findOrCreateCacheEntry(Array of MaterialTexEntry is cache, Int is w, Int is h){
		local Int is i: 0;
		while { i < cache:length() } {
			local MaterialTexEntry is e: cache:get(index: i);
			if { e:width == w && e:height == h } then { return e; }
			i: i + 1;
		}
		if { cache:length() >= 64 } then {
			cache:get(index: 0):canvas:dispose();
			cache:removeAt(index: 0);
		}
		local MaterialTexEntry is created: MaterialTexEntry(width: w, height: h, key: '', canvas: SuitCanvas(width: w, height: h));
		cache:add(item: created);
		return created;
	}

	## Releases all cached offscreen textures held by this material.
	Function is dispose(){
		local Int is i: 0;
		while { i < texCache:length() } {
			texCache:get(index: i):canvas:dispose();
			i: i + 1;
		}
		texCache:clear();
		local Int is j: 0;
		while { j < innerCache:length() } {
			innerCache:get(index: j):canvas:dispose();
			j: j + 1;
		}
		innerCache:clear();
	}

	local Function is renderCachedBackground(
		DrawContext is ctx,
		Int is x, Int is y, Int is w, Int is h, Int is radiusPx,
		FillStyle is fgFill,
		MaterialBackground is bg,
		Boolean is useBlend,
		Boolean is useCache: true
	){
		if { !useCache } then {
			local SuitCanvas is tmpCanvas: SuitCanvas(width: w, height: h);
			tmpCanvas:clear(color: 0);
			if { useBlend } then {
				renderBlendedWithAnchor(targetCanvas: tmpCanvas, w: w, h: h, radiusPx: radiusPx, fgFill: fgFill, bg: bg, anchorMat: anchorMaterial());
			} else {
				local DrawContext is offCtx: DrawContext(canvas: tmpCanvas);
				offCtx:fillRoundRectStyled(x: 0, y: 0, w: w, h: h, radius: 0, fill: fgFill);
				applyRoundRectMask(canvas: tmpCanvas, w: w, h: h, radiusPx: radiusPx);
			}
			ctx:blitArgb(dstX: x, dstY: y, srcAddr: tmpCanvas:pixelsAddr(), srcW: w, srcH: h);
			tmpCanvas:dispose();
			return;
		}

		local String is key: "{{fgFill:cacheKey()}}|{{radiusPx}}";
		if { useBlend } then {
			local Material is anc: anchorMaterial();
			local Int is opI: (bg:opacity * 100.0) as Int;
			local Int is eopI: (bg:endOpacity * 100.0) as Int;
			local Int is angI: bg:angleDeg as Int;
			key: "{{key}}|{{anc:resolvedBackground():fill:cacheKey()}}|{{bg:blendMode:ordinal()}}|{{bg:blendShape:ordinal()}}|{{opI}}|{{eopI}}|{{angI}}";
		}

		local MaterialTexEntry is entry: findOrCreateCacheEntry(cache: texCache, w: w, h: h);
		if { entry:key == key } then {
			texCacheHits: texCacheHits + 1;
			ctx:blitArgb(dstX: x, dstY: y, srcAddr: entry:canvas:pixelsAddr(), srcW: w, srcH: h);
			return;
		}

		texCacheMisses: texCacheMisses + 1;
		entry:canvas:clear(color: 0);
		local DrawContext is offCtx: DrawContext(canvas: entry:canvas);
		if { useBlend } then {
			renderBlendedWithAnchor(targetCanvas: entry:canvas, w: w, h: h, radiusPx: radiusPx, fgFill: fgFill, bg: bg, anchorMat: anchorMaterial());
		} else {
			offCtx:fillRoundRectStyled(x: 0, y: 0, w: w, h: h, radius: 0, fill: fgFill);
			applyRoundRectMask(canvas: entry:canvas, w: w, h: h, radiusPx: radiusPx);
		}
		entry:key: key;
		ctx:blitArgb(dstX: x, dstY: y, srcAddr: entry:canvas:pixelsAddr(), srcW: w, srcH: h);
	}

	local Function of Float is sdfRoundRect(Float is px, Float is py, Float is hw, Float is hh, Float is r){
		local Float is dx: px - hw;
		local Float is dy: py - hh;
		if { dx < 0.0 } then { dx: 0.0 - dx; }
		if { dy < 0.0 } then { dy: 0.0 - dy; }
		local Float is qx: dx - (hw - r);
		local Float is qy: dy - (hh - r);
		if { qx > 0.0 && qy > 0.0 } then {
			return Math:sqrt(value: qx * qx + qy * qy) - r;
		}
		local Float is m: if({ qx > qy }, { qx }, { qy });
		return m - r;
	}

	local Function is paintInnerEffects(
		DrawContext is ctx,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is rPx,
		MaterialLayer is ly,
		Float is scaleFactor,
		Boolean is useCache: true
	){
		local Boolean is hasInnerShadow: (ly:innerShadowBlurPt > 0.0 || ly:innerShadowOffsetXPt != 0.0 || ly:innerShadowOffsetYPt != 0.0) &&
			ly:innerShadowColor:alpha() > 0;
		local Boolean is hasInnerGlow: ly:innerGlowBlurPt > 0.0 && ly:innerGlowColor:alpha() > 0;
		if { !hasInnerShadow && !hasInnerGlow } then { return; }

		local Int is sBlur: px(pt: ly:innerShadowBlurPt, scaleFactor: scaleFactor);
		if { hasInnerShadow && sBlur < 1 } then { sBlur: 1; }
		local Int is ox: signedPx(pt: ly:innerShadowOffsetXPt, scaleFactor: scaleFactor);
		local Int is oy: signedPx(pt: ly:innerShadowOffsetYPt, scaleFactor: scaleFactor);
		local Int is gBlur: px(pt: ly:innerGlowBlurPt, scaleFactor: scaleFactor);
		if { hasInnerGlow && gBlur < 1 } then { gBlur: 1; }

		local String is innerKey: "inner|{{rPx}}|{{sBlur}}|{{ox}}|{{oy}}|{{ly:innerShadowColor:toArgb()}}|{{gBlur}}|{{ly:innerGlowColor:toArgb()}}";
		local MaterialTexEntry is entry: if({ useCache }, {
			findOrCreateCacheEntry(cache: innerCache, w: w, h: h)
		}, {
			MaterialTexEntry(width: w, height: h, key: '', canvas: SuitCanvas(width: w, height: h))
		});
		if { useCache && entry:key == innerKey } then {
			ctx:blitArgb(dstX: x, dstY: y, srcAddr: entry:canvas:pixelsAddr(), srcW: w, srcH: h);
			return;
		}

		entry:canvas:clear(color: 0);
		local Int is ptr: entry:canvas:pixelsAddr();
		local Float is hw: (w as Float) * 0.5;
		local Float is hh: (h as Float) * 0.5;
		local Float is maxR: if({ hw < hh }, { hw }, { hh });
		local Float is r: rPx as Float;
		if { r > maxR } then { r: maxR; }
		if { r < 0.0 } then { r: 0.0; }

		local Float is sBlurF: sBlur as Float;
		local Float is gBlurF: gBlur as Float;
		local Float is oxF: ox as Float;
		local Float is oyF: oy as Float;
		local Color is sc: ly:innerShadowColor;
		local Color is gc: ly:innerGlowColor;

		local Int is py: 0;
		while { py < h } {
			local Float is pyf: (py as Float) + 0.5;
			local Int is pxIdx: 0;
			while { pxIdx < w } {
				local Float is pxf: (pxIdx as Float) + 0.5;
				local Float is d: sdfRoundRect(px: pxf, py: pyf, hw: hw, hh: hh, r: r);
				if { d <= 0.0 } then {
					local Int is pxVal: evalInnerShadowGlow(
						pxf: pxf, pyf: pyf, hw: hw, hh: hh, r: r, d: d,
						hasInnerShadow: hasInnerShadow, hasInnerGlow: hasInnerGlow,
						oxF: oxF, oyF: oyF, sBlurF: sBlurF, gBlurF: gBlurF, sc: sc, gc: gc
					);
					if { pxVal != 0 } then {
						Mem:storeI32(ptr: ptr, byteOffset: (py * w + pxIdx) * 4, val: pxVal);
					}
				}
				pxIdx: pxIdx + 1;
			}
			py: py + 1;
		}
		entry:key: innerKey;
		ctx:blitArgb(dstX: x, dstY: y, srcAddr: ptr, srcW: w, srcH: h);
		if { !useCache } then { entry:canvas:dispose(); }
	}

	local Function of Int is evalInnerShadowGlow(
		Float is pxf, Float is pyf, Float is hw, Float is hh, Float is r, Float is d,
		Boolean is hasInnerShadow, Boolean is hasInnerGlow,
		Float is oxF, Float is oyF, Float is sBlurF, Float is gBlurF, Color is sc, Color is gc
	){
		local Int is outA: 0;
		local Int is outR: 0;
		local Int is outG: 0;
		local Int is outB: 0;
		if { hasInnerShadow } then {
			local Float is ds: sdfRoundRect(px: pxf - oxF, py: pyf - oyF, hw: hw, hh: hh, r: r);
			if { ds > (0.0 - sBlurF) } then {
				local Float is st: if({ ds >= 0.0 }, { 1.0 }, { (sBlurF + ds) / sBlurF });
				st: st * st * (3.0 - 2.0 * st);
				outA: ((sc:alpha() as Float) * st + 0.5) as Int;
				outR: sc:red();
				outG: sc:green();
				outB: sc:blue();
			}
		}
		if { hasInnerGlow && d > (0.0 - gBlurF) } then {
			local Float is gt: (gBlurF + d) / gBlurF;
			gt: gt * gt * (3.0 - 2.0 * gt);
			local Int is ga: ((gc:alpha() as Float) * gt + 0.5) as Int;
			if { ga > 0 } then {
				if { outA == 0 } then {
					outA: ga;
					outR: gc:red();
					outG: gc:green();
					outB: gc:blue();
				} else {
					local Int is invG: 255 - ga;
					outR: (gc:red() * ga + outR * invG) / 255;
					outG: (gc:green() * ga + outG * invG) / 255;
					outB: (gc:blue() * ga + outB * invG) / 255;
					outA: outA + ((255 - outA) * ga) / 255;
				}
			}
		}
		if { outA <= 0 } then { return 0; }
		if { outA > 255 } then { outA: 255; }
		return (outA << 24) | (outR << 16) | (outG << 8) | outB;
	}

	## Renders only the outer drop shadow of this material for a rounded rectangle.
	Function is renderShadow(DrawContext is ctx, Int is x, Int is y, Int is w, Int is h, Int is radiusPx: -1, Float is scaleFactor: 1.0){
		local MaterialEdge is ed: resolvedEdge();
		local MaterialLayer is ly: resolvedLayer();
		local Int is rPx: if({ radiusPx >= 0 }, { radiusPx }, { px(pt: ed:cornerRadiusPt, scaleFactor: scaleFactor) });
		if { ly:shadowBlurPt > 0.0 || ly:shadowGrowPt != 0.0 || ly:shadowOffsetXPt != 0.0 || ly:shadowOffsetYPt != 0.0 } then {
			ctx:drawShadow(
				x: x, y: y, w: w, h: h, radius: rPx,
				offsetX: :signedPx(pt: ly:shadowOffsetXPt, scaleFactor: scaleFactor),
				offsetY: :signedPx(pt: ly:shadowOffsetYPt, scaleFactor: scaleFactor),
				blurRadius: :px(pt: ly:shadowBlurPt, scaleFactor: scaleFactor),
				color: ly:shadowColor:toArgb(),
				spread: :signedPx(pt: ly:shadowGrowPt, scaleFactor: scaleFactor)
			);
		}
	}

	## Renders only the edge stroke of this material for a rounded rectangle.
	Function is renderEdge(
		DrawContext is ctx,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is radiusPx: -1,
		Float is scaleFactor: 1.0,
		EffectConfig is effect: EffectConfig()
	){
		local MaterialEdge is ed: resolvedEdge();
		local Int is rPx: if({ radiusPx >= 0 }, { radiusPx }, { px(pt: ed:cornerRadiusPt, scaleFactor: scaleFactor) });
		if { ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 } then {
			local Int is thPx: px(pt: ed:thicknessPt, scaleFactor: scaleFactor);
			if { thPx < 1 } then { thPx: 1; }
			local Color is ec: effect:applyToColor(c: ed:color);
			local Boolean is hasSec: ed:hasSecondaryColor && ed:secondaryColor:alpha() > 0;
			local Color is secEc: if({ hasSec }, { effect:applyToColor(c: ed:secondaryColor) }, { ec });
			local Int is hi: if({ hasSec }, { ec:toArgb() }, { ec:lighten(amount: 0.28):toArgb() });
			local Int is lo: if({ hasSec }, { secEc:toArgb() }, { ec:darken(amount: 0.28):toArgb() });
			local Int is doubleInner: if({ hasSec }, { secEc:toArgb() }, { ec:toArgb() });
			if { ed:style == StrokeStyle:OUTSET } then {
				ctx:strokeRoundRectSplit(x: x, y: y, w: w, h: h, radius: rPx, topLeftColor: hi, botRightColor: lo, thickness: thPx);
			} else {
				if { ed:style == StrokeStyle:INSET } then {
					ctx:strokeRoundRectSplit(x: x, y: y, w: w, h: h, radius: rPx, topLeftColor: lo, botRightColor: hi, thickness: thPx);
				} else {
					if { ed:style == StrokeStyle:BEVEL || ed:style == StrokeStyle:GROOVE } then {
						local Int is outerTh: if({ thPx > 1 }, { thPx / 2 }, { 1 });
						local Int is innerTh: if({ thPx > 1 }, { thPx - outerTh }, { 1 });
						local Boolean is isBevel: ed:style == StrokeStyle:BEVEL;
						ctx:strokeRoundRectSplit(
							x: x, y: y, w: w, h: h, radius: rPx,
							topLeftColor: if({ isBevel }, { hi }, { lo }),
							botRightColor: if({ isBevel }, { lo }, { hi }),
							thickness: outerTh
						);
						if { w > outerTh * 2 && h > outerTh * 2 } then {
							ctx:strokeRoundRectSplit(
								x: x + outerTh, y: y + outerTh, w: w - (outerTh * 2), h: h - (outerTh * 2),
								radius: if({ rPx > outerTh }, { rPx - outerTh }, { 0 }),
								topLeftColor: if({ isBevel }, { lo }, { hi }),
								botRightColor: if({ isBevel }, { hi }, { lo }),
								thickness: innerTh
							);
						}
					} else {
						if { ed:style == StrokeStyle:DOUBLE } then {
							ctx:strokeRoundRect(x: x, y: y, w: w, h: h, radius: rPx, color: ec:toArgb(), thickness: thPx);
							local Int is ins: thPx * 2;
							if { w > ins * 2 && h > ins * 2 } then {
								ctx:strokeRoundRect(
									x: x + ins, y: y + ins, w: w - (ins * 2), h: h - (ins * 2),
									radius: if({ rPx > ins }, { rPx - ins }, { 0 }),
									color: doubleInner, thickness: thPx
								);
							}
						} else {
							ctx:strokeRoundRect(x: x, y: y, w: w, h: h, radius: rPx, color: ec:toArgb(), thickness: thPx);
						}
					}
				}
			}
		}
	}

	## Renders this material into ([x], [y], [w], [h]) on [ctx] with optional [scaleFactor] and [effect].
	Function is render(
		DrawContext is ctx,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Float is scaleFactor: 1.0,
		EffectConfig is effect: EffectConfig(),
		Boolean is borderEffect: false,
		Boolean is useCache: true
	){
		if { w <= 0 || h <= 0 } then { return; }
		local MaterialBackground is bg: resolvedBackground();
		local MaterialEdge is ed: resolvedEdge();
		local MaterialLayer is ly: resolvedLayer();
		local Int is rPx: px(pt: ed:cornerRadiusPt, scaleFactor: scaleFactor);

		# 1. Layer effects (outer glow & drop shadow)
		local Float is glowPt: ly:glowBlurPt + effect:glowBoostPt;
		if { glowPt > 0.0 } then {
			local Color is gc: if({ effect:accentColor:alpha() > 0 }, { effect:accentColor }, { ly:glowColor });
			if { gc:alpha() > 0 } then {
				ctx:drawShadow(
					x: x, y: y, w: w, h: h, radius: rPx,
					offsetX: 0, offsetY: 0,
					blurRadius: :px(pt: glowPt, scaleFactor: scaleFactor),
					color: gc:toArgb(),
					spread: :px(pt: ly:glowSpreadPt, scaleFactor: scaleFactor)
				);
			}
		}
		renderShadow(ctx: ctx, x: x, y: y, w: w, h: h, radiusPx: rPx, scaleFactor: scaleFactor);

		# 2. Background fill (cached for non-solid / pattern / fractal / anchor-blended fills)
		local FillStyle is fgFill: if({ borderEffect }, { bg:fill }, { applyEffectToFill(f: bg:fill, fx: effect) });
		local Boolean is useBlend: bg:blendMode != MaterialBlendMode:NONE && hasAnchor();
		if { useBlend || !fgFill:isSolid() } then {
			renderCachedBackground(ctx: ctx, x: x, y: y, w: w, h: h, radiusPx: rPx, fgFill: fgFill, bg: bg, useBlend: useBlend, useCache: useCache);
		} else {
			ctx:fillRoundRectStyled(x: x, y: y, w: w, h: h, radius: rPx, fill: fgFill);
		}

		# 2b. Inner shadow & inner glow
		paintInnerEffects(ctx: ctx, x: x, y: y, w: w, h: h, rPx: rPx, ly: ly, scaleFactor: scaleFactor, useCache: useCache);

		# 3. Edge stroke
		renderEdge(ctx: ctx, x: x, y: y, w: w, h: h, radiusPx: rPx, scaleFactor: scaleFactor, effect: effect);
	}
}
