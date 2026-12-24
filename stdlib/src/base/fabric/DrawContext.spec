#! Package base:fabric
#! 2D software drawing context targeting a [PixelCanvas] (ARGB8888) and using `base:sys:Font`.

Class is DrawContext{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'sys', as Cpu()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Simd()],
		['base', 'sys', [Font, SpinLock]],
		['base', 'sys', 'thread', [ThreadScope, RowSlice]],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberBlend, FiberBlit, FiberTarget, RenderQuality]],
		['base', 'loom', [LoomCurve, LoomLine, LoomLineAccum, LoomPolygon, LoomRect, LoomShadow]],
		['base', 'fabric', [Color, FillStyle, PixelCanvas, StrokeStyle, VectorPath]]
	];

	held Font is sharedFont: ();
	held Font is sharedBoldFont: ();
	held Font is sharedItalicFont: ();
	held Font is sharedBoldItalicFont: ();
	held Font is sharedMonoFont: ();
	held Font is sharedMonoBoldFont: ();
	held Font is sharedMonoItalicFont: ();
	held Font is sharedMonoBoldItalicFont: ();
	held Array of Int is sharedFontState: Array([0, 0, 0, 0, 0, 0, 0, 0]);
	held DrawContext is shared: (canvas: PixelCanvas:EMPTY);

	PixelCanvas is canvas: PixelCanvas:EMPTY;
	RenderQuality is quality: RenderQuality:MEDIUM;
	Boolean is hasClip: false;
	Int is clipX: 0;
	Int is clipY: 0;
	Int is clipW: 0;
	Int is clipH: 0;
	Array of Boolean is clipStackHas: Array();
	Array of Int is clipStackX: Array();
	Array of Int is clipStackY: Array();
	Array of Int is clipStackW: Array();
	Array of Int is clipStackH: Array();
	Boolean is hasVisual: false;
	Float is visOpacity: 1.0;
	Float is visOffsetX: 0.0;
	Float is visOffsetY: 0.0;
	Float is visScaleX: 1.0;
	Float is visScaleY: 1.0;
	Float is visAnchorX: 0.0;
	Float is visAnchorY: 0.0;
	Array of Boolean is visStackHas: Array();
	Array of Float is visStackOp: Array();
	held Array of String is fillTexKeys: Array();
	held Array of Int is fillTexPtr: Array();
	held Array of Int is fillTexPins: Array();
	held SpinLock is fillTexLock: ();
	Int is patOffX: 0;
	Int is patOffY: 0;
	Array of Int is patStackX: Array();
	Array of Int is patStackY: Array();
	Array of Float is visStackOx: Array();
	Array of Float is visStackOy: Array();
	Array of Float is visStackSx: Array();
	Array of Float is visStackSy: Array();
	Array of Float is visStackAx: Array();
	Array of Float is visStackAy: Array();

	## Initializes a new [DrawContext] instance with [canvas].
	replace Function is init(PixelCanvas is canvas){
		:canvas: canvas;
		hasClip: false;
		clipStackHas: Array();
		clipStackX: Array();
		clipStackY: Array();
		clipStackW: Array();
		clipStackH: Array();
		hasVisual: false;
		visOpacity: 1.0;
		visOffsetX: 0.0;
		visOffsetY: 0.0;
		visScaleX: 1.0;
		visScaleY: 1.0;
		visAnchorX: 0.0;
		visAnchorY: 0.0;
	}

	## Rebinds this context to [canvas] and resets clip state without allocating a new context.
	Function is rebind(PixelCanvas is canvas){
		:canvas: canvas;
		hasClip: false;
		clipStackHas:clear();
		clipStackX:clear();
		clipStackY:clear();
		clipStackW:clear();
		clipStackH:clear();
		hasVisual: false;
		visOpacity: 1.0;
		visOffsetX: 0.0;
		visOffsetY: 0.0;
		visScaleX: 1.0;
		visScaleY: 1.0;
		visAnchorX: 0.0;
		visAnchorY: 0.0;
		visStackHas:clear();
		visStackOp:clear();
		visStackOx:clear();
		visStackOy:clear();
		visStackSx:clear();
		visStackSy:clear();
		visStackAx:clear();
		visStackAy:clear();
		patOffX: 0;
		patOffY: 0;
		patStackX:clear();
		patStackY:clear();
	}

	## Pushes a visual transform/opacity layer onto this context (for paint-time animations).
	Function is pushVisual(
		Float is opacity: 1.0,
		Float is offsetX: 0.0,
		Float is offsetY: 0.0,
		Float is scaleX: 1.0,
		Float is scaleY: 1.0,
		Float is anchorX: 0.0,
		Float is anchorY: 0.0
	){
		visStackHas:add(item: hasVisual);
		visStackOp:add(item: visOpacity);
		visStackOx:add(item: visOffsetX);
		visStackOy:add(item: visOffsetY);
		visStackSx:add(item: visScaleX);
		visStackSy:add(item: visScaleY);
		visStackAx:add(item: visAnchorX);
		visStackAy:add(item: visAnchorY);
		visOpacity: visOpacity * Math:clamp01(val: opacity);
		visOffsetX: visOffsetX + offsetX;
		visOffsetY: visOffsetY + offsetY;
		visScaleX: visScaleX * scaleX;
		visScaleY: visScaleY * scaleY;
		visAnchorX: anchorX;
		visAnchorY: anchorY;
		hasVisual: visOpacity < 0.999 || visOffsetX != 0.0 || visOffsetY != 0.0 || visScaleX != 1.0 || visScaleY != 1.0;
	}

	## Restores the previous visual transform/opacity layer.
	Function is popVisual(){
		local Int is n: visStackHas:length();
		if { n <= 0 } then {
			hasVisual: false;
			visOpacity: 1.0;
			visOffsetX: 0.0;
			visOffsetY: 0.0;
			visScaleX: 1.0;
			visScaleY: 1.0;
			return;
		}
		local Int is last: n - 1;
		hasVisual: visStackHas:get(index: last);
		visOpacity: visStackOp:get(index: last);
		visOffsetX: visStackOx:get(index: last);
		visOffsetY: visStackOy:get(index: last);
		visScaleX: visStackSx:get(index: last);
		visScaleY: visStackSy:get(index: last);
		visAnchorX: visStackAx:get(index: last);
		visAnchorY: visStackAy:get(index: last);
		visStackHas:pop();
		visStackOp:pop();
		visStackOx:pop();
		visStackOy:pop();
		visStackSx:pop();
		visStackSy:pop();
		visStackAx:pop();
		visStackAy:pop();
	}

	local Function of Int is txX(Int is x){
		if { !hasVisual } then { return x; }
		local Float is v: visAnchorX + ((x as Float) - visAnchorX) * visScaleX + visOffsetX;
		return if({ v >= 0.0 }, { (v + 0.5) as Int }, { (v - 0.5) as Int });
	}

	local Function of Int is txY(Int is y){
		if { !hasVisual } then { return y; }
		local Float is v: visAnchorY + ((y as Float) - visAnchorY) * visScaleY + visOffsetY;
		return if({ v >= 0.0 }, { (v + 0.5) as Int }, { (v - 0.5) as Int });
	}

	local Function of Float is txXF(Float is x){
		if { !hasVisual } then { return x; }
		return visAnchorX + (x - visAnchorX) * visScaleX + visOffsetX;
	}

	local Function of Float is txYF(Float is y){
		if { !hasVisual } then { return y; }
		return visAnchorY + (y - visAnchorY) * visScaleY + visOffsetY;
	}

	local Function of Int is txW(Int is w){
		if { !hasVisual || visScaleX == 1.0 } then { return w; }
		local Int is v: (((w as Float) * visScaleX) + 0.5) as Int;
		return if({ w > 0 && v < 1 }, { 1 }, { v });
	}

	local Function of Int is txH(Int is h){
		if { !hasVisual || visScaleY == 1.0 } then { return h; }
		local Int is v: (((h as Float) * visScaleY) + 0.5) as Int;
		return if({ h > 0 && v < 1 }, { 1 }, { v });
	}

	local Function of Int is txColor(Int is color){
		if { !hasVisual || visOpacity >= 0.999 } then { return color; }
		return scaleColorAlpha(color: color, cov: visOpacity);
	}

	## Returns the process-wide shared default system [Font] (lazily loaded once).
	held Function of Font is defaultFont(){
		return DrawContext:shared:activeFont();
	}

	## Measures UTF-8 [text] width at [pixelHeight] using the shared singleton context (no canvas allocation).
	held Function of Int is measureWidth(String is text, Int is pixelHeight: 15, Boolean is bold: false, Boolean is italic: false, Boolean is mono: false){
		return DrawContext:shared:measureTextWidth(text: text, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
	}

	## Measures the scaled vertical line height for [pixelHeight] without allocating a context.
	held Function of Int is measureHeight(Int is pixelHeight: 15, Boolean is bold: false, Boolean is italic: false, Boolean is mono: false){
		return DrawContext:shared:measureTextHeight(pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
	}

	## Sets clip using [x], [y], [w], [h].
	Function is setClip(Int is x, Int is y, Int is w, Int is h){
		clipStackHas:add(item: hasClip);
		clipStackX:add(item: clipX);
		clipStackY:add(item: clipY);
		clipStackW:add(item: clipW);
		clipStackH:add(item: clipH);
		local Int is nx: txX(x: x);
		local Int is ny: txY(y: y);
		local Int is nw: txW(w: w);
		local Int is nh: txH(h: h);
		if { hasClip } then {
			local Int is nx2: nx + nw;
			local Int is ny2: ny + nh;
			local Int is cx2: clipX + clipW;
			local Int is cy2: clipY + clipH;
			if { nx < clipX } then { nx: clipX; }
			if { ny < clipY } then { ny: clipY; }
			if { nx2 > cx2 } then { nx2: cx2; }
			if { ny2 > cy2 } then { ny2: cy2; }
			nw: if({ nx2 > nx }, { nx2 - nx }, { 0 });
			nh: if({ ny2 > ny }, { ny2 - ny }, { 0 });
		}
		hasClip: true;
		clipX: nx;
		clipY: ny;
		clipW: nw;
		clipH: nh;
	}

	## Returns `true` when the transformed rectangle ([x], [y], [w], [h]) intersects the active clip/canvas.
	Function of Boolean is isVisibleRect(Float is x, Float is y, Float is w, Float is h){
		local Int is cX0: if({ hasClip }, { clipX }, { 0 });
		local Int is cY0: if({ hasClip }, { clipY }, { 0 });
		local Int is cX1: if({ hasClip }, { clipX + clipW }, { canvas:width });
		local Int is cY1: if({ hasClip }, { clipY + clipH }, { canvas:height });
		if { cX1 <= cX0 || cY1 <= cY0 } then { return false; }
		local Float is x0: txXF(x: x);
		local Float is y0: txYF(y: y);
		local Float is x1: txXF(x: x + w);
		local Float is y1: txYF(y: y + h);
		local Float is minX: if({ x0 < x1 }, { x0 }, { x1 });
		local Float is maxX: if({ x0 > x1 }, { x0 }, { x1 });
		local Float is minY: if({ y0 < y1 }, { y0 }, { y1 });
		local Float is maxY: if({ y0 > y1 }, { y0 }, { y1 });
		return maxX >= (cX0 as Float) && minX < (cX1 as Float) && maxY >= (cY0 as Float) && minY < (cY1 as Float);
	}

	## Executes clear clip.
	Function is clearClip(){
		local Int is n: clipStackHas:length();
		if { n > 0 } then {
			local Int is last: n - 1;
			hasClip: clipStackHas:get(index: last);
			clipX: clipStackX:get(index: last);
			clipY: clipStackY:get(index: last);
			clipW: clipStackW:get(index: last);
			clipH: clipStackH:get(index: last);
			clipStackHas:removeAt(index: last);
			clipStackX:removeAt(index: last);
			clipStackY:removeAt(index: last);
			clipStackW:removeAt(index: last);
			clipStackH:removeAt(index: last);
		} else {
			hasClip: false;
		}
	}

	## Computes/returns active font (`Font`).
	Function of Font is activeFont(){
		if { DrawContext:sharedFontState:get(index: 0) == 0 } then {
			DrawContext:sharedFontState:set(index: 0, item: 1);
			DrawContext:sharedFont:loadDefault();
		}
		return DrawContext:sharedFont;
	}

	## Computes/returns styled font (`Font`) from [bold], [italic], [mono].
	Function of Font is styledFont(Boolean is bold: false, Boolean is italic: false, Boolean is mono: false){
		if { mono } then {
			if { bold && italic } then {
				if { DrawContext:sharedFontState:get(index: 7) == 0 } then {
					DrawContext:sharedFontState:set(index: 7, item: 1);
					DrawContext:sharedMonoBoldItalicFont:loadMonoStyled(bold: true, italic: true);
				}
				if { DrawContext:sharedMonoBoldItalicFont:isLoaded() } then { return DrawContext:sharedMonoBoldItalicFont; }
			}
			if { bold } then {
				if { DrawContext:sharedFontState:get(index: 5) == 0 } then {
					DrawContext:sharedFontState:set(index: 5, item: 1);
					DrawContext:sharedMonoBoldFont:loadMonoStyled(bold: true, italic: false);
				}
				if { DrawContext:sharedMonoBoldFont:isLoaded() } then { return DrawContext:sharedMonoBoldFont; }
			}
			if { italic } then {
				if { DrawContext:sharedFontState:get(index: 6) == 0 } then {
					DrawContext:sharedFontState:set(index: 6, item: 1);
					DrawContext:sharedMonoItalicFont:loadMonoStyled(bold: false, italic: true);
				}
				if { DrawContext:sharedMonoItalicFont:isLoaded() } then { return DrawContext:sharedMonoItalicFont; }
			}
			if { DrawContext:sharedFontState:get(index: 4) == 0 } then {
				DrawContext:sharedFontState:set(index: 4, item: 1);
				DrawContext:sharedMonoFont:loadMonoStyled(bold: false, italic: false);
			}
			if { DrawContext:sharedMonoFont:isLoaded() } then { return DrawContext:sharedMonoFont; }
		}
		if { !bold && !italic } then { return activeFont(); }
		if { bold && italic } then {
			if { DrawContext:sharedFontState:get(index: 3) == 0 } then {
				DrawContext:sharedFontState:set(index: 3, item: 1);
				DrawContext:sharedBoldItalicFont:loadStyled(bold: true, italic: true);
			}
			if { DrawContext:sharedBoldItalicFont:isLoaded() } then { return DrawContext:sharedBoldItalicFont; }
		}
		if { bold } then {
			if { DrawContext:sharedFontState:get(index: 1) == 0 } then {
				DrawContext:sharedFontState:set(index: 1, item: 1);
				DrawContext:sharedBoldFont:loadStyled(bold: true, italic: false);
			}
			if { DrawContext:sharedBoldFont:isLoaded() } then { return DrawContext:sharedBoldFont; }
		}
		if { italic } then {
			if { DrawContext:sharedFontState:get(index: 2) == 0 } then {
				DrawContext:sharedFontState:set(index: 2, item: 1);
				DrawContext:sharedItalicFont:loadStyled(bold: false, italic: true);
			}
			if { DrawContext:sharedItalicFont:isLoaded() } then { return DrawContext:sharedItalicFont; }
		}
		return activeFont();
	}

	## Clears the target canvas to fully transparent (`0x00000000`).
	Function is clearTransparent(){
		canvas:clear(color: 0);
	}

	local Function of FiberTarget is fiberTarget(){
		return FiberTarget(
			pixelsPtr: canvas:pixelsAddr(), width: canvas:width, height: canvas:height,
			hasClip: hasClip, clipX: clipX, clipY: clipY, clipW: clipW, clipH: clipH
		);
	}

	local Function of Int is blendSrcOver(Int is dst, Int is srcA, Int is srcR, Int is srcG, Int is srcB){
		return FiberBlend:srcOver(dst: dst, srcA: srcA, srcR: srcR, srcG: srcG, srcB: srcB);
	}

	## Fills an axis-aligned rectangle (respecting active clip bounds).
	Function is fillRect(Int is x, Int is y, Int is w, Int is h, Int is color){
		LoomRect:fillRect(
			target: fiberTarget(), x: txX(x: x), y: txY(y: y), w: txW(w: w), h: txH(h: h),
			color: txColor(color: color)
		);
	}

	## Blits an ARGB8888 native pixel buffer at [srcAddr] into the canvas at ([dstX], [dstY]) with clipping and src-over alpha blending.
	Function is blitArgb(Int is dstX, Int is dstY, Int is srcAddr, Int is srcW, Int is srcH){
		FiberBlit:blitArgb(
			target: fiberTarget(), dstX: dstX, dstY: dstY, srcAddr: srcAddr, srcW: srcW, srcH: srcH
		);
	}

	## Blits and scales an ARGB8888 pixel buffer at [srcAddr] ([srcW]x[srcH]) into logical rect ([x], [y], [w], [h]),
	## applying active visual transforms and clipping allocation to the visible canvas viewport.
	Function is blitArgbScaled(Int is x, Int is y, Int is w, Int is h, Int is srcAddr, Int is srcW, Int is srcH){
		if { srcAddr == 0 || srcW <= 0 || srcH <= 0 || w <= 0 || h <= 0 } then { return; }
		local Int is dx: txX(x: x);
		local Int is dy: txY(y: y);
		local Int is dw: txW(w: w);
		local Int is dh: txH(h: h);
		if { dw <= 0 || dh <= 0 } then { return; }
		if { dw == srcW && dh == srcH } then {
			blitArgb(dstX: dx, dstY: dy, srcAddr: srcAddr, srcW: srcW, srcH: srcH);
			return;
		}
		local Int is cw: canvas:width;
		local Int is ch: canvas:height;
		local Int is x0: if({ dx < 0 }, { 0 }, { dx });
		local Int is y0: if({ dy < 0 }, { 0 }, { dy });
		local Int is x1: if({ dx + dw > cw }, { cw }, { dx + dw });
		local Int is y1: if({ dy + dh > ch }, { ch }, { dy + dh });
		local Int is clipW: x1 - x0;
		local Int is clipH: y1 - y0;
		if { clipW <= 0 || clipH <= 0 } then { return; }
		local PixelCanvas is scaled: (width: clipW, height: clipH);
		local Int is dstAddr: scaled:pixelsAddr();
		if { dstAddr == 0 } then {
			scaled:dispose();
			return;
		}
		local Int is py: 0;
		while { py < clipH } {
			local Int is srcY: ((y0 + py - dy) * srcH) / dh;
			if { srcY < 0 } then { srcY: 0; }
			if { srcY >= srcH } then { srcY: srcH - 1; }
			local Int is srcRow: srcY * srcW;
			local Int is dstRow: py * clipW;
			local Int is px: 0;
			while { px < clipW } {
				local Int is srcX: ((x0 + px - dx) * srcW) / dw;
				if { srcX < 0 } then { srcX: 0; }
				if { srcX >= srcW } then { srcX: srcW - 1; }
				local Int is col: Mem:loadI32(ptr: srcAddr, byteOffset: (srcRow + srcX) * 4);
				Mem:storeI32(ptr: dstAddr, byteOffset: (dstRow + px) * 4, val: col);
				px: px + 1;
			}
			py: py + 1;
		}
		blitArgb(dstX: x0, dstY: y0, srcAddr: dstAddr, srcW: clipW, srcH: clipH);
		scaled:dispose();
	}

	local Function of Int is scaleColorAlpha(Int is color, Float is cov){
		return FiberBlend:scaleAlpha(color: color, cov: cov);
	}

	## Draws an outline around ([x], [y], [w], [h]), antialiasing fractional thickness from the inside.
	Function is strokeRectF(Int is x, Int is y, Int is w, Int is h, Int is color, Float is thicknessF){
		LoomRect:strokeRectF(
			target: fiberTarget(), x: txX(x: x), y: txY(y: y), w: txW(w: w), h: txH(h: h),
			color: txColor(color: color), thicknessF: thicknessF
		);
	}

	## Draws a 1px outline around ([x], [y], [w], [h]).
	Function is strokeRect(Int is x, Int is y, Int is w, Int is h, Int is color, Int is thickness: 1){
		LoomRect:strokeRect(
			target: fiberTarget(), x: txX(x: x), y: txY(y: y), w: txW(w: w), h: txH(h: h),
			color: txColor(color: color), thickness: thickness
		);
	}

	local Function of Float is roundBoxSd(Float is px, Float is py, Float is cx, Float is cy, Float is halfW, Float is halfH, Float is r){
		return LoomRect:roundBoxSd(px: px, py: py, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: r);
	}

	## Fills a rounded rectangle with anti-aliased corners.
	Function is fillRoundRect(Int is x, Int is y, Int is w, Int is h, Int is radius, Int is color){
		LoomRect:fillRoundRect(
			target: fiberTarget(), x: txX(x: x), y: txY(y: y), w: txW(w: w), h: txH(h: h),
			radius: radius, color: txColor(color: color), quality: quality
		);
	}

	local Function is blendDirect(
		Int is pixelsPtr,
		Int is strideW,
		Int is px,
		Int is py,
		Int is cX0,
		Int is cY0,
		Int is cX1,
		Int is cY1,
		Int is srcR,
		Int is srcG,
		Int is srcB,
		Int is srcA
	){
		if { srcA <= 0 || px < cX0 || px >= cX1 || py < cY0 || py >= cY1 } then { return; }
		local Int is off: (py * strideW + px) * 4;
		if { srcA >= 255 } then {
			Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: (255 << 24) | (srcR << 16) | (srcG << 8) | srcB);
			return;
		}
		local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
		Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: blendSrcOver(dst: dst, srcA: srcA, srcR: srcR, srcG: srcG, srcB: srcB));
	}

	local Function is blendFastFxPixel(
		Int is pixelsPtr, Int is strideW,
		Int is px, Int is py,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is aR, Int is aG, Int is aB, Int is aA,
		Int is bR, Int is bG, Int is bB, Int is bA,
		Float is bri, Float is t, Float is cov
	){
		local Int is mr: (aR as Float + ((bR - aR) as Float) * t + 0.5) as Int;
		local Int is mg: (aG as Float + ((bG - aG) as Float) * t + 0.5) as Int;
		local Int is mb: (aB as Float + ((bB - aB) as Float) * t + 0.5) as Int;
		local Int is ma: (aA as Float + ((bA - aA) as Float) * t + 0.5) as Int;
		if { bri > 0.0 } then {
			local Float is amt: if({ bri > 1.0 }, { 1.0 }, { bri });
			mr: mr + (((255 - mr) as Float) * amt + 0.5) as Int;
			mg: mg + (((255 - mg) as Float) * amt + 0.5) as Int;
			mb: mb + (((255 - mb) as Float) * amt + 0.5) as Int;
		} else { if { bri < 0.0 } then {
			local Float is amt: if({ bri < -1.0 }, { 1.0 }, { 0.0 - bri });
			local Float is keep: 1.0 - amt;
			mr: ((mr as Float) * keep + 0.5) as Int;
			mg: ((mg as Float) * keep + 0.5) as Int;
			mb: ((mb as Float) * keep + 0.5) as Int;
		} }
		local Int is ab: if({ cov >= 1.0 }, { ma }, { (((ma as Float) * cov) + 0.5) as Int });
		blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: mr, srcG: mg, srcB: mb, srcA: ab);
	}

	local Function is blendShadowCorner4Way(
		Int is pixelsPtr, Int is strideW,
		Int is sx, Int is sy, Int is w, Int is h, Int is blur,
		Int is dx, Int is dy,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is srcR, Int is srcG, Int is srcB, Int is baseA,
		Float is u
	){
		if { u <= 0.0 } then { return; }
		local Float is smooth: u * u * (3.0 - 2.0 * u);
		local Int is ab: (((baseA as Float) * smooth) + 0.5) as Int;
		if { ab <= 0 } then { return; }
		local Int is lx: sx - blur + dx;
		local Int is rx: sx + w + blur - 1 - dx;
		local Int is ty: sy - blur + dy;
		local Int is by: sy + h + blur - 1 - dy;
		blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: lx, py: ty, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab);
		blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: rx, py: ty, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab);
		blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: lx, py: by, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab);
		blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: rx, py: by, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab);
	}

	local Function is fillStyledRows(
		Int is pixelsPtr,
		Int is strideW,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is yStart,
		Int is yEnd,
		Int is cX0,
		Int is cY0,
		Int is cX1,
		Int is cY1,
		Int is r,
		<<FillStyle>> is fill
	){
		fill:renderRows(pixelsPtr: pixelsPtr, strideW: strideW, x: x, y: y, w: w, h: h, yStart: yStart, yEnd: yEnd, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r);
	}

	## Pushes a pattern scroll offset ([dx], [dy]) onto the stack so procedural fills move with scrolled content.
	Function is pushPatternOffset(Int is dx, Int is dy){
		patStackX:add(item: patOffX);
		patStackY:add(item: patOffY);
		patOffX: patOffX + dx;
		patOffY: patOffY + dy;
	}

	## Restores the previous pattern scroll offset from the stack.
	Function is popPatternOffset(){
		local Int is n: patStackX:length();
		if { n <= 0 } then { return; }
		patOffX: patStackX:get(index: n - 1);
		patOffY: patStackY:get(index: n - 1);
		patStackX:removeAt(index: n - 1);
		patStackY:removeAt(index: n - 1);
	}

	local Function of Int is getOrBuildPatternChunk(FillStyle is fill, String is baseKey, Int is chunkX, Int is chunkY){
		local String is key: "{{baseKey}}|{{chunkX}}|{{chunkY}}";
		DrawContext:fillTexLock:lock();
		local Int is i: 0;
		while { i < DrawContext:fillTexKeys:length() } {
			if { DrawContext:fillTexKeys:get(index: i) == key } then {
				local Int is hitPtr: DrawContext:fillTexPtr:get(index: i);
				DrawContext:fillTexPins:set(index: i, item: DrawContext:fillTexPins:get(index: i, default: 0) + 1);
				DrawContext:fillTexLock:unlock();
				return hitPtr;
			}
			i: i + 1;
		}
		DrawContext:fillTexLock:unlock();

		local Int is chunkSize: 256;
		local Int is originX: 0 - chunkX * chunkSize;
		local Int is originY: 0 - chunkY * chunkSize;
		local Int is texPtr: Mem:alloc(bytes: chunkSize * chunkSize * 4);
		local <<FillStyle>> is roFill: fill;
		local Array of RowSlice is strips: RowSlice:split(pixelsPtr: texPtr, strideW: chunkSize, width: chunkSize, height: chunkSize, chunks: 4);
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _err){ return false; },
			body: local Function(ThreadScope is scope){
				local Int is si: 0;
				while { si < strips:length() } {
					local RowSlice is strip: strips:get(index: si);
					scope:spawn(task: local Function(){
						roFill:renderRows(
							pixelsPtr: strip:pixelsPtr,
							strideW: strip:strideW,
							x: originX,
							y: originY,
							w: strip:width,
							h: strip:height,
							yStart: strip:yStart,
							yEnd: strip:yEnd,
							cX0: 0,
							cY0: 0,
							cX1: strip:width,
							cY1: strip:height,
							r: 0
						);
					});
					si: si + 1;
				}
			}
		);

		DrawContext:fillTexLock:lock();
		local Int is j: 0;
		while { j < DrawContext:fillTexKeys:length() } {
			if { DrawContext:fillTexKeys:get(index: j) == key } then {
				local Int is existingPtr: DrawContext:fillTexPtr:get(index: j);
				DrawContext:fillTexPins:set(index: j, item: DrawContext:fillTexPins:get(index: j, default: 0) + 1);
				DrawContext:fillTexLock:unlock();
				if { texPtr != 0 } then { Mem:free(ptr: texPtr); }
				return existingPtr;
			}
			j: j + 1;
		}
		local Boolean is canEvict: true;
		while { canEvict && DrawContext:fillTexPtr:length() >= 256 } {
			local Int is evictIdx: -1;
			local Int is ei: 0;
			while { ei < DrawContext:fillTexPins:length() && evictIdx < 0 } {
				if { DrawContext:fillTexPins:get(index: ei, default: 0) <= 0 } then {
					evictIdx: ei;
				}
				ei: ei + 1;
			}
			if { evictIdx < 0 } then {
				canEvict: false;
			} else {
				local Int is oldPtr: DrawContext:fillTexPtr:get(index: evictIdx);
				if { oldPtr != 0 } then { Mem:free(ptr: oldPtr); }
				DrawContext:fillTexKeys:removeAt(index: evictIdx);
				DrawContext:fillTexPtr:removeAt(index: evictIdx);
				DrawContext:fillTexPins:removeAt(index: evictIdx);
			}
		}
		DrawContext:fillTexKeys:add(item: key);
		DrawContext:fillTexPtr:add(item: texPtr);
		DrawContext:fillTexPins:add(item: 1);
		DrawContext:fillTexLock:unlock();
		return texPtr;
	}

	local Function is releasePatternChunks(Int is chunkGridPtr, Int is count){
		if { chunkGridPtr == 0 || count <= 0 } then { return; }
		DrawContext:fillTexLock:lock();
		local Int is ci: 0;
		while { ci < count } {
			local Int is cp: Mem:loadI64(ptr: chunkGridPtr, byteOffset: ci * 8);
			if { cp != 0 } then {
				local Int is k: 0;
				while { k < DrawContext:fillTexPtr:length() } {
					if { DrawContext:fillTexPtr:get(index: k) == cp } then {
						local Int is p: DrawContext:fillTexPins:get(index: k, default: 0);
						if { p > 0 } then { DrawContext:fillTexPins:set(index: k, item: p - 1); }
						k: DrawContext:fillTexPtr:length();
					} else {
						k: k + 1;
					}
				}
			}
			ci: ci + 1;
		}
		DrawContext:fillTexLock:unlock();
	}

	local Function is blitChunkRows(
		Int is pixelsPtr, Int is chunkGridPtr, Int is minChunkX, Int is minChunkY, Int is gridW,
		Int is strideW,
		Int is x, Int is y, Int is w, Int is h,
		Int is yStart, Int is yEnd,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is r,
		Int is offX, Int is offY
	){
		local Float is halfW: (w as Float) * 0.5;
		local Float is halfH: (h as Float) * 0.5;
		local Float is cx: (x as Float) + halfW;
		local Float is cy: (y as Float) + halfH;
		local Float is rf: r as Float;
		local Int is py: yStart;
		while { py < yEnd } {
			local Int is rowOff: py * strideW;
			local Int is wy: py + offY;
			local Int is chunkY: wy >> 8;
			local Int is localY: wy & 255;
			local Int is chunkRowOff: (chunkY - minChunkY) * gridW;
			local Int is texRow: localY << 8;
			local Int is px: cX0;
			while { px < cX1 } {
				local Int is wx: px + offX;
				local Int is chunkX: wx >> 8;
				local Int is chunkPtr: Mem:loadI64(ptr: chunkGridPtr, byteOffset: (chunkRowOff + (chunkX - minChunkX)) * 8);
				local Int is spanEnd: px + (256 - (wx & 255));
				if { spanEnd > cX1 } then { spanEnd: cX1; }
				while { px < spanEnd } {
					local Float is cov: 1.0;
					if { r > 0 } then {
						local Float is sd: roundBoxSd(px: (px as Float) + 0.5, py: (py as Float) + 0.5, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
						cov: Math:clamp01(val: 0.5 - sd);
					}
					if { cov > 0.0 } then {
						local Int is localX: (px + offX) & 255;
						local Int is argb: Mem:loadI32(ptr: chunkPtr, byteOffset: (texRow | localX) * 4);
						local Int is sa: (argb >> 24) & 255;
						local Int is off: (rowOff + px) * 4;
						if { cov >= 1.0 && sa == 255 } then {
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: argb);
						} else {
							local Int is ab: (((sa as Float) * cov) + 0.5) as Int;
							blendDirect(
								pixelsPtr: pixelsPtr,
								strideW: strideW,
								px: px,
								py: py,
								cX0: cX0,
								cY0: cY0,
								cX1: cX1,
								cY1: cY1,
								srcR: (argb >> 16) & 255,
								srcG: (argb >> 8) & 255,
								srcB: argb & 255,
								srcA: ab
							);
						}
					}
					px: px + 1;
				}
			}
			py: py + 1;
		}
	}

	## Fills a rounded rectangle using a [FillStyle] (solid, linear, radial, or chunked procedural texture + color effects).
	Function is fillRoundRectStyled(Int is x, Int is y, Int is w, Int is h, Int is radius, FillStyle is fill){
		if { w <= 0 || h <= 0 } then { return; }
		if { fill:isSolid() } then {
			fillRoundRect(x: x, y: y, w: w, h: h, radius: radius, color: fill:applyEffects(c: fill:baseColorA()):toArgb());
			return;
		}
		local Int is sx: txX(x: x);
		local Int is sy: txY(y: y);
		local Int is sw: txW(w: w);
		local Int is sh: txH(h: h);
		local Int is sr: txW(w: radius);
		if { sw <= 0 || sh <= 0 } then { return; }
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 } then { return; }
		local Int is strideW: canvas:width;
		local Int is cX0: if({ sx < 0 }, { 0 }, { sx });
		local Int is cY0: if({ sy < 0 }, { 0 }, { sy });
		local Int is cX1: if({ sx + sw > strideW }, { strideW }, { sx + sw });
		local Int is cY1: if({ sy + sh > canvas:height }, { canvas:height }, { sy + sh });
		if { hasClip } then {
			if { cX0 < clipX } then { cX0: clipX; }
			if { cY0 < clipY } then { cY0: clipY; }
			if { cX1 > clipX + clipW } then { cX1: clipX + clipW; }
			if { cY1 > clipY + clipH } then { cY1: clipY + clipH; }
		}
		if { cX1 <= cX0 || cY1 <= cY0 } then { return; }
		local Int is maxR: if({ sw < sh }, { sw / 2 }, { sh / 2 });
		local Int is r: if({ sr > maxR }, { maxR }, { if({ sr < 0 }, { 0 }, { sr }) });

		local Int is spanH: cY1 - cY0;
		local Int is area: (cX1 - cX0) * spanH;
		if { fill:isScreenSpace() } then {
			local Int is offX: patOffX;
			local Int is offY: patOffY;
			local Int is minChunkX: (cX0 + offX) >> 8;
			local Int is maxChunkX: (cX1 - 1 + offX) >> 8;
			local Int is minChunkY: (cY0 + offY) >> 8;
			local Int is maxChunkY: (cY1 - 1 + offY) >> 8;
			local Int is gridW: maxChunkX - minChunkX + 1;
			local Int is gridH: maxChunkY - minChunkY + 1;
			if { gridW <= 0 || gridH <= 0 } then { return; }
			local Int is gridCount: gridW * gridH;
			local Int is chunkGridPtr: Mem:alloc(bytes: gridCount * 8);
			local String is baseKey: fill:cacheKey();
			local Int is cy: minChunkY;
			while { cy <= maxChunkY } {
				local Int is cxIdx: minChunkX;
				while { cxIdx <= maxChunkX } {
					local Int is cp: getOrBuildPatternChunk(fill: fill, baseKey: baseKey, chunkX: cxIdx, chunkY: cy);
					Mem:storeI64(ptr: chunkGridPtr, byteOffset: ((cy - minChunkY) * gridW + (cxIdx - minChunkX)) * 8, val: cp);
					cxIdx: cxIdx + 1;
				}
				cy: cy + 1;
			}
			if { area >= 16384 && spanH >= 16 } then {
				local Array of RowSlice is strips: RowSlice:split(pixelsPtr: pixelsPtr, strideW: strideW, width: sw, height: spanH, chunks: 4);
				ThreadScope:open(
					onError: local Function of Boolean(SpecError is _err){ return false; },
					body: local Function(ThreadScope is scope){
						local Int is si: 0;
						while { si < strips:length() } {
							local RowSlice is strip: strips:get(index: si);
							scope:spawn(task: local Function(){
								local DrawContext is wCtx: (canvas: PixelCanvas:EMPTY);
								wCtx:blitChunkRows(
									pixelsPtr: strip:pixelsPtr, chunkGridPtr: chunkGridPtr, minChunkX: minChunkX,
									minChunkY: minChunkY, gridW: gridW, strideW: strip:strideW,
									x: sx, y: sy, w: sw, h: sh, yStart: cY0 + strip:yStart, yEnd: cY0 + strip:yEnd,
									cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r, offX: offX, offY: offY
								);
							});
							si: si + 1;
						}
					}
				);
				releasePatternChunks(chunkGridPtr: chunkGridPtr, count: gridCount);
				Mem:free(ptr: chunkGridPtr);
				return;
			}
			blitChunkRows(
				pixelsPtr: pixelsPtr, chunkGridPtr: chunkGridPtr, minChunkX: minChunkX,
				minChunkY: minChunkY, gridW: gridW, strideW: strideW,
				x: sx, y: sy, w: sw, h: sh, yStart: cY0, yEnd: cY1,
				cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r, offX: offX, offY: offY
			);
			releasePatternChunks(chunkGridPtr: chunkGridPtr, count: gridCount);
			Mem:free(ptr: chunkGridPtr);
			return;
		}
		if { area >= 16384 && spanH >= 16 } then {
			local <<FillStyle>> is roFill: fill;
			local Array of RowSlice is strips: RowSlice:split(pixelsPtr: pixelsPtr, strideW: strideW, width: sw, height: spanH, chunks: 4);
			ThreadScope:open(
				onError: local Function of Boolean(SpecError is _err){ return false; },
				body: local Function(ThreadScope is scope){
					local Int is si: 0;
					while { si < strips:length() } {
						local RowSlice is strip: strips:get(index: si);
						scope:spawn(task: local Function(){
							roFill:renderRows(
								pixelsPtr: strip:pixelsPtr, strideW: strip:strideW, x: sx, y: sy, w: sw, h: sh,
								yStart: cY0 + strip:yStart, yEnd: cY0 + strip:yEnd,
								cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r
							);
						});
						si: si + 1;
					}
				}
			);
			return;
		}
		fillStyledRows(
			pixelsPtr: pixelsPtr, strideW: strideW, x: sx, y: sy, w: sw, h: sh,
			yStart: cY0, yEnd: cY1, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r, fill: fill
		);
	}

	## Strokes a rounded rectangle with anti-aliased corners, optionally using separate [topLeftColor] and [botRightColor].
	Function is strokeRoundRectSplit(
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is radius,
		Int is topLeftColor,
		Int is botRightColor,
		Int is thickness: 1,
		Float is thicknessF: -1.0
	){
		local Float is tRaw: if({ thicknessF >= 0.0 }, { thicknessF }, { thickness as Float });
		if { w <= 0 || h <= 0 || tRaw <= 0.0 } then { return; }
		local Int is halfMin: if({ w < h }, { w / 2 }, { h / 2 });
		local Float is halfMinF: halfMin as Float;
		local Float is tF: if({ tRaw > halfMinF }, { halfMinF }, { tRaw });
		local Int is t: toInt(value: tF);
		local Float is tFrac: tF - (t as Float);
		local Int is tCeil: if({ tFrac > 0.001 }, { t + 1 }, { t });
		if { tCeil > halfMin } then { tCeil: halfMin; }
		if { radius <= 0 && topLeftColor == botRightColor } then {
			strokeRectF(x: x, y: y, w: w, h: h, color: topLeftColor, thicknessF: tF);
			return;
		}
		if { radius <= 0 } then {
			local Int is tDraw: if({ t < 1 }, { 1 }, { t });
			local Int is tlUse: if({ t < 1 }, { scaleColorAlpha(color: topLeftColor, cov: tFrac) }, { topLeftColor });
			local Int is brUse: if({ t < 1 }, { scaleColorAlpha(color: botRightColor, cov: tFrac) }, { botRightColor });
			fillRect(x: x, y: y, w: w - tDraw, h: tDraw, color: tlUse);
			fillRect(x: x, y: y + tDraw, w: tDraw, h: h - tDraw, color: tlUse);
			fillRect(x: x + tDraw, y: y + h - tDraw, w: w - tDraw, h: tDraw, color: brUse);
			fillRect(x: x + w - tDraw, y: y + tDraw, w: tDraw, h: h - 2 * tDraw, color: brUse);
			local Int is mdy: 0;
			while { mdy < tDraw } {
				local Int is mdx: 0;
				while { mdx < tDraw } {
					fillRect(x: x + w - tDraw + mdx, y: y + mdy, w: 1, h: 1, color: if({ mdx + mdy < tDraw }, { tlUse }, { brUse }));
					fillRect(x: x + mdx, y: y + h - tDraw + mdy, w: 1, h: 1, color: if({ mdx + mdy < tDraw }, { tlUse }, { brUse }));
					mdx: mdx + 1;
				}
				mdy: mdy + 1;
			}
			return;
		}
		local Int is r: if({ radius > halfMin }, { halfMin }, { radius });
		local Int is box: if({ r > tCeil }, { r }, { tCeil });
		if { w > 2 * box } then {
			if { t > 0 } then {
				fillRect(x: x + box, y: y, w: w - 2 * box, h: t, color: topLeftColor);
				fillRect(x: x + box, y: y + h - t, w: w - 2 * box, h: t, color: botRightColor);
			}
			if { tFrac > 0.001 && h > t * 2 } then {
				local Int is tlAA: scaleColorAlpha(color: topLeftColor, cov: tFrac);
				local Int is brAA: scaleColorAlpha(color: botRightColor, cov: tFrac);
				if { tlAA != 0 } then { fillRect(x: x + box, y: y + t, w: w - 2 * box, h: 1, color: tlAA); }
				if { brAA != 0 } then { fillRect(x: x + box, y: y + h - 1 - t, w: w - 2 * box, h: 1, color: brAA); }
			}
		}
		if { h > 2 * box } then {
			if { t > 0 } then {
				fillRect(x: x, y: y + box, w: t, h: h - 2 * box, color: topLeftColor);
				fillRect(x: x + w - t, y: y + box, w: t, h: h - 2 * box, color: botRightColor);
			}
			if { tFrac > 0.001 && w > t * 2 } then {
				local Int is tlAA: scaleColorAlpha(color: topLeftColor, cov: tFrac);
				local Int is brAA: scaleColorAlpha(color: botRightColor, cov: tFrac);
				if { tlAA != 0 } then { fillRect(x: x + t, y: y + box, w: 1, h: h - 2 * box, color: tlAA); }
				if { brAA != 0 } then { fillRect(x: x + w - 1 - t, y: y + box, w: 1, h: h - 2 * box, color: brAA); }
			}
		}

		local Color is tlC: Color:fromArgb(argb: topLeftColor);
		local Color is brC: Color:fromArgb(argb: botRightColor);
		local Int is tlA: tlC:alpha();
		local Int is brA: brC:alpha();
		local Float is rf: r as Float;
		local Float is inRf: rf - tF;
		local Float is halfPi: pi() * 0.5;
		local Int is dy: 0;
		while { dy < box } {
			local Float is cyf: rf - 0.5 - (dy as Float);
			local Int is dx: 0;
			while { dx < box } {
				paintSplitCornerPixel(
					x: x,
					y: y,
					w: w,
					h: h,
					dx: dx,
					dy: dy,
					r: r,
					t: t,
					rf: rf,
					inRf: inRf,
					tF: tF,
					halfPi: halfPi,
					cyf: cyf,
					topLeftColor: topLeftColor,
					botRightColor: botRightColor,
					tlC: tlC,
					brC: brC,
					tlA: tlA,
					brA: brA
				);
				dx: dx + 1;
			}
			dy: dy + 1;
		}
	}

	local Function is paintSplitCornerPixel(
		Int is x, Int is y, Int is w, Int is h, Int is dx, Int is dy, Int is r, Int is t,
		Float is rf, Float is inRf, Float is tF, Float is halfPi, Float is cyf,
		Int is topLeftColor, Int is botRightColor, Color is tlC, Color is brC, Int is tlA, Int is brA
	){
		local Float is cxf: rf - 0.5 - (dx as Float);
		local Float is outerCov: 1.0;
		if { dx < r && dy < r } then {
			local Float is dOut: sqrt(value: cxf * cxf + cyf * cyf);
			outerCov: Math:clamp01(val: rf - dOut + 0.5);
		}
		local Float is innerCov: 1.0;
		if { dx >= t && dy >= t } then {
			if { rf > tF } then {
				local Float is dIn: sqrt(value: cxf * cxf + cyf * cyf);
				innerCov: Math:clamp01(val: dIn - inRf + 0.5);
			} else {
				local Float is covX: Math:clamp01(val: tF - (dx as Float));
				local Float is covY: Math:clamp01(val: tF - (dy as Float));
				innerCov: Math:max(a: covX, b: covY);
			}
		}
		local Float is cov: if({ outerCov < innerCov }, { outerCov }, { innerCov });
		if { cov <= 0.0 } then { return; }
		local Int is abTL: (((tlA as Float) * cov) + 0.5) as Int;
		if { abTL > 0 } then {
			local Int is colTL: if({ abTL >= tlA }, { topLeftColor }, { tlC:withAlphaByte(a: abTL):toArgb() });
			fillRect(x: x + dx, y: y + dy, w: 1, h: 1, color: colTL);
		}
		local Int is abBR: (((brA as Float) * cov) + 0.5) as Int;
		if { abBR > 0 } then {
			local Int is colBR: if({ abBR >= brA }, { botRightColor }, { brC:withAlphaByte(a: abBR):toArgb() });
			fillRect(x: x + w - 1 - dx, y: y + h - 1 - dy, w: 1, h: 1, color: colBR);
		}
		if { topLeftColor == botRightColor } then {
			if { abTL > 0 } then {
				local Int is colSame: if({ abTL >= tlA }, { topLeftColor }, { tlC:withAlphaByte(a: abTL):toArgb() });
				fillRect(x: x + w - 1 - dx, y: y + dy, w: 1, h: 1, color: colSame);
				fillRect(x: x + dx, y: y + h - 1 - dy, w: 1, h: 1, color: colSame);
			}
			return;
		}
		local Float is cxPos: if({ cxf > 0.0 }, { cxf }, { 0.0 });
		local Float is cyPos: if({ cyf > 0.0 }, { cyf }, { 0.0 });
		local Float is tMixTR: Math:clamp01(val: atan2(y: cxPos, x: cyPos) / halfPi);
		local Color is trC: tlC:mix(other: brC, t: tMixTR);
		local Int is abTR: (((trC:alpha() as Float) * cov) + 0.5) as Int;
		if { abTR > 0 } then {
			fillRect(x: x + w - 1 - dx, y: y + dy, w: 1, h: 1, color: trC:withAlphaByte(a: abTR):toArgb());
		}
		local Float is tMixBL: Math:clamp01(val: atan2(y: cyPos, x: cxPos) / halfPi);
		local Color is blC: tlC:mix(other: brC, t: tMixBL);
		local Int is abBL: (((blC:alpha() as Float) * cov) + 0.5) as Int;
		if { abBL > 0 } then {
			fillRect(x: x + dx, y: y + h - 1 - dy, w: 1, h: 1, color: blC:withAlphaByte(a: abBL):toArgb());
		}
	}

	## Strokes a rounded rectangle outline with anti-aliased corners.
	Function is strokeRoundRect(Int is x, Int is y, Int is w, Int is h, Int is radius, Int is color, Int is thickness: 1, Float is thicknessF: -1.0){
		strokeRoundRectSplit(x: x, y: y, w: w, h: h, radius: radius, topLeftColor: color, botRightColor: color, thickness: thickness, thicknessF: thicknessF);
	}

	## Draws a soft drop shadow for a rounded rectangle with offset, spread, and blur radius (9-slice + 4-way symmetric corner SDF).
	Function is drawShadow(
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is radius: 0,
		Int is offsetX: 0,
		Int is offsetY: 4,
		Int is blurRadius: 8,
		Int is color: 1426063360,
		Int is spread: 0
	){
		LoomShadow:drawShadow(
			target: fiberTarget(), x: txX(x: x), y: txY(y: y), w: txW(w: w), h: txH(h: h),
			radius: radius, offsetX: offsetX, offsetY: offsetY, blurRadius: blurRadius,
			color: txColor(color: color), spread: spread
		);
	}

	## Draws a soft inner shadow clipped inside a rounded rectangle with offset and blur radius.
	Function is drawInnerShadow(
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is radius: 0,
		Int is offsetX: 0,
		Int is offsetY: 2,
		Int is blurRadius: 6,
		Int is color: 1426063360
	){
		if { w <= 0 || h <= 0 || color == 0 } then { return; }
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 } then { return; }
		local Int is strideW: canvas:width;
		local Int is cX0: if({ x < 0 }, { 0 }, { x });
		local Int is cY0: if({ y < 0 }, { 0 }, { y });
		local Int is cX1: if({ x + w > strideW }, { strideW }, { x + w });
		local Int is cY1: if({ y + h > canvas:height }, { canvas:height }, { y + h });
		if { hasClip } then {
			if { cX0 < clipX } then { cX0: clipX; }
			if { cY0 < clipY } then { cY0: clipY; }
			if { cX1 > clipX + clipW } then { cX1: clipX + clipW; }
			if { cY1 > clipY + clipH } then { cY1: clipY + clipH; }
		}
		if { cX1 <= cX0 || cY1 <= cY0 } then { return; }

		local Int is blur: if({ blurRadius < 0 }, { 0 }, { blurRadius });
		local Int is maxR: if({ w < h }, { w / 2 }, { h / 2 });
		local Int is r: if({ radius > maxR }, { maxR }, { if({ radius < 0 }, { 0 }, { radius }) });
		local Color is baseC: Color:fromArgb(argb: color);
		local Int is srcR: baseC:red();
		local Int is srcG: baseC:green();
		local Int is srcB: baseC:blue();
		local Int is baseA: baseC:alpha();
		if { baseA <= 0 } then { return; }
		local Float is halfW: (w as Float) * 0.5;
		local Float is halfH: (h as Float) * 0.5;
		local Float is cx: (x as Float) + halfW;
		local Float is cy: (y as Float) + halfH;
		local Float is rf: r as Float;
		local Float is blurF: if({ blur > 0 }, { blur as Float }, { 1.0 });
		local Float is ox: offsetX as Float;
		local Float is oy: offsetY as Float;

		local Int is absOx: if({ offsetX < 0 }, { 0 - offsetX }, { offsetX });
		local Int is absOy: if({ offsetY < 0 }, { 0 - offsetY }, { offsetY });
		local Int is insetX: blur + r + absOx + 1;
		local Int is insetY: blur + r + absOy + 1;
		local Int is coreX: x + insetX;
		local Int is coreY: y + insetY;
		local Int is coreW: w - 2 * insetX;
		local Int is coreH: h - 2 * insetY;

		local Int is py: cY0;
		while { py < cY1 } {
			local Int is px: cX0;
			while { px < cX1 } {
				if { coreW > 0 && coreH > 0 && px >= coreX && px < coreX + coreW && py >= coreY && py < coreY + coreH } then {
					px: coreX + coreW;
				} else {
					local Float is pxf: (px as Float) + 0.5;
					local Float is pyf: (py as Float) + 0.5;
					local Float is sdShape: roundBoxSd(px: pxf, py: pyf, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
					local Float is shapeCov: Math:clamp01(val: 0.5 - sdShape);
					if { shapeCov > 0.0 } then {
						local Float is sdShift: roundBoxSd(px: pxf - ox, py: pyf - oy, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
						local Float is u: innerShadowFactor(sdShift: sdShift, blur: blur, blurF: blurF);
						if { u > 0.0 } then {
							local Float is smooth: u * u * (3.0 - 2.0 * u);
							local Int is ab: (((baseA as Float) * smooth * shapeCov) + 0.5) as Int;
							blendDirect(
								pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py,
								cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
								srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab
							);
						}
					}
					px: px + 1;
				}
			}
			py: py + 1;
		}
	}

	local Function of Float is innerShadowFactor(Float is sdShift, Int is blur, Float is blurF){
		return LoomShadow:innerShadowFactor(sdShift: sdShift, blur: blur, blurF: blurF);
	}

	## Draws a styled box with optional drop shadow, inner shadow, background fill, corner radius, and border style (single/double/bevel/groove/inset/outset).
	Function is drawStyledBox(
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is bgColor,
		Int is borderColor,
		Int is thickness: 1,
		Int is radius: 0,
		StrokeStyle is style: StrokeStyle:SINGLE,
		Int is shadowOffsetX: 0,
		Int is shadowOffsetY: 0,
		Int is shadowBlur: 0,
		Int is shadowColor: 1426063360,
		Int is shadowSpread: 0,
		Int is innerShadowOffsetX: 0,
		Int is innerShadowOffsetY: 0,
		Int is innerShadowBlur: 0,
		Int is innerShadowColor: 1426063360,
		Float is thicknessF: -1.0
	){
		if { w <= 0 || h <= 0 } then { return; }
		if { shadowColor != 0 && (shadowBlur > 0 || shadowOffsetX != 0 || shadowOffsetY != 0 || shadowSpread != 0) } then {
			drawShadow(
				x: x,
				y: y,
				w: w,
				h: h,
				radius: radius,
				offsetX: shadowOffsetX,
				offsetY: shadowOffsetY,
				blurRadius: shadowBlur,
				color: shadowColor,
				spread: shadowSpread
			);
		}
		local Float is tEff: if({ thicknessF >= 0.0 }, { thicknessF }, { thickness as Float });
		local Boolean is hasBorder: tEff > 0.0 && borderColor != 0 && style != StrokeStyle:NONE;
		if { bgColor != 0 } then {
			if { hasBorder && tEff >= 1.0 && w > 2 && h > 2 } then {
				local Int is bgRad: if({ radius > 1 }, { radius - 1 }, { 0 });
				fillRoundRect(x: x + 1, y: y + 1, w: w - 2, h: h - 2, radius: bgRad, color: bgColor);
			} else {
				fillRoundRect(x: x, y: y, w: w, h: h, radius: radius, color: bgColor);
			}
		}
		if { innerShadowColor != 0 && (innerShadowBlur > 0 || innerShadowOffsetX != 0 || innerShadowOffsetY != 0) } then {
			drawInnerShadow(
				x: x,
				y: y,
				w: w,
				h: h,
				radius: radius,
				offsetX: innerShadowOffsetX,
				offsetY: innerShadowOffsetY,
				blurRadius: innerShadowBlur,
				color: innerShadowColor
			);
		}
		if { !hasBorder } then { return; }
		local Color is bc: Color:fromArgb(argb: borderColor);
		local Color is whiteC: (r: 255, g: 255, b: 255);
		local Color is blackC: (r: 0, g: 0, b: 0);
		local Int is lightC: bc:mix(other: whiteC, t: 0.45):toArgb();
		local Int is darkC: bc:mix(other: blackC, t: 0.45):toArgb();
		if { style == StrokeStyle:DOUBLE } then {
			local Int is t1: if({ thickness >= 3 }, { thickness / 3 }, { 1 });
			local Int is gap: if({ thickness >= 3 }, { thickness - t1 * 2 }, { 1 });
			local Int is off: t1 + gap;
			strokeRoundRect(x: x, y: y, w: w, h: h, radius: radius, color: borderColor, thickness: t1);
			if { w > off * 2 && h > off * 2 } then {
				local Int is inR: if({ radius > off }, { radius - off }, { 0 });
				strokeRoundRect(x: x + off, y: y + off, w: w - off * 2, h: h - off * 2, radius: inR, color: borderColor, thickness: t1);
			}
			return;
		}
		if { style == StrokeStyle:BEVEL } then {
			local Int is t1: if({ thickness >= 2 }, { thickness / 2 }, { 1 });
			local Int is t2: if({ thickness - t1 > 0 }, { thickness - t1 }, { 1 });
			local Int is hiOuter: bc:mix(other: whiteC, t: 0.55):toArgb();
			local Int is loOuter: bc:mix(other: blackC, t: 0.55):toArgb();
			local Int is hiInner: bc:mix(other: whiteC, t: 0.22):toArgb();
			local Int is loInner: bc:mix(other: blackC, t: 0.22):toArgb();
			strokeRoundRectSplit(x: x, y: y, w: w, h: h, radius: radius, topLeftColor: hiOuter, botRightColor: loOuter, thickness: t1);
			if { w > t1 * 2 && h > t1 * 2 } then {
				local Int is inR: if({ radius > t1 }, { radius - t1 }, { 0 });
				strokeRoundRectSplit(x: x + t1, y: y + t1, w: w - t1 * 2, h: h - t1 * 2, radius: inR, topLeftColor: hiInner, botRightColor: loInner, thickness: t2);
			}
			return;
		}
		if { style == StrokeStyle:OUTSET } then {
			strokeRoundRectSplit(x: x, y: y, w: w, h: h, radius: radius, topLeftColor: lightC, botRightColor: darkC, thickness: thickness, thicknessF: thicknessF);
			return;
		}
		if { style == StrokeStyle:INSET } then {
			strokeRoundRectSplit(x: x, y: y, w: w, h: h, radius: radius, topLeftColor: darkC, botRightColor: lightC, thickness: thickness, thicknessF: thicknessF);
			return;
		}
		if { style == StrokeStyle:GROOVE } then {
			local Int is t1: if({ thickness >= 2 }, { thickness / 2 }, { 1 });
			local Int is t2: if({ thickness - t1 > 0 }, { thickness - t1 }, { 1 });
			strokeRoundRectSplit(x: x, y: y, w: w, h: h, radius: radius, topLeftColor: darkC, botRightColor: lightC, thickness: t1);
			if { w > t1 * 2 && h > t1 * 2 } then {
				local Int is inR: if({ radius > t1 }, { radius - t1 }, { 0 });
				strokeRoundRectSplit(x: x + t1, y: y + t1, w: w - t1 * 2, h: h - t1 * 2, radius: inR, topLeftColor: lightC, botRightColor: darkC, thickness: t2);
			}
			return;
		}
		strokeRoundRect(x: x, y: y, w: w, h: h, radius: radius, color: borderColor, thickness: thickness, thicknessF: thicknessF);
	}

	## Draws a styled box using a [FillStyle] background plus optional drop/inner shadows and styled border.
	Function is drawStyledBoxFill(
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		FillStyle is fill,
		Int is borderColor,
		Int is thickness: 1,
		Int is radius: 0,
		StrokeStyle is style: StrokeStyle:SINGLE,
		Int is shadowOffsetX: 0,
		Int is shadowOffsetY: 0,
		Int is shadowBlur: 0,
		Int is shadowColor: 1426063360,
		Int is shadowSpread: 0,
		Int is innerShadowOffsetX: 0,
		Int is innerShadowOffsetY: 0,
		Int is innerShadowBlur: 0,
		Int is innerShadowColor: 1426063360,
		Float is thicknessF: -1.0
	){
		if { w <= 0 || h <= 0 } then { return; }
		if { shadowColor != 0 && (shadowBlur > 0 || shadowOffsetX != 0 || shadowOffsetY != 0 || shadowSpread != 0) } then {
			drawShadow(
				x: x,
				y: y,
				w: w,
				h: h,
				radius: radius,
				offsetX: shadowOffsetX,
				offsetY: shadowOffsetY,
				blurRadius: shadowBlur,
				color: shadowColor,
				spread: shadowSpread
			);
		}
		local Float is tEff: if({ thicknessF >= 0.0 }, { thicknessF }, { thickness as Float });
		local Boolean is hasBorder: tEff > 0.0 && borderColor != 0 && style != StrokeStyle:NONE;
		if { hasBorder && tEff >= 1.0 && w > 2 && h > 2 } then {
			local Int is bgRad: if({ radius > 1 }, { radius - 1 }, { 0 });
			fillRoundRectStyled(x: x + 1, y: y + 1, w: w - 2, h: h - 2, radius: bgRad, fill: fill);
		} else {
			fillRoundRectStyled(x: x, y: y, w: w, h: h, radius: radius, fill: fill);
		}
		if { innerShadowColor != 0 && (innerShadowBlur > 0 || innerShadowOffsetX != 0 || innerShadowOffsetY != 0) } then {
			drawInnerShadow(
				x: x,
				y: y,
				w: w,
				h: h,
				radius: radius,
				offsetX: innerShadowOffsetX,
				offsetY: innerShadowOffsetY,
				blurRadius: innerShadowBlur,
				color: innerShadowColor
			);
		}
		drawStyledBox(
			x: x, y: y, w: w, h: h,
			bgColor: 0, borderColor: borderColor, thickness: thickness,
			radius: radius, style: style, thicknessF: thicknessF
		);
	}

	## Draws an anti-aliased line segment from ([x0], [y0]) to ([x1], [y1]) with [thickness] in pixels.
	Function is drawLine(Int is x0, Int is y0, Int is x1, Int is y1, Int is color, Float is thickness: 1.0){
		LoomLine:drawLine(
			target: fiberTarget(), x0: txX(x: x0), y0: txY(y: y0), x1: txX(x: x1), y1: txY(y: y1),
			color: txColor(color: color), thickness: thickness, quality: quality
		);
	}

	## Draws a connected polyline through ([xs], [ys]), optionally closing the loop.
	Function is drawPolyline(Array of Int is xs, Array of Int is ys, Int is color, Float is thickness: 1.0, Boolean is closed: false){
		local Int is n: xs:length();
		local Array of Int is txs: Array();
		local Array of Int is tys: Array();
		local Int is i: 0;
		while { i < n } {
			txs:add(item: txX(x: xs:get(index: i)));
			tys:add(item: txY(y: ys:get(index: i)));
			i: i + 1;
		}
		LoomLine:drawPolyline(
			target: fiberTarget(), xs: txs, ys: tys, color: txColor(color: color),
			thickness: thickness, closed: closed, quality: quality
		);
	}

	## Draws a quadratic Bezier curve from ([x0], [y0]) via ([cx], [cy]) to ([x1], [y1]).
	Function is drawQuadBezier(
		Int is x0, Int is y0, Int is cx, Int is cy, Int is x1, Int is y1,
		Int is color, Float is thickness: 1.0, Int is segments: 24
	){
		LoomCurve:drawQuadBezier(
			target: fiberTarget(),
			x0: txX(x: x0), y0: txY(y: y0), cx: txX(x: cx), cy: txY(y: cy), x1: txX(x: x1), y1: txY(y: y1),
			color: txColor(color: color), thickness: thickness, segments: segments, quality: quality
		);
	}

	## Draws a cubic Bezier curve from ([x0], [y0]) via ([cx0], [cy0]), ([cx1], [cy1]) to ([x1], [y1]).
	Function is drawCubicBezier(
		Int is x0, Int is y0, Int is cx0, Int is cy0, Int is cx1, Int is cy1, Int is x1, Int is y1,
		Int is color, Float is thickness: 1.0, Int is segments: 32
	){
		LoomCurve:drawCubicBezier(
			target: fiberTarget(),
			x0: txX(x: x0), y0: txY(y: y0), cx0: txX(x: cx0), cy0: txY(y: cy0),
			cx1: txX(x: cx1), cy1: txY(y: cy1), x1: txX(x: x1), y1: txY(y: y1),
			color: txColor(color: color), thickness: thickness, segments: segments, quality: quality
		);
	}

	## Draws a horizontal or vertical divider line using [style] ([StrokeStyle]) and optional [secondaryColor].
	Function is drawDivider(
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is color,
		Int is thickness: 1,
		StrokeStyle is style: StrokeStyle:SINGLE,
		Float is thicknessF: -1.0,
		Int is secondaryColor: 0
	){
		local Float is tEff: if({ thicknessF >= 0.0 }, { thicknessF }, { thickness as Float });
		if { w <= 0 || h <= 0 || tEff <= 0.0 || color == 0 || style == StrokeStyle:NONE } then { return; }
		local Boolean is horiz: w >= h;
		if { style == StrokeStyle:SINGLE } then {
			if { thicknessF >= 0.0 } then {
				local Int is whole: toInt(value: thicknessF);
				local Float is frac: thicknessF - (whole as Float);
				if { horiz } then {
					if { whole > 0 } then { fillRect(x: x, y: y, w: w, h: whole, color: color); }
					if { frac > 0.001 } then {
						local Int is aaCol: scaleColorAlpha(color: color, cov: frac);
						if { aaCol != 0 } then { fillRect(x: x, y: y + whole, w: w, h: 1, color: aaCol); }
					}
				} else {
					if { whole > 0 } then { fillRect(x: x, y: y, w: whole, h: h, color: color); }
					if { frac > 0.001 } then {
						local Int is aaCol: scaleColorAlpha(color: color, cov: frac);
						if { aaCol != 0 } then { fillRect(x: x + whole, y: y, w: 1, h: h, color: aaCol); }
					}
				}
				return;
			}
			fillRect(x: x, y: y, w: w, h: h, color: color);
			return;
		}
		if { style == StrokeStyle:DOTTED } then {
			local Int is dotSz: if({ horiz }, { h }, { w });
			if { dotSz < 1 } then { dotSz: 1; }
			local Int is step: dotSz * 3;
			if { step < 3 } then { step: 3; }
			if { horiz } then {
				local Int is dx: x;
				while { dx < x + w } {
					local Int is dw: if({ dx + dotSz <= x + w }, { dotSz }, { x + w - dx });
					fillRect(x: dx, y: y, w: dw, h: h, color: color);
					dx: dx + step;
				}
			} else {
				local Int is dy: y;
				while { dy < y + h } {
					local Int is dh: if({ dy + dotSz <= y + h }, { dotSz }, { y + h - dy });
					fillRect(x: x, y: dy, w: w, h: dh, color: color);
					dy: dy + step;
				}
			}
			return;
		}
		local Color is bc: Color:fromArgb(argb: color);
		local Int is lightC: bc:lighten(amount: 0.38):toArgb();
		local Int is darkC: bc:darken(amount: 0.42):toArgb();
		local Int is span: if({ horiz }, { h }, { w });
		local Int is t1: if({ span >= 2 }, { span / 2 }, { 1 });
		local Int is t2: if({ span - t1 > 0 }, { span - t1 }, { 1 });
		if { style == StrokeStyle:DOUBLE } then {
			local Int is secondCol: if({ secondaryColor != 0 }, { secondaryColor }, { color });
			if { span < 3 } then {
				fillRect(x: x, y: y, w: w, h: h, color: color);
				return;
			}
			local Int is dt: if({ span >= 3 }, { span / 3 }, { 1 });
			if { horiz } then {
				fillRect(x: x, y: y, w: w, h: dt, color: color);
				fillRect(x: x, y: y + h - dt, w: w, h: dt, color: secondCol);
			} else {
				fillRect(x: x, y: y, w: dt, h: h, color: color);
				fillRect(x: x + w - dt, y: y, w: dt, h: h, color: secondCol);
			}
			return;
		}
		local Int is hiCol: if({ secondaryColor != 0 }, { color }, { lightC });
		local Int is loCol: if({ secondaryColor != 0 }, { secondaryColor }, { darkC });
		local Int is firstC: if({ style == StrokeStyle:BEVEL || style == StrokeStyle:OUTSET }, { hiCol }, { loCol });
		local Int is secondC: if({ style == StrokeStyle:BEVEL || style == StrokeStyle:OUTSET }, { loCol }, { hiCol });
		if { span < 2 } then {
			fillRect(x: x, y: y, w: w, h: h, color: firstC);
			return;
		}
		if { horiz } then {
			fillRect(x: x, y: y, w: w, h: t1, color: firstC);
			fillRect(x: x, y: y + t1, w: w, h: t2, color: secondC);
		} else {
			fillRect(x: x, y: y, w: t1, h: h, color: firstC);
			fillRect(x: x + t1, y: y, w: t2, h: h, color: secondC);
		}
	}

	local Function is plotClipped(Int is x, Int is y, Int is color){
		FiberBlend:plotClipped(target: fiberTarget(), px: x, py: y, color: color);
	}

	## Fills a solid circle centered at ([cx], [cy]) with radius [r].
	Function is fillCircle(Int is cx, Int is cy, Int is r, Int is color){
		LoomCurve:fillCircle(
			target: fiberTarget(), cx: txX(x: cx), cy: txY(y: cy), r: txW(w: r), color: txColor(color: color), quality: quality
		);
	}

	## Draws a 1px circle outline centered at ([cx], [cy]) with radius [r].
	Function is strokeCircle(Int is cx, Int is cy, Int is r, Int is color){
		LoomCurve:strokeCircle(
			target: fiberTarget(), cx: txX(x: cx), cy: txY(y: cy), r: txW(w: r), color: txColor(color: color), quality: quality
		);
	}

	## Fills a solid ellipse centered at ([cx], [cy]) with radii ([rx], [ry]).
	Function is fillEllipse(Int is cx, Int is cy, Int is rx, Int is ry, Int is color){
		LoomCurve:fillEllipse(
			target: fiberTarget(), cx: txX(x: cx), cy: txY(y: cy), rx: txW(w: rx), ry: txH(h: ry),
			color: txColor(color: color), quality: quality
		);
	}

	## Draws an ellipse outline centered at ([cx], [cy]) with radii ([rx], [ry]).
	Function is strokeEllipse(Int is cx, Int is cy, Int is rx, Int is ry, Int is color, Float is thickness: 1.0){
		local Float is t: if({ hasVisual }, { thickness * ((visScaleX + visScaleY) * 0.5) }, { thickness });
		LoomCurve:strokeEllipse(
			target: fiberTarget(), cx: txX(x: cx), cy: txY(y: cy), rx: txW(w: rx), ry: txH(h: ry),
			color: txColor(color: color), thickness: t, quality: quality
		);
	}

	## Fills a closed polygon defined by ([xs], [ys]) using the even-odd rule.
	Function is fillPolygon(Array of Int is xs, Array of Int is ys, Int is color){
		local Int is n: xs:length();
		local Array of Int is txs: Array();
		local Array of Int is tys: Array();
		local Int is i: 0;
		while { i < n } {
			txs:add(item: txX(x: xs:get(index: i)));
			tys:add(item: txY(y: ys:get(index: i)));
			i: i + 1;
		}
		LoomPolygon:fillPolygon(target: fiberTarget(), xs: txs, ys: tys, color: txColor(color: color));
	}

	## Fills an axis-aligned ellipse using a [FillStyle].
	Function is fillEllipseStyled(Int is cx, Int is cy, Int is rx, Int is ry, FillStyle is fill){
		if { fill:isSolid() } then {
			fillEllipse(cx: cx, cy: cy, rx: rx, ry: ry, color: fill:applyEffects(c: fill:baseColorA()):toArgb());
			return;
		}
		local Int is scx: txX(x: cx);
		local Int is scy: txY(y: cy);
		local Int is srx: txW(w: rx);
		local Int is sry: txH(h: ry);
		if { srx <= 0 || sry <= 0 } then { return; }
		local Int is bx: scx - srx;
		local Int is by: scy - sry;
		local Int is bw: srx * 2;
		local Int is bh: sry * 2;
		LoomCurve:fillEllipseSampled(
			target: fiberTarget(), cx: scx, cy: scy, rx: srx, ry: sry,
			sampleColor: local Function of Int(Int is px, Int is py){
				return txColor(color: fill:sampleAtPx(lx: px - bx, ly: py - by, w: bw, h: bh):toArgb());
			}
		);
	}

	## Fills a closed polygon defined by ([xs], [ys]) using a [FillStyle].
	Function is fillPolygonStyled(Array of Int is xs, Array of Int is ys, FillStyle is fill){
		if { fill:isSolid() } then {
			fillPolygon(xs: xs, ys: ys, color: fill:applyEffects(c: fill:baseColorA()):toArgb());
			return;
		}
		local Int is n: xs:length();
		if { n < 3 || ys:length() < 3 } then { return; }
		local Array of Int is txs: Array();
		local Array of Int is tys: Array();
		local Int is minX: txX(x: xs:get(index: 0));
		local Int is maxX: minX;
		local Int is minY: txY(y: ys:get(index: 0));
		local Int is maxY: minY;
		local Int is i: 0;
		while { i < n } {
			local Int is tx: txX(x: xs:get(index: i));
			local Int is ty: txY(y: ys:get(index: i));
			txs:add(item: tx);
			tys:add(item: ty);
			if { tx < minX } then { minX: tx; }
			if { tx > maxX } then { maxX: tx; }
			if { ty < minY } then { minY: ty; }
			if { ty > maxY } then { maxY: ty; }
			i: i + 1;
		}
		local Int is bw: maxX - minX + 1;
		local Int is bh: maxY - minY + 1;
		if { bw <= 0 || bh <= 0 } then { return; }
		LoomPolygon:fillPolygonSampled(
			target: fiberTarget(), xs: txs, ys: tys,
			sampleColor: local Function of Int(Int is px, Int is py){
				return txColor(color: fill:sampleAtPx(lx: px - minX, ly: py - minY, w: bw, h: bh):toArgb());
			},
			quality: quality
		);
	}

	## Draws a sub-pixel line segment from ([x0], [y0]) to ([x1], [y1]).
	Function is drawLineF(Float is x0, Float is y0, Float is x1, Float is y1, Int is color, Float is thickness: 1.0){
		LoomLine:drawLineF(
			target: fiberTarget(),
			x0: txXF(x: x0), y0: txYF(y: y0),
			x1: txXF(x: x1), y1: txYF(y: y1),
			color: txColor(color: color), thickness: thickness, quality: quality
		);
	}

	## Draws a sub-pixel line segment from ([x0], [y0]) to ([x1], [y1]) with a per-pixel color gradient.
	Function is drawLineGradientF(
		Float is x0, Float is y0,
		Float is x1, Float is y1,
		Int is color0, Int is color1,
		Float is thickness: 1.0
	){
		LoomLine:drawLineGradientF(
			target: fiberTarget(),
			x0: txXF(x: x0), y0: txYF(y: y0),
			x1: txXF(x: x1), y1: txYF(y: y1),
			color0: txColor(color: color0), color1: txColor(color: color1),
			thickness: thickness, quality: quality
		);
	}

	## Prepares [accum] for a per-pixel blended line pass covering ([x], [y], [w], [h]).
	Function is beginLineAccum(LoomLineAccum is accum, Int is x, Int is y, Int is w, Int is h){
		local Int is x0: txX(x: x);
		local Int is y0: txY(y: y);
		local Int is x1: txX(x: x + w);
		local Int is y1: txY(y: y + h);
		accum:begin(originX: x0, originY: y0, width: x1 - x0, height: y1 - y0);
	}

	## Accumulates a sub-pixel gradient line segment into [accum] using this context's transform and quality.
	Function is accumLineGradientF(
		LoomLineAccum is accum,
		Float is x0, Float is y0,
		Float is x1, Float is y1,
		Int is color0, Int is color1,
		Float is thickness: 1.0,
		Boolean is tintWeighted: false
	){
		accum:drawLineGradientF(
			x0: txXF(x: x0), y0: txYF(y: y0),
			x1: txXF(x: x1), y1: txYF(y: y1),
			color0: txColor(color: color0), color1: txColor(color: color1),
			thickness: thickness, quality: quality, tintWeighted: tintWeighted
		);
	}

	## Composites all accumulated strokes in [accum] onto this context's target.
	Function is compositeLineAccum(LoomLineAccum is accum){
		accum:composite(target: fiberTarget());
	}

	## Fills a sub-pixel closed polygon defined by ([xs], [ys]) using a [FillStyle].
	Function is fillPolygonStyledF(
		Array of Float is xs, Array of Float is ys, FillStyle is fill,
		Float is offX: 0.0, Float is offY: 0.0
	){
		local Int is n: xs:length();
		if { n < 3 || ys:length() < 3 } then { return; }
		local Float is sx: if({ hasVisual }, { visScaleX }, { 1.0 });
		local Float is sy: if({ hasVisual }, { visScaleY }, { 1.0 });
		local Float is bx: if({ hasVisual }, { visAnchorX + (offX - visAnchorX) * sx + visOffsetX }, { offX });
		local Float is by: if({ hasVisual }, { visAnchorY + (offY - visAnchorY) * sy + visOffsetY }, { offY });
		if { fill:isSolid() } then {
			LoomPolygon:fillPolygonF(
				target: fiberTarget(), xs: xs, ys: ys,
				color: txColor(color: fill:applyEffects(c: fill:baseColorA()):toArgb()),
				quality: quality,
				scaleX: sx, scaleY: sy, biasX: bx, biasY: by
			);
			return;
		}
		local Float is minXf: xs:get(index: 0) * sx + bx;
		local Float is maxXf: minXf;
		local Float is minYf: ys:get(index: 0) * sy + by;
		local Float is maxYf: minYf;
		local Int is i: 1;
		while { i < n } {
			local Float is tx: xs:get(index: i) * sx + bx;
			local Float is ty: ys:get(index: i) * sy + by;
			if { tx < minXf } then { minXf: tx; }
			if { tx > maxXf } then { maxXf: tx; }
			if { ty < minYf } then { minYf: ty; }
			if { ty > maxYf } then { maxYf: ty; }
			i: i + 1;
		}
		local Int is minX: Math:floor(value: minXf) as Int;
		local Int is minY: Math:floor(value: minYf) as Int;
		local Int is bw: (Math:ceil(value: maxXf) as Int) - minX + 1;
		local Int is bh: (Math:ceil(value: maxYf) as Int) - minY + 1;
		if { bw <= 0 || bh <= 0 } then { return; }
		LoomPolygon:fillPolygonSampledF(
			target: fiberTarget(), xs: xs, ys: ys,
			sampleColor: local Function of Int(Int is px, Int is py){
				return txColor(color: fill:sampleAtPx(lx: px - minX, ly: py - minY, w: bw, h: bh):toArgb());
			},
			quality: quality,
			scaleX: sx, scaleY: sy, biasX: bx, biasY: by
		);
	}

	## Draws a closed polygon outline defined by ([xs], [ys]).
	Function is strokePolygon(Array of Int is xs, Array of Int is ys, Int is color, Float is thickness: 1.0){
		local Int is n: xs:length();
		local Array of Int is txs: Array();
		local Array of Int is tys: Array();
		local Int is i: 0;
		while { i < n } {
			txs:add(item: txX(x: xs:get(index: i)));
			tys:add(item: txY(y: ys:get(index: i)));
			i: i + 1;
		}
		LoomPolygon:strokePolygon(target: fiberTarget(), xs: txs, ys: tys, color: txColor(color: color), thickness: thickness, quality: quality);
	}

	## Draws a sub-pixel closed polygon outline defined by ([xs], [ys]).
	Function is strokePolygonF(
		Array of Float is xs, Array of Float is ys, Int is color, Float is thickness: 1.0,
		Float is offX: 0.0, Float is offY: 0.0
	){
		local Float is sx: if({ hasVisual }, { visScaleX }, { 1.0 });
		local Float is sy: if({ hasVisual }, { visScaleY }, { 1.0 });
		local Float is bx: if({ hasVisual }, { visAnchorX + (offX - visAnchorX) * sx + visOffsetX }, { offX });
		local Float is by: if({ hasVisual }, { visAnchorY + (offY - visAnchorY) * sy + visOffsetY }, { offY });
		LoomPolygon:strokePolygonF(
			target: fiberTarget(), xs: xs, ys: ys, color: txColor(color: color), thickness: thickness, quality: quality,
			scaleX: sx, scaleY: sy, biasX: bx, biasY: by
		);
	}

	## Fills [path] using [fill] after O(1) clip-rect culling and monotonic flatness caching.
	Function is fillPath(VectorPath is path, FillStyle is fill, Float is offX: 0.0, Float is offY: 0.0){
		path:ensureBounds();
		if { !isVisibleRect(x: path:minX + offX - 1.0, y: path:minY + offY - 1.0, w: path:width() + 2.0, h: path:height() + 2.0) } then {
			return;
		}
		local Float is sc: if({ hasVisual }, { if({ visScaleX > visScaleY }, { visScaleX }, { visScaleY }) }, { 1.0 });
		path:ensureFlattened(tolDoc: VectorPath:toleranceFor(quality: quality, scale: sc));
		fillPolygonStyledF(xs: path:flatXs, ys: path:flatYs, fill: fill, offX: offX, offY: offY);
	}

	## Strokes [path] with [color] and [thickness] after O(1) clip-rect culling and monotonic flatness caching.
	Function is strokePath(VectorPath is path, Int is color, Float is thickness: 1.0, Float is offX: 0.0, Float is offY: 0.0){
		if { thickness <= 0.0 || color == 0 } then { return; }
		path:ensureBounds();
		local Float is pad: thickness * 0.5 + 2.0;
		if { !isVisibleRect(x: path:minX + offX - pad, y: path:minY + offY - pad, w: path:width() + pad * 2.0, h: path:height() + pad * 2.0) } then {
			return;
		}
		local Float is sc: if({ hasVisual }, { if({ visScaleX > visScaleY }, { visScaleX }, { visScaleY }) }, { 1.0 });
		path:ensureFlattened(tolDoc: VectorPath:toleranceFor(quality: quality, scale: sc));
		if { path:closed } then {
			strokePolygonF(xs: path:flatXs, ys: path:flatYs, color: color, thickness: thickness, offX: offX, offY: offY);
		} else {
			drawPolylineF(xs: path:flatXs, ys: path:flatYs, color: color, thickness: thickness, closed: false, offX: offX, offY: offY);
		}
	}

	## Draws a sub-pixel polyline defined by ([xs], [ys]), optionally closing the loop.
	Function is drawPolylineF(
		Array of Float is xs, Array of Float is ys, Int is color, Float is thickness: 1.0,
		Boolean is closed: false, Float is offX: 0.0, Float is offY: 0.0
	){
		local Float is sx: if({ hasVisual }, { visScaleX }, { 1.0 });
		local Float is sy: if({ hasVisual }, { visScaleY }, { 1.0 });
		local Float is bx: if({ hasVisual }, { visAnchorX + (offX - visAnchorX) * sx + visOffsetX }, { offX });
		local Float is by: if({ hasVisual }, { visAnchorY + (offY - visAnchorY) * sy + visOffsetY }, { offY });
		LoomLine:drawPolylineF(
			target: fiberTarget(), xs: xs, ys: ys, color: txColor(color: color), thickness: thickness,
			closed: closed, quality: quality, scaleX: sx, scaleY: sy, biasX: bx, biasY: by
		);
	}

	## Pre-populates lock-free GPOS kerning caches across styled fonts for any non-ASCII characters in [text].
	Function is prewarmText(String is text, Boolean is mono: false){
		if { text == '' } then { return; }
		styledFont(bold: false, italic: false, mono: mono):prewarmGposForText(text: text);
		styledFont(bold: true, italic: false, mono: mono):prewarmGposForText(text: text);
		styledFont(bold: false, italic: true, mono: mono):prewarmGposForText(text: text);
		styledFont(bold: true, italic: true, mono: mono):prewarmGposForText(text: text);
	}

	## Measures the pixel width of UTF-8 [text] at [pixelHeight] using the system font.
	Function of Int is measureTextWidth(String is text, Int is pixelHeight: 15, Boolean is bold: false, Boolean is italic: false, Boolean is mono: false){
		local Font is f: styledFont(bold: bold, italic: italic, mono: mono);
		if { !f:isLoaded() } then { return 0; }
		return f:measureWidth(text: text, pixelHeight: pixelHeight);
	}

	## Thread-safe text width measurement using an explicit 8-byte [scratchPtr].
	Function of Int is measureTextWidthWithScratch(
		String is text,
		Int is pixelHeight: 15,
		Boolean is bold: false,
		Boolean is italic: false,
		Boolean is mono: false,
		Int is scratchPtr: 0
	){
		local Font is f: styledFont(bold: bold, italic: italic, mono: mono);
		if { !f:isLoaded() } then { return 0; }
		return f:measureWidthWithScratch(text: text, pixelHeight: pixelHeight, scratchPtr: scratchPtr);
	}

	## Thread-safe O(N) single-pass cumulative advance measurement into [outAdvI32Ptr].
	Function is measurePrefixAdvances(
		String is text,
		Int is pixelHeight: 15,
		Boolean is bold: false,
		Boolean is italic: false,
		Boolean is mono: false,
		Int is outAdvI32Ptr: 0,
		Int is scratchPtr: 0
	){
		local Font is f: styledFont(bold: bold, italic: italic, mono: mono);
		if { !f:isLoaded() } then { return; }
		f:measurePrefixAdvances(text: text, pixelHeight: pixelHeight, outAdvI32Ptr: outAdvI32Ptr, scratchPtr: scratchPtr);
	}

	## Measures the scaled vertical line height (`ascent - descent`) for [pixelHeight].
	Function of Int is measureTextHeight(Int is pixelHeight: 15, Boolean is bold: false, Boolean is italic: false, Boolean is mono: false){
		local Font is f: styledFont(bold: bold, italic: italic, mono: mono);
		if { !f:isLoaded() } then { return pixelHeight; }
		return f:measureHeight(pixelHeight: pixelHeight);
	}

	## Draws UTF-8 [text] at ([x], [y]) using the loaded system TrueType font and returns its pixel advance width.
	Function of Int is drawTextAdvance(
		Int is x,
		Int is y,
		String is text,
		Int is color,
		Int is pixelHeight: 15,
		Boolean is bold: false,
		Boolean is italic: false,
		Boolean is mono: false,
		Boolean is tintColorEmoji: false
	){
		local Font is f: styledFont(bold: bold, italic: italic, mono: mono);
		if { !f:isLoaded() } then { return 0; }
		local Boolean is hasBold: if({ mono }, { DrawContext:sharedMonoBoldFont:isLoaded() }, { DrawContext:sharedBoldFont:isLoaded() });
		local Float is wOverride: if({ bold && !hasBold }, { 0.75 }, { -1.0 });
		local Int is effPxH: pixelHeight;
		if { hasVisual && (visScaleX != 1.0 || visScaleY != 1.0) } then {
			effPxH: (((pixelHeight as Float) * ((visScaleX + visScaleY) * 0.5)) + 0.5) as Int;
			if { effPxH < 1 } then { effPxH: 1; }
		}
		local Int is effColor: txColor(color: color);
		if { ((effColor >> 24) & 255) == 0 } then { return 0; }
		f:drawText(
			pixelsAddr: canvas:pixelsAddr(),
			bufW: canvas:width,
			bufH: canvas:height,
			x: :txX(x: x),
			y: :txY(y: y),
			text: text,
			pixelHeight: effPxH,
			argbColor: effColor,
			weight: wOverride,
			clipX: if({ hasClip }, { clipX }, { 0 }),
			clipY: if({ hasClip }, { clipY }, { 0 }),
			clipW: if({ hasClip }, { clipW }, { -1 }),
			clipH: if({ hasClip }, { clipH }, { -1 }),
			tintColorEmoji: tintColorEmoji
		);
		return f:lastDrawAdvancePx;
	}

	## Draws UTF-8 [text] at ([x], [y]) using the loaded system TrueType font.
	Function is drawText(
		Int is x,
		Int is y,
		String is text,
		Int is color,
		Int is pixelHeight: 15,
		Boolean is bold: false,
		Boolean is italic: false,
		Boolean is mono: false,
		Boolean is tintColorEmoji: false
	){
		local Font is f: styledFont(bold: bold, italic: italic, mono: mono);
		if { !f:isLoaded() } then { return; }
		local Boolean is hasBold: if({ mono }, { DrawContext:sharedMonoBoldFont:isLoaded() }, { DrawContext:sharedBoldFont:isLoaded() });
		local Float is wOverride: if({ bold && !hasBold }, { 0.75 }, { -1.0 });
		local Int is effPxH: pixelHeight;
		if { hasVisual && (visScaleX != 1.0 || visScaleY != 1.0) } then {
			effPxH: (((pixelHeight as Float) * ((visScaleX + visScaleY) * 0.5)) + 0.5) as Int;
			if { effPxH < 1 } then { effPxH: 1; }
		}
		local Int is effColor: txColor(color: color);
		if { ((effColor >> 24) & 255) == 0 } then { return 0; }
		f:drawText(
			pixelsAddr: canvas:pixelsAddr(),
			bufW: canvas:width,
			bufH: canvas:height,
			x: :txX(x: x),
			y: :txY(y: y),
			text: text,
			pixelHeight: effPxH,
			argbColor: effColor,
			weight: wOverride,
			clipX: if({ hasClip }, { clipX }, { 0 }),
			clipY: if({ hasClip }, { clipY }, { 0 }),
			clipW: if({ hasClip }, { clipW }, { -1 }),
			clipH: if({ hasClip }, { clipH }, { -1 }),
			tintColorEmoji: tintColorEmoji
		);
	}

	## Draws UTF-8 [text] with optional outline border and drop shadow effects.
	Function is drawTextStyled(
		Int is x, Int is y, String is text, Int is color,
		Int is pixelHeight: 15, Boolean is bold: false, Boolean is italic: false, Boolean is mono: false,
		Int is outlinePx: 0, Int is outlineColor: -16777216,
		Int is shadowOffsetX: 0, Int is shadowOffsetY: 0, Int is shadowBlur: 0, Int is shadowColor: 1426063360
	){
		if { shadowOffsetX != 0 || shadowOffsetY != 0 || shadowBlur > 0 } then {
			local Int is sx: x + shadowOffsetX;
			local Int is sy: y + shadowOffsetY;
			if { shadowBlur <= 0 } then {
				drawText(x: sx, y: sy, text: text, color: shadowColor, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
			} else {
				local Int is r: if({ shadowBlur > 4 }, { 4 }, { shadowBlur });
				local Int is shA: (shadowColor >> 24) & 255;
				local Int is shRgb: shadowColor & 16777215;
				local Int is tapA: shA / 5;
				if { tapA < 12 } then { tapA: 12; }
				local Int is tapCol: (tapA << 24) | shRgb;
				local Int is step: if({ r > 2 }, { r / 2 }, { 1 });
				drawText(x: sx - step, y: sy, text: text, color: tapCol, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
				drawText(x: sx + step, y: sy, text: text, color: tapCol, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
				drawText(x: sx, y: sy - step, text: text, color: tapCol, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
				drawText(x: sx, y: sy + step, text: text, color: tapCol, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
				drawText(x: sx, y: sy, text: text, color: tapCol, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
			}
		}
		if { outlinePx > 0 } then {
			local Int is r: if({ outlinePx > 4 }, { 4 }, { outlinePx });
			local Int is r2: r * r + 1;
			local Int is oy: 0 - r;
			while { oy <= r } {
				local Int is ox: 0 - r;
				while { ox <= r } {
					if { (ox != 0 || oy != 0) && (ox * ox + oy * oy <= r2) } then {
						drawText(x: x + ox, y: y + oy, text: text, color: outlineColor, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
					}
					ox: ox + 1;
				}
				oy: oy + 1;
			}
		}
		drawText(x: x, y: y, text: text, color: color, pixelHeight: pixelHeight, bold: bold, italic: italic, mono: mono);
	}

	## Alpha-blends a byte coverage mask ([maskAddr], [w]x[h]) tinted with ARGB [color] at ([x], [y]).
	Function is blendAlphaMask(Int is x, Int is y, Int is w, Int is h, Int is maskAddr, Int is color){
		FiberBlit:blendAlphaMask(
			target: fiberTarget(), x: x, y: y, w: w, h: h, maskAddr: maskAddr, color: color
		);
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) at ([x], [y]).
	Function is blendArgbBuffer(Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is opacity: 255){
		FiberBlit:blendArgbBuffer(
			target: fiberTarget(), x: x, y: y, w: w, h: h, argbAddr: argbAddr, opacity: opacity
		);
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) tinted by [tintColor] using source luminance as intensity (255 = full tint).
	Function is blendTintedArgbBuffer(Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is tintColor){
		FiberBlit:blendTintedArgbBuffer(
			target: fiberTarget(), x: x, y: y, w: w, h: h, argbAddr: argbAddr, tintColor: tintColor
		);
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) tinted per-pixel by [tintAddr] ([w]x[h]) using source luminance as intensity.
	Function is blendTintedArgbBufferFromBuffer(Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is tintAddr){
		FiberBlit:blendTintedArgbBufferFromBuffer(
			target: fiberTarget(), x: x, y: y, w: w, h: h, argbAddr: argbAddr, tintAddr: tintAddr
		);
	}
}
