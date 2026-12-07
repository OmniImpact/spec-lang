#! Package base:scrap
#! Standalone HSL/RGB color selector supporting circular (concentric rings) and `linear: true` (3/4 slotted bars) modes, each with a `compact: true` (~1/2 size, no text/hex) variant.

Class of Node is ColorSelector{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', MaterialEdge],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	held Array of Int is hueLutCache: Array();

	Color is color: Color(r: 100, g: 180, b: 255);
	Color is currentColor: Color(r: 100, g: 180, b: 255);
	Boolean is hasCurrent: false;
	Boolean is linear: false;
	Boolean is compact: false;
	Boolean is showAlpha: false;
	Float is hueDeg: 210.0;
	Float is sat: 0.7;
	Float is light: 0.65;
	Float is alpha: 1.0;
	Int is dragTarget: 0;
	Function is onChange: local Function(Color is _c){};
	Function is onCommit: local Function(Color is _c){};

	## Cached circular pixel buffers (hue ring + inner rings/center)
	local Array of Int is hueCache: Array();
	local Int is cachedHueSide: 0;
	local Int is cachedHueOutR: -1;
	local Int is cachedHueInR: -1;
	local Float is cachedHueBw: -1.0;
	local Int is cachedHueBorder: 0;

	local Array of Int is innerCache: Array();
	local Int is cachedInSide: 0;
	local Int is cachedInOutR: -1;
	local Int is cachedInInR: -1;
	local Int is cachedCenterR: -1;
	local Float is cachedInHue: -1.0;
	local Float is cachedInSat: -1.0;
	local Float is cachedInLight: -1.0;
	local Float is cachedInAlpha: -1.0;
	local Boolean is cachedInShowAlpha: false;
	local Boolean is cachedInHasCur: false;
	local Int is cachedInCurArgb: 0;
	local Int is cachedInColArgb: 0;
	local Float is cachedInBw: -1.0;
	local Int is cachedInBorder: 0;

	## Initializes a new [ColorSelector] instance with [color].
	replace Function is init(
		Color is color: Color(r: 100, g: 180, b: 255),
		Color is currentColor: Color(r: 100, g: 180, b: 255),
		Boolean is hasCurrent: false,
		Boolean is linear: false,
		Boolean is compact: false,
		Boolean is showAlpha: false,
		Function is onChange: local Function(Color is _c){},
		Function is onCommit: local Function(Color is _c){},
		String is tooltip: ''
	){
		:currentColor: currentColor;
		:hasCurrent: hasCurrent;
		:linear: linear;
		:compact: compact;
		:showAlpha: showAlpha;
		:onChange: onChange;
		:onCommit: onCommit;
		:tooltip: tooltip;
		dragTarget: 0;
		setColor(next: color);
	}

	## Updates the selected color and syncs internal HSL/alpha state unless actively dragging.
	Function is setColor(Color is next){
		if { dragTarget != 0 || next:toArgb() == color:toArgb() } then { return; }
		color: next;
		local Float is s: next:saturation();
		local Float is l: next:lightness();
		if { s > 0.001 && l > 0.001 && l < 0.999 } then {
			hueDeg: next:hueDeg();
		}
		sat: s;
		light: l;
		alpha: if({ showAlpha }, { next:alphaF() }, { 1.0 });
	}

	## Updates the reference "current" comparison color.
	Function is setCurrentColor(Color is next, Boolean is hasCurrent: true){
		currentColor: next;
		:hasCurrent: hasCurrent;
	}

	local Function is syncFromHsl(){
		local Int is ab: if({ showAlpha }, { ((:alpha * 255.0) + 0.5) as Int }, { 255 });
		color: Color:fromHsl(hDeg: hueDeg, s: sat, l: light, a: ab);
		local Function is cb: onChange;
		cb(color);
	}

	local Function of Int is uiPx(Float is pt){
		return px(pt: pt * activeTheme:sizes:uiScaleFactor);
	}

	local Function of Int is fontPx(){
		local Int is p: uiPx(pt: activeTheme:sizes:baseTextPt);
		return if({ p < 10 }, { 10 }, { p });
	}

	local Function of Int is borderPx(){
		local MaterialEdge is ed: activeTheme:button:resolvedEdge();
		if { ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 } then {
			local Int is t: uiPx(pt: ed:thicknessPt);
			return if({ t < 1 }, { 1 }, { t });
		}
		return 0;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		if { linear } then {
			local Int is barCount: if({ showAlpha }, { 4 }, { 3 });
			if { compact } then {
				local Int is w: uiPx(pt: 120.0);
				local Int is barH: uiPx(pt: 8.0);
				local Int is gap: uiPx(pt: 3.0);
				local Int is h: barH * barCount + gap * (barCount - 1);
				return Size(width: c:clampW(w: w), height: c:clampH(h: h));
			}
			local Int is w: uiPx(pt: 200.0);
			local Int is barH: uiPx(pt: 16.0);
			local Int is gap: uiPx(pt: 6.0);
			local Int is prevH: uiPx(pt: 20.0);
			local Int is h: barH * barCount + gap * barCount + prevH;
			return Size(width: c:clampW(w: w), height: c:clampH(h: h));
		}
		if { compact } then {
			local Int is ringD: uiPx(pt: 85.0);
			local Int is w: ringD + uiPx(pt: 8.0);
			return Size(width: c:clampW(w: w), height: c:clampH(h: ringD));
		}
		local Int is ringD: uiPx(pt: 170.0);
		local Int is fpx: fontPx();
		local Int is gap: uiPx(pt: 6.0);
		local Int is textH: (fpx + uiPx(pt: 3.0)) * 3;
		local Int is w: ringD + uiPx(pt: 16.0);
		local Int is minW: uiPx(pt: 196.0);
		if { w < minW } then { w: minW; }
		local Int is h: ringD + gap + textH;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	local Function of Float is roundedBoxDist(Float is halfW, Float is halfH, Float is absX, Float is absY, Float is r){
		local Float is cr: if({ r > halfW }, { halfW }, { r });
		if { cr > halfH } then { cr: halfH; }
		if { cr <= 0.0 } then {
			local Float is dx: halfW - absX;
			local Float is dy: halfH - absY;
			return if({ dx < dy }, { dx }, { dy });
		}
		local Float is qx: absX - (halfW - cr);
		local Float is qy: absY - (halfH - cr);
		local Float is mx: if({ qx > 0.0 }, { qx }, { 0.0 });
		local Float is my: if({ qy > 0.0 }, { qy }, { 0.0 });
		local Float is outD: sqrt(value: mx * mx + my * my);
		local Float is maxQ: if({ qx > qy }, { qx }, { qy });
		local Float is inD: if({ maxQ < 0.0 }, { maxQ }, { 0.0 });
		return cr - (outD + inD);
	}

	local Function is drawSlottedThumb(DrawContext is ctx, Int is cx, Int is topY, Int is barH){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local MaterialEdge is ed: activeTheme:button:resolvedEdge();
		local Float is slotW: :uiPx(pt: if({ :compact }, { 2.0 }, { 4.0 })) as Float;
		if { slotW < 2.0 } then { slotW: 2.0; }
		local Float is wall: :uiPx(pt: if({ :compact }, { 1.0 }, { 2.5 })) as Float;
		if { wall < 1.0 } then { wall: 1.0; }
		local Float is padY: :uiPx(pt: if({ :compact }, { 1.0 }, { 2.0 })) as Float;
		if { padY < 1.0 } then { padY: 1.0; }
		local Float is halfSlot: slotW * 0.5;
		local Float is halfW: halfSlot + wall;
		local Float is halfH: (barH as Float) * 0.5 + padY;
		local Float is cy: (topY as Float) + (barH as Float) * 0.5;
		local Float is cxf: cx as Float;

		local Int is x0: ((cxf - halfW) + 0.5) as Int;
		local Int is y0: ((cy - halfH) + 0.5) as Int;
		local Int is w0: (halfW * 2.0 + 0.5) as Int;
		local Int is h0: (halfH * 2.0 + 0.5) as Int;
		local Float is radF: :uiPx(pt: ed:cornerRadiusPt) as Float;
		if { radF > halfW } then { radF: halfW; }
		if { radF > halfH } then { radF: halfH; }
		activeTheme:button:renderShadow(ctx: ctx, x: x0, y: y0, w: w0, h: h0, radiusPx: (radF + 0.5) as Int, scaleFactor: sf);

		local Color is fillC: activeTheme:button:background:fill:baseColorA();
		local Color is borderC: ed:color;
		local Float is sHalfH: (barH as Float) * 0.5 - 1.0;
		if { sHalfH < 1.0 } then { sHalfH: 1.0; }
		local Int is minX: ((cxf - halfW) - 1.5) as Int;
		local Int is maxX: ((cxf + halfW) + 1.5) as Int;
		local Int is minY: ((cy - halfH) - 1.5) as Int;
		local Int is maxY: ((cy + halfH) + 1.5) as Int;
		local Int is py: minY;
		while { py <= maxY } {
			local Float is ay: (py as Float) - cy;
			if { ay < 0.0 } then { ay: 0.0 - ay; }
			local Int is px: minX;
			while { px <= maxX } {
				local Float is ax: (px as Float) - cxf;
				if { ax < 0.0 } then { ax: 0.0 - ax; }
				local Float is outerDist: roundedBoxDist(halfW: halfW, halfH: halfH, absX: ax, absY: ay, r: radF);
				local Float is sxD: halfSlot - ax;
				local Float is syD: sHalfH - ay;
				local Float is slotDist: if({ sxD < syD }, { sxD }, { syD });
				local Float is negSlot: 0.0 - slotDist;
				local Float is frameDist: if({ outerDist < negSlot }, { outerDist }, { negSlot });
				if { frameDist >= -0.75 } then {
					paintAaBorderedPixel(ctx: ctx, px: px, py: py, fillC: fillC, borderC: borderC, edgeDist: frameDist, bw: 0.85);
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	local Function of Color is checkerAt(Int is px, Int is py){
		local Int is chk: ((px / 4) + (py / 4)) & 1;
		return if({ chk == 0 }, { Color(r: 200, g: 200, b: 200) }, { Color(r: 130, g: 130, b: 130) });
	}

	local Function is drawCheckerRect(DrawContext is ctx, Int is x, Int is y, Int is w, Int is h){
		local Int is cy: 0;
		while { cy < h } {
			local Int is ch: if({ cy + 4 <= h }, { 4 }, { h - cy });
			local Int is cx: 0;
			while { cx < w } {
				local Int is cw: if({ cx + 4 <= w }, { 4 }, { w - cx });
				local Color is cc: checkerAt(px: x + cx, py: y + cy);
				ctx:fillRect(x: x + cx, y: y + cy, w: cw, h: ch, color: cc:toArgb());
				cx: cx + 4;
			}
			cy: cy + 4;
		}
	}

	local Function of Array of Int is getHueLut(){
		if { ColorSelector:hueLutCache:length() == 256 } then {
			return ColorSelector:hueLutCache;
		}
		local Int is i: 0;
		while { i < 256 } {
			local Color is hc: Color:fromHsl(hDeg: ((i as Float) * 360.0) / 256.0, s: 1.0, l: 0.5);
			ColorSelector:hueLutCache:add(item: hc:toArgb());
			i: i + 1;
		}
		return ColorSelector:hueLutCache;
	}

	local Function of Int is hueLutArgb(Float is deg){
		local Array of Int is lut: getHueLut();
		local Int is idx: (((deg * 256.0) / 360.0) + 0.5) as Int;
		return lut:get(index: idx & 255);
	}

	local Function of Int is mixArgb(Int is c1, Int is c2, Float is t){
		local Int is it: ((t * 256.0) + 0.5) as Int;
		if { it <= 0 } then { return c1; }
		if { it >= 256 } then { return c2; }
		local Int is inv: 256 - it;
		local Int is r: (((c1 >> 16) & 255) * inv + ((c2 >> 16) & 255) * it) >> 8;
		local Int is g: (((c1 >> 8) & 255) * inv + ((c2 >> 8) & 255) * it) >> 8;
		local Int is b: ((c1 & 255) * inv + (c2 & 255) * it) >> 8;
		return (255 << 24) | (r << 16) | (g << 8) | b;
	}

	local Function of Int is withAlphaArgb(Int is c, Int is aByte){
		return ((aByte & 255) << 24) | (c & 16777215);
	}

	local Function of Int is checkerArgbAt(Int is px, Int is py){
		if { (((px >> 2) + (py >> 2)) & 1) == 0 } then { return -3618616; }
		return -8224126;
	}

	local Function of Int is aaBorderedArgb(Int is fillArgb, Int is borderArgb, Float is edgeDist, Float is bw){
		if { edgeDist >= bw + 0.75 } then { return fillArgb; }
		local Float is alpha: Color:clamp01(v: edgeDist + 0.75);
		local Int is ab: ((alpha * 255.0) + 0.5) as Int;
		if { ab <= 0 } then { return 0; }
		local Float is bBlend: if({ edgeDist >= bw }, {
			1.0 - Color:clamp01(v: (edgeDist - bw) / 0.75)
		}, { 1.0 });
		local Int is outArgb: mixArgb(c1: fillArgb, c2: borderArgb, t: bBlend);
		return withAlphaArgb(c: outArgb, aByte: ab);
	}

	local Function is fillRectDirect(DrawContext is ctx, Int is x, Int is y, Int is w, Int is h, Int is color){
		if { w <= 0 || h <= 0 } then { return; }
		if { ctx:hasVisual && (ctx:visScaleX != 1.0 || ctx:visScaleY != 1.0) } then {
			ctx:fillRect(x: x, y: y, w: w, h: h, color: color);
			return;
		}
		local Int is pixelsPtr: ctx:canvas:pixelsAddr();
		if { pixelsPtr == 0 } then { return; }
		local Int is strideW: ctx:canvas:width;
		local Int is cX0: 0;
		local Int is cY0: 0;
		local Int is cX1: strideW;
		local Int is cY1: ctx:canvas:height;
		if { ctx:hasClip } then {
			if { cX0 < ctx:clipX } then { cX0: ctx:clipX; }
			if { cY0 < ctx:clipY } then { cY0: ctx:clipY; }
			if { cX1 > ctx:clipX + ctx:clipW } then { cX1: ctx:clipX + ctx:clipW; }
			if { cY1 > ctx:clipY + ctx:clipH } then { cY1: ctx:clipY + ctx:clipH; }
		}
		local Int is sx0: x + if({ ctx:hasVisual }, { (ctx:visOffsetX + 0.5) as Int }, { 0 });
		local Int is sy0: y + if({ ctx:hasVisual }, { (ctx:visOffsetY + 0.5) as Int }, { 0 });
		local Int is sx1: sx0 + w;
		local Int is sy1: sy0 + h;
		if { sx0 < cX0 } then { sx0: cX0; }
		if { sy0 < cY0 } then { sy0: cY0; }
		if { sx1 > cX1 } then { sx1: cX1; }
		if { sy1 > cY1 } then { sy1: cY1; }
		if { sx0 >= sx1 || sy0 >= sy1 } then { return; }

		local Float is visOp: if({ ctx:hasVisual }, { ctx:visOpacity }, { 1.0 });
		local Int is srcA: (color >> 24) & 255;
		if { visOp < 0.999 } then {
			srcA: (((srcA as Float) * visOp) + 0.5) as Int;
		}
		if { srcA <= 0 } then { return; }
		local Int is effCol: ((srcA & 255) << 24) | (color & 16777215);
		local Int is srcR: (effCol >> 16) & 255;
		local Int is srcG: (effCol >> 8) & 255;
		local Int is srcB: effCol & 255;
		local Int is invA: 255 - srcA;
		local Int is py: sy0;
		while { py < sy1 } {
			local Int is rowBase: py * strideW;
			local Int is px: sx0;
			if { srcA >= 255 } then {
				while { px < sx1 } {
					Mem:storeI32(ptr: pixelsPtr, byteOffset: (rowBase + px) * 4, val: effCol);
					px: px + 1;
				}
			} else {
				while { px < sx1 } {
					local Int is off: (rowBase + px) * 4;
					local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
					local Int is outR: (srcR * srcA + ((dst >> 16) & 255) * invA) / 255;
					local Int is outG: (srcG * srcA + ((dst >> 8) & 255) * invA) / 255;
					local Int is outB: (srcB * srcA + (dst & 255) * invA) / 255;
					Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
					px: px + 1;
				}
			}
			py: py + 1;
		}
	}

	local Function is blitCacheBuf(DrawContext is ctx, Array of Int is buf, Int is side, Int is x0, Int is y0){
		if { side <= 0 || buf:length() < side * side } then { return; }
		local Int is pixelsPtr: ctx:canvas:pixelsAddr();
		if { pixelsPtr == 0 } then { return; }
		local Int is strideW: ctx:canvas:width;
		local Int is cX0: 0;
		local Int is cY0: 0;
		local Int is cX1: strideW;
		local Int is cY1: ctx:canvas:height;
		if { ctx:hasClip } then {
			if { cX0 < ctx:clipX } then { cX0: ctx:clipX; }
			if { cY0 < ctx:clipY } then { cY0: ctx:clipY; }
			if { cX1 > ctx:clipX + ctx:clipW } then { cX1: ctx:clipX + ctx:clipW; }
			if { cY1 > ctx:clipY + ctx:clipH } then { cY1: ctx:clipY + ctx:clipH; }
		}
		local Int is dx0: x0 + if({ ctx:hasVisual }, { (ctx:visOffsetX + 0.5) as Int }, { 0 });
		local Int is dy0: y0 + if({ ctx:hasVisual }, { (ctx:visOffsetY + 0.5) as Int }, { 0 });
		local Float is visOp: if({ ctx:hasVisual }, { ctx:visOpacity }, { 1.0 });
		local Int is startRy: if({ dy0 < cY0 }, { cY0 - dy0 }, { 0 });
		local Int is endRy: if({ dy0 + side > cY1 }, { cY1 - dy0 }, { side });
		local Int is startRx: if({ dx0 < cX0 }, { cX0 - dx0 }, { 0 });
		local Int is endRx: if({ dx0 + side > cX1 }, { cX1 - dx0 }, { side });
		local Int is ry: startRy;
		while { ry < endRy } {
			local Int is py: dy0 + ry;
			local Int is dstRow: py * strideW;
			local Int is srcRow: ry * side;
			local Int is rx: startRx;
			while { rx < endRx } {
				local Int is col: buf:get(index: srcRow + rx);
				if { col != 0 } then {
					local Int is a: (col >> 24) & 255;
					if { visOp < 0.999 } then {
						a: (((a as Float) * visOp) + 0.5) as Int;
					}
					local Int is off: (dstRow + dx0 + rx) * 4;
					if { a >= 255 } then {
						Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: col);
					} else {
						if { a > 0 } then {
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
							local Int is invA: 255 - a;
							local Int is outR: (((col >> 16) & 255) * a + ((dst >> 16) & 255) * invA) / 255;
							local Int is outG: (((col >> 8) & 255) * a + ((dst >> 8) & 255) * invA) / 255;
							local Int is outB: ((col & 255) * a + (dst & 255) * invA) / 255;
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
						}
					}
				}
				rx: rx + 1;
			}
			ry: ry + 1;
		}
	}

	local Function of Int is linearBarSegmentColor(Int is row, Float is t, Int is grayL, Int is satFull, Int is litMid, Int is baseColArgb){
		if { row == 0 } then { return hueLutArgb(deg: t * 360.0); }
		if { row == 1 } then { return mixArgb(c1: grayL, c2: satFull, t: t); }
		if { row == 2 } then {
			if { t <= 0.5 } then { return mixArgb(c1: -16777216, c2: litMid, t: t * 2.0); }
			return mixArgb(c1: litMid, c2: -1, t: (t - 0.5) * 2.0);
		}
		return withAlphaArgb(c: baseColArgb, aByte: ((t * 255.0) + 0.5) as Int);
	}

	local Function is drawLinear(DrawContext is ctx, Rect is b){
		local Int is barH: uiPx(pt: if({ compact }, { 8.0 }, { 16.0 }));
		local Int is gap: uiPx(pt: if({ compact }, { 3.0 }, { 6.0 }));
		local Int is prevH: uiPx(pt: 20.0);
		local Int is labelW: if({ compact }, { 0 }, { uiPx(pt: 16.0) });
		local Int is swatchW: if({ compact && hasCurrent }, { barH }, { 0 });
		local Int is swatchGap: if({ compact && hasCurrent }, { gap }, { 0 });
		local Int is barX: b:x + labelW + swatchW + swatchGap;
		local Int is barW: if({ compact }, { b:width - (swatchW + swatchGap) * 2 }, { b:width - labelW - uiPx(pt: 4.0) });
		if { barW < 20 } then { return; }
		local Int is fpx: fontPx();
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is textPrim: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is textMuted: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 175):toArgb();
		local Int is barCount: if({ showAlpha }, { 4 }, { 3 });
		local Int is baseColArgb: Color:fromHsl(hDeg: hueDeg, s: sat, l: light):toArgb();
		local Int is grayL: Color:fromHsl(hDeg: hueDeg, s: 0.0, l: light):toArgb();
		local Int is satFull: Color:fromHsl(hDeg: hueDeg, s: 1.0, l: light):toArgb();
		local Int is litMid: Color:fromHsl(hDeg: hueDeg, s: sat, l: 0.5):toArgb();
		local Float is invDenom: 1.0 / ((barW - 1) as Float);

		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local MaterialEdge is ed: activeTheme:button:resolvedEdge();
		local Int is rawRad: uiPx(pt: ed:cornerRadiusPt);
		local Int is barRad: if({ rawRad > barH / 2 }, { barH / 2 }, { rawRad });

		## Row 0: Hue, Row 1: Saturation, Row 2: Lightness, optional Row 3: Alpha
		local Int is row: 0;
		while { row < barCount } {
			local Int is ry: b:y + row * (barH + gap);
			if { !compact } then {
				local String is lbl: if({ row == 0 }, { 'H' }, { if({ row == 1 }, { 'S' }, { if({ row == 2 }, { 'L' }, { 'A' }) }) });
				ctx:drawText(x: b:x, y: ry + (barH - th) / 2, text: lbl, color: textMuted, pixelHeight: fpx);
			}
			activeTheme:button:renderShadow(ctx: ctx, x: barX, y: ry, w: barW, h: barH, radiusPx: barRad, scaleFactor: sf);
			if { row == 3 } then {
				drawCheckerRect(ctx: ctx, x: barX, y: ry, w: barW, h: barH);
			}
			local Int is xi: 0;
			while { xi < barW } {
				local Int is segW: if({ xi + 2 <= barW }, { 2 }, { barW - xi });
				local Float is t: ((xi as Float) + 0.5 * ((segW - 1) as Float)) * invDenom;
				local Int is segArgb: linearBarSegmentColor(row: row, t: t, grayL: grayL, satFull: satFull, litMid: litMid, baseColArgb: baseColArgb);
				fillRectDirect(ctx: ctx, x: barX + xi, y: ry, w: segW, h: barH, color: segArgb);
				xi: xi + 2;
			}
			activeTheme:button:renderEdge(ctx: ctx, x: barX, y: ry, w: barW, h: barH, radiusPx: barRad, scaleFactor: sf);
			local Float is norm: if({ row == 0 }, { hueDeg / 360.0 }, { if({ row == 1 }, { sat }, { if({ row == 2 }, { light }, { alpha }) }) });
			local Int is knobX: barX + ((norm * ((barW - 1) as Float)) + 0.5) as Int;
			drawSlottedThumb(ctx: ctx, cx: knobX, topY: ry, barH: barH);
			row: row + 1;
		}

		if { compact } then {
			if { hasCurrent } then {
				local Int is barsH: barH * barCount + gap * (barCount - 1);
				local Int is rightX: b:x + b:width - swatchW;
				local Int is swRad: if({ rawRad > swatchW / 2 }, { swatchW / 2 }, { rawRad });
				activeTheme:button:renderShadow(ctx: ctx, x: b:x, y: b:y, w: swatchW, h: barsH, radiusPx: swRad, scaleFactor: sf);
				activeTheme:button:renderShadow(ctx: ctx, x: rightX, y: b:y, w: swatchW, h: barsH, radiusPx: swRad, scaleFactor: sf);
				if { showAlpha || currentColor:alpha() < 255 } then {
					drawCheckerRect(ctx: ctx, x: b:x, y: b:y, w: swatchW, h: barsH);
				}
				if { showAlpha || color:alpha() < 255 } then {
					drawCheckerRect(ctx: ctx, x: rightX, y: b:y, w: swatchW, h: barsH);
				}
				ctx:fillRoundRect(x: b:x, y: b:y, w: swatchW, h: barsH, radius: swRad, color: currentColor:toArgb());
				ctx:fillRoundRect(x: rightX, y: b:y, w: swatchW, h: barsH, radius: swRad, color: color:toArgb());
				activeTheme:button:renderEdge(ctx: ctx, x: b:x, y: b:y, w: swatchW, h: barsH, radiusPx: swRad, scaleFactor: sf);
				activeTheme:button:renderEdge(ctx: ctx, x: rightX, y: b:y, w: swatchW, h: barsH, radiusPx: swRad, scaleFactor: sf);
			}
			return;
		}

		## Preview (current left | new right) lined up with the color bars + hex code
		local Int is py: b:y + barCount * (barH + gap);
		local Int is prevW: uiPx(pt: 56.0);
		local Int is prevRad: if({ rawRad > prevH / 2 }, { prevH / 2 }, { rawRad });
		activeTheme:button:renderShadow(ctx: ctx, x: barX, y: py, w: prevW, h: prevH, radiusPx: prevRad, scaleFactor: sf);
		if { showAlpha || color:alpha() < 255 || (hasCurrent && currentColor:alpha() < 255) } then {
			drawCheckerRect(ctx: ctx, x: barX, y: py, w: prevW, h: prevH);
		}
		if { hasCurrent } then {
			local Int is halfW: prevW / 2;
			ctx:fillRoundRect(x: barX, y: py, w: halfW, h: prevH, radius: prevRad, color: currentColor:toArgb());
			ctx:fillRoundRect(x: barX + halfW, y: py, w: prevW - halfW, h: prevH, radius: prevRad, color: color:toArgb());
		} else {
			ctx:fillRoundRect(x: barX, y: py, w: prevW, h: prevH, radius: prevRad, color: color:toArgb());
		}
		activeTheme:button:renderEdge(ctx: ctx, x: barX, y: py, w: prevW, h: prevH, radiusPx: prevRad, scaleFactor: sf);
		local String is hexTxt: if({ showAlpha }, { color:toHexAlpha() }, { color:toHex() });
		ctx:drawText(x: barX + prevW + uiPx(pt: 8.0), y: py + (prevH - th) / 2, text: hexTxt, color: textPrim, pixelHeight: fpx);
	}

	local Function is drawRingSlottedHandle(
		DrawContext is ctx,
		Int is cx,
		Int is cy,
		Float is angleRad,
		Int is rIn,
		Int is rOut,
		Float is shiftX: 0.0,
		Float is shiftY: 0.0
	){
		local Float is ux: cos(value: angleRad);
		local Float is uy: sin(value: angleRad);
		local Float is px: 0.0 - uy;
		local Float is py: ux;
		local Float is halfSlot: :uiPx(pt: if({ :compact }, { 1.5 }, { 2.0 })) as Float;
		if { halfSlot < 1.5 } then { halfSlot: 1.5; }
		local Float is wall: :uiPx(pt: if({ :compact }, { 1.0 }, { 2.5 })) as Float;
		if { wall < 1.0 } then { wall: 1.0; }
		local Float is rShift: shiftX * ux + shiftY * uy;
		local Float is rMin: (rIn as Float) - 1.5 - rShift;
		local Float is rMax: (rOut as Float) + 1.5 - rShift;
		local Float is sMin: (rIn as Float) + 1.5 - rShift;
		local Float is sMax: (rOut as Float) - 1.5 - rShift;
		local Float is halfOuter: halfSlot + wall;
		local MaterialEdge is ed: activeTheme:button:resolvedEdge();
		local Color is railCol: activeTheme:button:background:fill:baseColorA();
		local Color is outlineCol: ed:color;
		local Float is thumbRad: :uiPx(pt: ed:cornerRadiusPt) as Float;
		local Float is halfAlong: (rMax - rMin) * 0.5;
		local Float is midAlong: (rMin + rMax) * 0.5;

		local Float is cxBase: (cx as Float) + shiftX;
		local Float is cyBase: (cy as Float) + shiftY;
		local Float is rMid: (rMin + rMax) * 0.5;
		local Int is hcx: ((cxBase + rMid * ux) + 0.5) as Int;
		local Int is hcy: ((cyBase + rMid * uy) + 0.5) as Int;
		local Int is boxR: ((rMax - rMin) * 0.5 + halfOuter + 3.0) as Int;

		local Int is sy: hcy - boxR;
		while { sy <= hcy + boxR } {
			local Int is sx: hcx - boxR;
			while { sx <= hcx + boxR } {
				local Float is dx: (sx as Float) - cxBase;
				local Float is dy: (sy as Float) - cyBase;
				local Float is along: dx * ux + dy * uy;
				local Float is perp: dx * px + dy * py;
				local Float is absPerp: if({ perp < 0.0 }, { 0.0 - perp }, { perp });
				local Float is absAlong: along - midAlong;
				if { absAlong < 0.0 } then { absAlong: 0.0 - absAlong; }

				local Float is outerDist: roundedBoxDist(halfW: halfOuter, halfH: halfAlong, absX: absPerp, absY: absAlong, r: thumbRad);

				local Float is sdAlong: if({ (sMax - along) < (along - sMin) }, { sMax - along }, { along - sMin });
				local Float is sdPerp: halfSlot - absPerp;
				local Float is slotDist: if({ sdAlong < sdPerp }, { sdAlong }, { sdPerp });

				local Float is negSlot: 0.0 - slotDist;
				local Float is frameDist: if({ outerDist < negSlot }, { outerDist }, { negSlot });
				if { frameDist >= -0.75 } then {
					paintAaBorderedPixel(ctx: ctx, px: sx, py: sy, fillC: railCol, borderC: outlineCol, edgeDist: frameDist, bw: 0.85);
				}
				sx: sx + 1;
			}
			sy: sy + 1;
		}
	}

	local Function is paintAaBorderedPixel(DrawContext is ctx, Int is px, Int is py, Color is fillC, Color is borderC, Float is edgeDist, Float is bw){
		if { edgeDist < -0.75 } then { return; }
		if { edgeDist >= bw + 0.5 } then {
			ctx:fillRect(x: px, y: py, w: 1, h: 1, color: fillC:toArgb());
			return;
		}
		local Float is bMix: Color:clamp01(v: (bw + 0.5) - edgeDist);
		local Color is blended: fillC:mix(other: borderC, t: bMix);
		local Float is cov: Color:clamp01(v: (edgeDist + 0.75) / 1.25);
		local Int is ab: ((cov * 255.0) + 0.5) as Int;
		if { ab <= 0 } then { return; }
		ctx:fillRect(x: px, y: py, w: 1, h: 1, color: blended:withAlphaByte(a: ab):toArgb());
	}

	local Function is drawThirdRingHandle(
		DrawContext is ctx,
		Int is cx,
		Int is cy,
		Float is t,
		Float is aStart,
		Float is aEnd,
		Int is rIn,
		Int is rOut,
		Float is halfGapF
	){
		local Float is ct: Color:clamp01(v: t);
		local Float is ang: aStart + ct * (aEnd - aStart);
		local Float is sx: 0.0;
		local Float is sy: 0.0;
		if { ct < 0.5 } then {
			local Float is w: 1.0 - 2.0 * ct;
			local Float is w2: w * w;
			sx: w2 * halfGapF * (0.0 - sin(value: aStart));
			sy: w2 * halfGapF * cos(value: aStart);
		} else {
			local Float is w: 2.0 * ct - 1.0;
			local Float is w2: w * w;
			sx: w2 * halfGapF * sin(value: aEnd);
			sy: w2 * halfGapF * (0.0 - cos(value: aEnd));
		}
		drawRingSlottedHandle(ctx: ctx, cx: cx, cy: cy, angleRad: ang, rIn: rIn, rOut: rOut, shiftX: sx, shiftY: sy);
	}

	local Function of Float is sectorGapDist(Float is dx, Float is dy, Float is aStart, Float is aEnd, Float is halfGapF){
		local Float is dStart: dx * (0.0 - sin(value: aStart)) + dy * cos(value: aStart) - halfGapF;
		local Float is dEnd: dx * sin(value: aEnd) - dy * cos(value: aEnd) - halfGapF;
		return if({ dStart < dEnd }, { dStart }, { dEnd });
	}

	local Function of Float is sectorT(Float is dx, Float is dy, Float is aStart, Float is trim, Float is span){
		local Float is piVal: pi();
		local Float is twoPi: 2.0 * piVal;
		local Float is rel: atan2(y: dy, x: dx) - aStart;
		while { rel < -0.75 } { rel: rel + twoPi; }
		while { rel >= twoPi - 0.75 } { rel: rel - twoPi; }
		return Color:clamp01(v: (rel - trim) / span);
	}

	local Function of Array of Int is buildCircularInnerCache(
		Int is inSide, Int is inPad, Int is innerOutR, Int is innerInR, Int is centerR, Int is cx, Int is cy,
		Int is curArgb, Int is colArgb, Float is bw, Int is borderArgb,
		Float is satStart, Float is satEnd, Float is alpStart, Float is alpEnd, Float is litStart, Float is litEnd,
		Float is halfGapF, Float is thirdSpan, Float is piVal
	){
		local Array of Int is nextIn: Array();
		local Int is totalIn: inSide * inSide;
		local Int is ii: 0;
		while { ii < totalIn } {
			nextIn:add(item: 0);
			ii: ii + 1;
		}
		local Int is baseColArgb: Color:fromHsl(hDeg: hueDeg, s: sat, l: light):toArgb();
		local Int is grayL: Color:fromHsl(hDeg: hueDeg, s: 0.0, l: light):toArgb();
		local Int is satFull: Color:fromHsl(hDeg: hueDeg, s: 1.0, l: light):toArgb();
		local Int is litMid: Color:fromHsl(hDeg: hueDeg, s: sat, l: 0.5):toArgb();
		local Int is inOutMax2: (innerOutR + 2) * (innerOutR + 2);
		local Int is inInMin2: if({ innerInR > 2 }, { (innerInR - 2) * (innerInR - 2) }, { 0 });
		local Int is cenMax2: (centerR + 2) * (centerR + 2);
		local Float is pcolAlphaF: color:alphaF();
		local Float is curAlphaF: currentColor:alphaF();
		local Int is dy: 0 - inPad;
		while { dy <= inPad } {
			local Int is rowOff: (dy + inPad) * inSide;
			local Int is dx: 0 - inPad;
			while { dx <= inPad } {
				local Int is d2: dx * dx + dy * dy;
				if { d2 <= inOutMax2 && (d2 >= inInMin2 || d2 <= cenMax2) } then {
					local Float is rf: sqrt(value: d2 as Float);
					local Float is inOutEdge: (innerOutR as Float) - rf;
					local Float is inInEdge: rf - (innerInR as Float);
					local Float is inRadDist: if({ inOutEdge < inInEdge }, { inOutEdge }, { inInEdge });
					if { showAlpha } then {
						paintInnerAlphaPixel(
							nextIn: nextIn, rowOff: rowOff, dx: dx, dy: dy, inPad: inPad, cx: cx, cy: cy, rf: rf, inRadDist: inRadDist,
							centerR: centerR, curArgb: curArgb, colArgb: colArgb, curAlphaF: curAlphaF, pcolAlphaF: pcolAlphaF,
							bw: bw, borderArgb: borderArgb, grayL: grayL, satFull: satFull, litMid: litMid, baseColArgb: baseColArgb,
							satStart: satStart, satEnd: satEnd, alpStart: alpStart, alpEnd: alpEnd, litStart: litStart, litEnd: litEnd,
							halfGapF: halfGapF, thirdSpan: thirdSpan
						);
					} else {
						paintInnerSlPixel(
							nextIn: nextIn, rowOff: rowOff, dx: dx, dy: dy, inPad: inPad, rf: rf, inRadDist: inRadDist,
							centerR: centerR, curArgb: curArgb, colArgb: colArgb, bw: bw, borderArgb: borderArgb,
							grayL: grayL, satFull: satFull, litMid: litMid, halfGapF: halfGapF, piVal: piVal
						);
					}
				}
				dx: dx + 1;
			}
			dy: dy + 1;
		}
		return nextIn;
	}

	local Function is paintInnerAlphaPixel(
		Array of Int is nextIn, Int is rowOff, Int is dx, Int is dy, Int is inPad, Int is cx, Int is cy, Float is rf, Float is inRadDist,
		Int is centerR, Int is curArgb, Int is colArgb, Float is curAlphaF, Float is pcolAlphaF,
		Float is bw, Int is borderArgb, Int is grayL, Int is satFull, Int is litMid, Int is baseColArgb,
		Float is satStart, Float is satEnd, Float is alpStart, Float is alpEnd, Float is litStart, Float is litEnd,
		Float is halfGapF, Float is thirdSpan
	){
		local Float is dSat: sectorGapDist(dx: dx as Float, dy: dy as Float, aStart: satStart, aEnd: satEnd, halfGapF: halfGapF);
		local Float is dAlp: sectorGapDist(dx: dx as Float, dy: dy as Float, aStart: alpStart, aEnd: alpEnd, halfGapF: halfGapF);
		local Float is dLit: sectorGapDist(dx: dx as Float, dy: dy as Float, aStart: litStart, aEnd: litEnd, halfGapF: halfGapF);
		local Float is maxGap: if({ dSat >= dAlp && dSat >= dLit }, { dSat }, { if({ dAlp >= dLit }, { dAlp }, { dLit }) });
		local Float is thirdDist: if({ inRadDist < maxGap }, { inRadDist }, { maxGap });
		if { thirdDist >= -0.75 } then {
			local Int is fillArgb: 0;
			if { dSat >= dAlp && dSat >= dLit } then {
				local Float is t: sectorT(dx: dx as Float, dy: dy as Float, aStart: satStart, trim: 0.0, span: thirdSpan);
				fillArgb: mixArgb(c1: grayL, c2: satFull, t: t);
			} else { if { dAlp >= dLit } then {
				local Float is t: sectorT(dx: dx as Float, dy: dy as Float, aStart: alpStart, trim: 0.0, span: thirdSpan);
				local Int is chkBg: checkerArgbAt(px: cx + dx, py: cy + dy);
				fillArgb: mixArgb(c1: chkBg, c2: baseColArgb, t: 1.0 - t);
			} else {
				local Float is t: sectorT(dx: dx as Float, dy: dy as Float, aStart: litStart, trim: 0.0, span: thirdSpan);
				fillArgb: if({ t <= 0.5 }, { mixArgb(c1: -16777216, c2: litMid, t: t * 2.0) }, { mixArgb(c1: litMid, c2: -1, t: (t - 0.5) * 2.0) });
			} }
			local Int is outPx: aaBorderedArgb(fillArgb: fillArgb, borderArgb: borderArgb, edgeDist: thirdDist, bw: bw);
			if { outPx != 0 } then { nextIn:set(index: rowOff + dx + inPad, item: outPx); }
			return;
		}
		local Float is centerDist: (centerR as Float) - rf;
		if { centerDist >= -0.75 } then {
			local Boolean is isCurSide: hasCurrent && dx < 0;
			local Int is pcolA: if({ isCurSide }, { curArgb }, { colArgb });
			local Float is pA: if({ isCurSide }, { curAlphaF }, { pcolAlphaF });
			local Int is chkBg: checkerArgbAt(px: cx + dx, py: cy + dy);
			local Int is pcolDraw: mixArgb(c1: chkBg, c2: pcolA, t: pA);
			local Int is outPx: aaBorderedArgb(fillArgb: pcolDraw, borderArgb: borderArgb, edgeDist: centerDist, bw: bw);
			if { outPx != 0 } then { nextIn:set(index: rowOff + dx + inPad, item: outPx); }
		}
	}

	local Function is paintInnerSlPixel(
		Array of Int is nextIn, Int is rowOff, Int is dx, Int is dy, Int is inPad, Float is rf, Float is inRadDist,
		Int is centerR, Int is curArgb, Int is colArgb, Float is bw, Int is borderArgb,
		Int is grayL, Int is satFull, Int is litMid, Float is halfGapF, Float is piVal
	){
		local Int is absDyInt: if({ dy < 0 }, { 0 - dy }, { dy });
		local Float is gapEdge: (absDyInt as Float) - halfGapF;
		local Float is halfRingDist: if({ inRadDist < gapEdge }, { inRadDist }, { gapEdge });
		if { halfRingDist >= -0.75 } then {
			local Int is fillArgb: 0;
			if { dy <= 0 } then {
				local Float is adjDy: ((0 - dy) as Float) - halfGapF;
				if { adjDy < 0.0 } then { adjDy: 0.0; }
				local Float is t: Color:clamp01(v: atan2(y: adjDy, x: (0 - dx) as Float) / piVal);
				fillArgb: mixArgb(c1: grayL, c2: satFull, t: t);
			} else {
				local Float is adjDy: (dy as Float) - halfGapF;
				if { adjDy < 0.0 } then { adjDy: 0.0; }
				local Float is t: Color:clamp01(v: atan2(y: adjDy, x: (0 - dx) as Float) / piVal);
				fillArgb: if({ t <= 0.5 }, { mixArgb(c1: -16777216, c2: litMid, t: t * 2.0) }, { mixArgb(c1: litMid, c2: -1, t: (t - 0.5) * 2.0) });
			}
			local Int is outPx: aaBorderedArgb(fillArgb: fillArgb, borderArgb: borderArgb, edgeDist: halfRingDist, bw: bw);
			if { outPx != 0 } then { nextIn:set(index: rowOff + dx + inPad, item: outPx); }
			return;
		}
		local Float is centerDist: (centerR as Float) - rf;
		if { centerDist >= -0.75 } then {
			local Int is pcolA: if({ hasCurrent && dx < 0 }, { curArgb }, { colArgb });
			local Int is outPx: aaBorderedArgb(fillArgb: pcolA, borderArgb: borderArgb, edgeDist: centerDist, bw: bw);
			if { outPx != 0 } then { nextIn:set(index: rowOff + dx + inPad, item: outPx); }
		}
	}

	local Function is fillHueRingCache(
		Array of Int is nextHue,
		Int is hueSide,
		Int is huePad,
		Int is outerR,
		Int is outerInR,
		Float is bw,
		Int is borderArgb,
		Float is piVal
	){
		local Int is rOutMax2: (outerR + 2) * (outerR + 2);
		local Int is rInMin2: if({ outerInR > 2 }, { (outerInR - 2) * (outerInR - 2) }, { 0 });
		local Int is dy: 0 - huePad;
		while { dy <= huePad } {
			local Int is rowOff: (dy + huePad) * hueSide;
			local Int is dx: 0 - huePad;
			while { dx <= huePad } {
				local Int is d2: dx * dx + dy * dy;
				if { d2 <= rOutMax2 && d2 >= rInMin2 } then {
					local Float is rf: sqrt(value: d2 as Float);
					local Float is outerEdge: (outerR as Float) - rf;
					local Float is outerInEdge: rf - (outerInR as Float);
					local Float is hueDist: if({ outerEdge < outerInEdge }, { outerEdge }, { outerInEdge });
					if { hueDist >= -0.75 } then {
						local Float is deg: (atan2(y: dy as Float, x: dx as Float) * 180.0) / piVal;
						if { deg < 0.0 } then { deg: deg + 360.0; }
						local Int is outPx: aaBorderedArgb(fillArgb: hueLutArgb(deg: deg), borderArgb: borderArgb, edgeDist: hueDist, bw: bw);
						if { outPx != 0 } then { nextHue:set(index: rowOff + dx + huePad, item: outPx); }
					}
				}
				dx: dx + 1;
			}
			dy: dy + 1;
		}
	}

	local Function is paintCircularReadouts(DrawContext is ctx, Rect is b, Int is ringD, Int is gap, Int is fpx){
		local Int is textPrim: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is textMuted: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 175):toArgb();
		local Int is ty0: b:y + ringD + gap;
		local Int is lineStep: fpx + uiPx(pt: 3.0);
		local Int is hInt: (:hueDeg + 0.5) as Int;
		local Int is sInt: (:sat * 100.0 + 0.5) as Int;
		local Int is lInt: (:light * 100.0 + 0.5) as Int;
		local Int is aInt: (:alpha * 100.0 + 0.5) as Int;
		local String is sHex: 'Hex: ' . if({ showAlpha }, { color:toHexAlpha() }, { color:toHex() });
		local String is sRgb: if({ showAlpha }, {
			"RGBA: {{color:red()}}, {{color:green()}}, {{color:blue()}}, {{aInt}}%"
		}, {
			"RGB: {{color:red()}}, {{color:green()}}, {{color:blue()}}"
		});
		local String is sHsl: "HSL: {{hInt}}deg, {{sInt}}%, {{lInt}}%";
		ctx:drawText(x: b:x + uiPx(pt: 4.0), y: ty0, text: sHex, color: textPrim, pixelHeight: fpx);
		ctx:drawText(x: b:x + uiPx(pt: 4.0), y: ty0 + lineStep, text: sRgb, color: textMuted, pixelHeight: fpx);
		ctx:drawText(x: b:x + uiPx(pt: 4.0), y: ty0 + lineStep * 2, text: sHsl, color: textMuted, pixelHeight: fpx);
	}

	local Function is drawCircular(DrawContext is ctx, Rect is b){
		local Int is fpx: fontPx();
		local Int is gap: uiPx(pt: 6.0);
		local Int is textH: if({ compact }, { 0 }, { (fpx + uiPx(pt: 3.0)) * 3 });
		local Int is availH: if({ compact }, { b:height }, { b:height - gap - textH });
		local Int is ringD: if({ b:width < availH }, { b:width }, { availH });
		if { ringD < 36 } then { return; }

		local Int is outerR: ringD / 2 - 4;
		local Int is outerInR: (outerR * 74) / 100;
		local Int is innerOutR: (outerR * 68) / 100;
		local Int is innerInR: (outerR * 44) / 100;
		local Int is centerR: (outerR * 36) / 100;
		local Float is ringGap: (outerInR - innerOutR) as Float;
		if { ringGap < 4.0 } then { ringGap: 4.0; }
		local Float is halfGapF: ringGap * 0.5;
		local Int is bwI: borderPx();
		local Float is bw: if({ bwI < 1 }, { 1.0 }, { bwI as Float });
		local Int is borderArgb: activeTheme:button:resolvedEdge():color:toArgb();
		local Int is cx: b:x + b:width / 2;
		local Int is cy: b:y + ringD / 2;
		local Float is piVal: pi();
		local Float is thirdSpan: (2.0 * piVal) / 3.0;
		local Float is satStart: -5.0 * piVal / 6.0;
		local Float is satEnd: -piVal / 6.0;
		local Float is alpStart: -piVal / 6.0;
		local Float is alpEnd: piVal / 2.0;
		local Float is litStart: piVal / 2.0;
		local Float is litEnd: 7.0 * piVal / 6.0;

		## 1. Hue ring cache (invariant to color changes)
		local Int is huePad: outerR + 1;
		local Int is hueSide: huePad * 2 + 1;
		if({ cachedHueSide != hueSide || cachedHueOutR != outerR || cachedHueInR != outerInR || cachedHueBw != bw || cachedHueBorder != borderArgb ||
			hueCache:length() != hueSide * hueSide }, {
			local Array of Int is nextHue: Array();
			local Int is totalH: hueSide * hueSide;
			local Int is hi: 0;
			while { hi < totalH } {
				nextHue:add(item: 0);
				hi: hi + 1;
			}
			fillHueRingCache(nextHue: nextHue, hueSide: hueSide, huePad: huePad, outerR: outerR, outerInR: outerInR, bw: bw, borderArgb: borderArgb, piVal: piVal);
			hueCache: nextHue;
			cachedHueSide: hueSide;
			cachedHueOutR: outerR;
			cachedHueInR: outerInR;
			cachedHueBw: bw;
			cachedHueBorder: borderArgb;
		});
		blitCacheBuf(ctx: ctx, buf: hueCache, side: cachedHueSide, x0: cx - huePad, y0: cy - huePad);

		## 2. Inner rings + center cache (rebuilt only when color or geometry changes)
		local Int is inPad: innerOutR + 1;
		local Int is inSide: inPad * 2 + 1;
		local Int is curArgb: currentColor:toArgb();
		local Int is colArgb: color:toArgb();
		if {
			cachedInSide != inSide || cachedInOutR != innerOutR || cachedInInR != innerInR ||
			cachedCenterR != centerR || cachedInHue != hueDeg || cachedInSat != sat ||
			cachedInLight != light || cachedInAlpha != alpha || cachedInShowAlpha != showAlpha ||
			cachedInHasCur != hasCurrent || cachedInCurArgb != curArgb || cachedInColArgb != colArgb ||
			cachedInBw != bw || cachedInBorder != borderArgb || innerCache:length() != inSide * inSide
		} then {
			innerCache: buildCircularInnerCache(
				inSide: inSide, inPad: inPad, innerOutR: innerOutR, innerInR: innerInR, centerR: centerR, cx: cx, cy: cy,
				curArgb: curArgb, colArgb: colArgb, bw: bw, borderArgb: borderArgb,
				satStart: satStart, satEnd: satEnd, alpStart: alpStart, alpEnd: alpEnd, litStart: litStart, litEnd: litEnd,
				halfGapF: halfGapF, thirdSpan: thirdSpan, piVal: piVal
			);
			cachedInSide: inSide;
			cachedInOutR: innerOutR;
			cachedInInR: innerInR;
			cachedCenterR: centerR;
			cachedInHue: hueDeg;
			cachedInSat: sat;
			cachedInLight: light;
			cachedInAlpha: alpha;
			cachedInShowAlpha: showAlpha;
			cachedInHasCur: hasCurrent;
			cachedInCurArgb: curArgb;
			cachedInColArgb: colArgb;
			cachedInBw: bw;
			cachedInBorder: borderArgb;
		}
		blitCacheBuf(ctx: ctx, buf: innerCache, side: cachedInSide, x0: cx - inPad, y0: cy - inPad);

		## Rotating slotted handles on Hue + inner segments
		local Float is hueRad: (hueDeg * piVal) / 180.0;
		drawRingSlottedHandle(ctx: ctx, cx: cx, cy: cy, angleRad: hueRad, rIn: outerInR, rOut: outerR);

		if { showAlpha } then {
			drawThirdRingHandle(ctx: ctx, cx: cx, cy: cy, t: sat, aStart: satStart, aEnd: satEnd, rIn: innerInR, rOut: innerOutR, halfGapF: halfGapF);
			drawThirdRingHandle(ctx: ctx, cx: cx, cy: cy, t: light, aStart: litStart, aEnd: litEnd, rIn: innerInR, rOut: innerOutR, halfGapF: halfGapF);
			drawThirdRingHandle(ctx: ctx, cx: cx, cy: cy, t: 1.0 - alpha, aStart: alpStart, aEnd: alpEnd, rIn: innerInR, rOut: innerOutR, halfGapF: halfGapF);
		} else {
			local Float is satRad: (sat - 1.0) * piVal;
			local Float is satCos: cos(value: satRad);
			drawRingSlottedHandle(ctx: ctx, cx: cx, cy: cy, angleRad: satRad, rIn: innerInR, rOut: innerOutR, shiftY: 0.0 - halfGapF * satCos * satCos);

			local Float is lightRad: (1.0 - light) * piVal;
			local Float is lightCos: cos(value: lightRad);
			drawRingSlottedHandle(ctx: ctx, cx: cx, cy: cy, angleRad: lightRad, rIn: innerInR, rOut: innerOutR, shiftY: halfGapF * lightCos * lightCos);
		}

		## Readouts below: Hex, RGB/RGBA, HSL (omitted in compact mode)
		if { !compact } then {
			paintCircularReadouts(ctx: ctx, b: b, ringD: ringD, gap: gap, fpx: fpx);
		}
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		if { linear } then {
			drawLinear(ctx: ctx, b: bounds);
		} else {
			drawCircular(ctx: ctx, b: bounds);
		}
	}

	local Function of Boolean is handlePointer(Int is x, Int is y, Boolean is isPress){
		local Rect is b: bounds;
		if { linear } then {
			local Int is barH: uiPx(pt: if({ compact }, { 8.0 }, { 16.0 }));
			local Int is gap: uiPx(pt: if({ compact }, { 3.0 }, { 6.0 }));
			local Int is labelW: if({ compact }, { 0 }, { uiPx(pt: 16.0) });
			local Int is swatchW: if({ compact && hasCurrent }, { barH }, { 0 });
			local Int is swatchGap: if({ compact && hasCurrent }, { gap }, { 0 });
			local Int is barX: b:x + labelW + swatchW + swatchGap;
			local Int is barW: if({ compact }, { b:width - (swatchW + swatchGap) * 2 }, { b:width - labelW - uiPx(pt: 4.0) });
			if { barW <= 1 } then { return false; }
			local Int is barCount: if({ showAlpha }, { 4 }, { 3 });
			if { isPress } then {
				local Int is row: 0;
				while { row < barCount } {
					local Int is ry: b:y + row * (barH + gap);
					if { x >= barX && x <= barX + barW && y >= ry - 4 && y <= ry + barH + 4 } then {
						dragTarget: row + 1;
					}
					row: row + 1;
				}
			}
			if { dragTarget >= 1 && dragTarget <= barCount } then {
				local Float is t: Color:clamp01(v: ((x - barX) as Float) / ((barW - 1) as Float));
				if { dragTarget == 1 } then { hueDeg: t * 360.0; }
				if { dragTarget == 2 } then { sat: t; }
				if { dragTarget == 3 } then { light: t; }
				if { dragTarget == 4 } then { alpha: t; }
				syncFromHsl();
				return true;
			}
			return false;
		}

		local Int is gap: uiPx(pt: 6.0);
		local Int is fpx: fontPx();
		local Int is textH: if({ compact }, { 0 }, { (fpx + uiPx(pt: 3.0)) * 3 });
		local Int is availH: if({ compact }, { b:height }, { b:height - gap - textH });
		local Int is ringD: if({ b:width < availH }, { b:width }, { availH });
		if { ringD < 36 } then { return false; }
		local Int is outerR: ringD / 2 - 4;
		local Int is outerInR: (outerR * 74) / 100;
		local Int is innerOutR: (outerR * 68) / 100;
		local Int is innerInR: (outerR * 44) / 100;
		local Int is cx: b:x + b:width / 2;
		local Int is cy: b:y + ringD / 2;
		local Int is dx: x - cx;
		local Int is dy: y - cy;
		local Float is r: sqrt(value: (dx * dx + dy * dy) as Float);
		local Float is piVal: pi();
		local Float is ringGap: (outerInR - innerOutR) as Float;
		if { ringGap < 4.0 } then { ringGap: 4.0; }
		local Float is halfGapF: ringGap * 0.5;
		local Float is thirdSpan: (2.0 * piVal) / 3.0;
		local Float is satStart: -5.0 * piVal / 6.0;
		local Float is alpStart: -piVal / 6.0;
		local Float is litStart: piVal / 2.0;

		if { isPress } then {
			if { r >= (outerInR - 4) as Float && r <= (outerR + 4) as Float } then {
				dragTarget: 1;
			} else {
				if { r >= (innerInR - 4) as Float && r <= (innerOutR + 4) as Float } then {
					if { showAlpha } then {
						local Float is ang: atan2(y: dy as Float, x: dx as Float);
						if { ang >= satStart && ang < alpStart } then {
							dragTarget: 2;
						} else {
							if { ang >= alpStart && ang < litStart } then {
								dragTarget: 4;
							} else {
								dragTarget: 3;
							}
						}
					} else {
						dragTarget: if({ dy <= 0 }, { 2 }, { 3 });
					}
				}
			}
		}

		if { dragTarget == 1 } then {
			local Float is deg: (atan2(y: dy as Float, x: dx as Float) * 180.0) / piVal;
			if { deg < 0.0 } then { deg: deg + 360.0; }
			hueDeg: deg;
			syncFromHsl();
			return true;
		}
		if { dragTarget == 2 } then {
			if { showAlpha } then {
				sat: sectorT(dx: dx as Float, dy: dy as Float, aStart: satStart, trim: 0.0, span: thirdSpan);
			} else {
				local Float is adjDy: ((0 - dy) as Float) - halfGapF;
				if { adjDy < 0.0 } then { adjDy: 0.0; }
				local Float is ang: atan2(y: adjDy, x: (0 - dx) as Float);
				sat: Color:clamp01(v: ang / piVal);
			}
			syncFromHsl();
			return true;
		}
		if { dragTarget == 3 } then {
			if { showAlpha } then {
				light: sectorT(dx: dx as Float, dy: dy as Float, aStart: litStart, trim: 0.0, span: thirdSpan);
			} else {
				local Float is adjDy: (dy as Float) - halfGapF;
				if { adjDy < 0.0 } then { adjDy: 0.0; }
				local Float is ang: atan2(y: adjDy, x: (0 - dx) as Float);
				light: Color:clamp01(v: ang / piVal);
			}
			syncFromHsl();
			return true;
		}
		if { dragTarget == 4 && showAlpha } then {
			local Float is t: sectorT(dx: dx as Float, dy: dy as Float, aStart: alpStart, trim: 0.0, span: thirdSpan);
			alpha: 1.0 - t;
			syncFromHsl();
			return true;
		}
		return false;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			return handlePointer(x: pe:x, y: pe:y, isPress: true);
		}
		if { pe:kind == 1 && dragTarget > 0 } then {
			return handlePointer(x: pe:x, y: pe:y, isPress: false);
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed && dragTarget > 0 } then {
			dragTarget: 0;
			local Function is cb: onCommit;
			cb(color);
			return true;
		}
		return false;
	}
}
