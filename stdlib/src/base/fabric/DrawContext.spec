#! Package base:fabric
#! 2D software drawing context targeting a [SuitCanvas] (ARGB8888) and using `base:sys:Font`.

Class is DrawContext{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'sys', as Cpu()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Simd()],
		['base', 'sys', [Font, SpinLock]],
		['base', 'sys', 'thread', [ThreadScope, ReadOnly, RowSlice]],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'suit', SuitCanvas],
		['base', 'fabric', [Color, FillStyle, StrokeStyle]]
	];

	held Font is sharedFont: Font();
	held Font is sharedBoldFont: Font();
	held Font is sharedItalicFont: Font();
	held Font is sharedBoldItalicFont: Font();
	held Font is sharedMonoFont: Font();
	held Font is sharedMonoBoldFont: Font();
	held Font is sharedMonoItalicFont: Font();
	held Font is sharedMonoBoldItalicFont: Font();
	held Array of Int is sharedFontState: Array([0, 0, 0, 0, 0, 0, 0, 0]);
	held DrawContext is shared: DrawContext(canvas: SuitCanvas:EMPTY);

	SuitCanvas is canvas: SuitCanvas:EMPTY;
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
	held SpinLock is fillTexLock: SpinLock();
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
	replace Function is init(SuitCanvas is canvas){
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
	Function is rebind(SuitCanvas is canvas){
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

	## Fills an axis-aligned rectangle (respecting active clip bounds).
	Function is fillRect(Int is x, Int is y, Int is w, Int is h, Int is color){
		local Int is rx: txX(x: x);
		local Int is ry: txY(y: y);
		local Int is rw: txW(w: w);
		local Int is rh: txH(h: h);
		local Int is effColor: txColor(color: color);
		if { hasClip } then {
			local Int is x2: rx + rw;
			local Int is y2: ry + rh;
			local Int is cx2: clipX + clipW;
			local Int is cy2: clipY + clipH;
			if { rx < clipX } then { rx: clipX; }
			if { ry < clipY } then { ry: clipY; }
			if { x2 > cx2 } then { x2: cx2; }
			if { y2 > cy2 } then { y2: cy2; }
			rw: x2 - rx;
			rh: y2 - ry;
		}
		if { rw <= 0 || rh <= 0 } then { return; }
		local Int is cw: canvas:width;
		local Int is ch: canvas:height;
		local Int is x2c: rx + rw;
		local Int is y2c: ry + rh;
		if { rx < 0 } then { rx: 0; }
		if { ry < 0 } then { ry: 0; }
		if { x2c > cw } then { x2c: cw; }
		if { y2c > ch } then { y2c: ch; }
		rw: x2c - rx;
		rh: y2c - ry;
		if { rw <= 0 || rh <= 0 } then { return; }
		local Int is srcA: (effColor >> 24) & 255;
		if { srcA == 0 } then { return; }
		if { srcA >= 255 } then {
			canvas:fillRect(x: rx, y: ry, w: rw, h: rh, color: effColor);
			return;
		}
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 } then { return; }
		local Int is bw: canvas:width;
		local Int is srcR: (effColor >> 16) & 255;
		local Int is srcG: (effColor >> 8) & 255;
		local Int is srcB: effColor & 255;
		local Int is invA: 255 - srcA;
		local Int is py: ry;
		while { py < ry + rh } {
			local Int is px: rx;
			while { px < rx + rw } {
				local Int is off: (py * bw + px) * 4;
				local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
				local Int is outR: (srcR * srcA + ((dst >> 16) & 255) * invA) / 255;
				local Int is outG: (srcG * srcA + ((dst >> 8) & 255) * invA) / 255;
				local Int is outB: (srcB * srcA + (dst & 255) * invA) / 255;
				Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Blits an ARGB8888 native pixel buffer at [srcAddr] into the canvas at ([dstX], [dstY]) with clipping and src-over alpha blending.
	Function is blitArgb(Int is dstX, Int is dstY, Int is srcAddr, Int is srcW, Int is srcH){
		if { srcAddr == 0 || srcW <= 0 || srcH <= 0 } then { return; }
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 } then { return; }
		local Int is bw: canvas:width;
		local Int is bh: canvas:height;
		local Int is minX: 0;
		local Int is minY: 0;
		local Int is maxX: bw;
		local Int is maxY: bh;
		if { hasClip } then {
			if { clipX > minX } then { minX: clipX; }
			if { clipY > minY } then { minY: clipY; }
			if { clipX + clipW < maxX } then { maxX: clipX + clipW; }
			if { clipY + clipH < maxY } then { maxY: clipY + clipH; }
		}
		local Int is x0: if({ dstX > minX }, { dstX }, { minX });
		local Int is y0: if({ dstY > minY }, { dstY }, { minY });
		local Int is x1: if({ dstX + srcW < maxX }, { dstX + srcW }, { maxX });
		local Int is y1: if({ dstY + srcH < maxY }, { dstY + srcH }, { maxY });
		if { x1 <= x0 || y1 <= y0 } then { return; }
		local Int is py: y0;
		while { py < y1 } {
			local Int is srcRowOff: (py - dstY) * srcW * 4;
			local Int is dstRowOff: py * bw * 4;
			local Int is px: x0;
			while { px < x1 } {
				local Int is col: Mem:loadI32(ptr: srcAddr, byteOffset: srcRowOff + (px - dstX) * 4);
				local Int is srcA: (col >> 24) & 255;
				if { srcA >= 255 } then {
					Mem:storeI32(ptr: pixelsPtr, byteOffset: dstRowOff + px * 4, val: col);
				} else { if { srcA > 0 } then {
					local Int is dstOff: dstRowOff + px * 4;
					local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
					local Int is invA: 255 - srcA;
					local Int is outR: (((col >> 16) & 255) * srcA + ((dst >> 16) & 255) * invA) / 255;
					local Int is outG: (((col >> 8) & 255) * srcA + ((dst >> 8) & 255) * invA) / 255;
					local Int is outB: ((col & 255) * srcA + (dst & 255) * invA) / 255;
					Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
				} }
				px: px + 1;
			}
			py: py + 1;
		}
	}

	local Function of Int is scaleColorAlpha(Int is color, Float is cov){
		if { cov >= 0.999 } then { return color; }
		if { cov <= 0.0 || color == 0 } then { return 0; }
		local Color is c: Color:fromArgb(argb: color);
		local Int is a: (((c:alpha() as Float) * cov) + 0.5) as Int;
		if { a <= 0 } then { return 0; }
		return c:withAlphaByte(a: a):toArgb();
	}

	## Draws an outline around ([x], [y], [w], [h]), antialiasing fractional thickness from the inside.
	Function is strokeRectF(Int is x, Int is y, Int is w, Int is h, Int is color, Float is thicknessF){
		if { w <= 0 || h <= 0 || thicknessF <= 0.0 || color == 0 } then { return; }
		local Int is maxTi: if({ w < h }, { w / 2 }, { h / 2 });
		local Float is maxT: maxTi as Float;
		local Float is tF: if({ thicknessF > maxT }, { maxT }, { thicknessF });
		local Int is whole: toInt(value: tF);
		local Float is frac: tF - (whole as Float);
		if { whole > 0 } then {
			strokeRect(x: x, y: y, w: w, h: h, color: color, thickness: whole);
		}
		if { frac > 0.001 } then {
			local Int is ix: x + whole;
			local Int is iy: y + whole;
			local Int is iw: w - whole * 2;
			local Int is ih: h - whole * 2;
			if { iw > 0 && ih > 0 } then {
				local Int is aaCol: scaleColorAlpha(color: color, cov: frac);
				if { aaCol != 0 } then {
					strokeRect(x: ix, y: iy, w: iw, h: ih, color: aaCol, thickness: 1);
				}
			}
		}
	}

	## Draws a 1px outline around ([x], [y], [w], [h]).
	Function is strokeRect(Int is x, Int is y, Int is w, Int is h, Int is color, Int is thickness: 1){
		if { w <= 0 || h <= 0 || thickness <= 0 } then { return; }
		local Int is t: if({ thickness * 2 > w }, { w / 2 }, { thickness });
		if { t * 2 > h } then { t: h / 2; }
		if { t < 1 } then { t: 1; }
		fillRect(x: x, y: y, w: w, h: t, color: color);
		fillRect(x: x, y: y + h - t, w: w, h: t, color: color);
		fillRect(x: x, y: y, w: t, h: h, color: color);
		fillRect(x: x + w - t, y: y, w: t, h: h, color: color);
	}

	local Function of Float is roundBoxSd(Float is px, Float is py, Float is cx, Float is cy, Float is halfW, Float is halfH, Float is r){
		local Float is dxAbs: Math:abs(value: px - cx);
		local Float is dyAbs: Math:abs(value: py - cy);
		local Float is dx: dxAbs - (halfW - r);
		local Float is dy: dyAbs - (halfH - r);
		local Float is qx: Math:max(a: dx, b: 0.0);
		local Float is qy: Math:max(a: dy, b: 0.0);
		local Float is outD: sqrt(value: qx * qx + qy * qy);
		local Float is maxD: Math:max(a: dx, b: dy);
		local Float is inD: Math:min(a: maxD, b: 0.0);
		return outD + inD - r;
	}

	## Fills a rounded rectangle with anti-aliased corners.
	Function is fillRoundRect(Int is x, Int is y, Int is w, Int is h, Int is radius, Int is color){
		if { w <= 0 || h <= 0 } then { return; }
		if { radius <= 0 } then {
			fillRect(x: x, y: y, w: w, h: h, color: color);
			return;
		}
		local Int is maxR: if({ w < h }, { w / 2 }, { h / 2 });
		local Int is r: if({ radius > maxR }, { maxR }, { radius });
		if { r <= 0 } then {
			fillRect(x: x, y: y, w: w, h: h, color: color);
			return;
		}
		fillRect(x: x + r, y: y, w: w - 2 * r, h: h, color: color);
		fillRect(x: x, y: y + r, w: r, h: h - 2 * r, color: color);
		fillRect(x: x + w - r, y: y + r, w: r, h: h - 2 * r, color: color);

		local Color is baseC: Color:fromArgb(argb: color);
		local Int is baseA: baseC:alpha();
		local Float is rf: r as Float;
		local Int is dy: 0;
		while { dy < r } {
			local Float is cyf: rf - 0.5 - (dy as Float);
			local Int is dx: 0;
			while { dx < r } {
				local Float is cxf: rf - 0.5 - (dx as Float);
				local Float is d: sqrt(value: cxf * cxf + cyf * cyf);
				local Float is cov: Math:clamp01(val: rf - d + 0.5);
				local Int is ab: (((baseA as Float) * cov) + 0.5) as Int;
				if { ab > 0 } then {
					local Int is pxCol: if({ ab >= baseA }, { color }, { baseC:withAlphaByte(a: ab):toArgb() });
					fillRect(x: x + dx, y: y + dy, w: 1, h: 1, color: pxCol);
					fillRect(x: x + w - 1 - dx, y: y + dy, w: 1, h: 1, color: pxCol);
					fillRect(x: x + dx, y: y + h - 1 - dy, w: 1, h: 1, color: pxCol);
					fillRect(x: x + w - 1 - dx, y: y + h - 1 - dy, w: 1, h: 1, color: pxCol);
				}
				dx: dx + 1;
			}
			dy: dy + 1;
		}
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
		local Int is invA: 255 - srcA;
		local Int is outR: (srcR * srcA + ((dst >> 16) & 255) * invA) / 255;
		local Int is outG: (srcG * srcA + ((dst >> 8) & 255) * invA) / 255;
		local Int is outB: (srcB * srcA + (dst & 255) * invA) / 255;
		Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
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
		FillStyle is fill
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
		local ReadOnly of FillStyle is roFill: ReadOnly(value: fill);
		local Array of RowSlice is strips: RowSlice:split(pixelsPtr: texPtr, strideW: chunkSize, width: chunkSize, height: chunkSize, chunks: 4);
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _err){ return false; },
			body: local Function(ThreadScope is scope){
				local Int is si: 0;
				while { si < strips:length() } {
					local RowSlice is strip: strips:get(index: si);
					scope:spawn(task: local Function(){
						roFill:get():renderRows(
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
		local Int is maxR: if({ w < h }, { w / 2 }, { h / 2 });
		local Int is r: if({ radius > maxR }, { maxR }, { if({ radius < 0 }, { 0 }, { radius }) });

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
				local ReadOnly of DrawContext is roCtx: ReadOnly(value: :);
				local Array of RowSlice is strips: RowSlice:split(pixelsPtr: pixelsPtr, strideW: strideW, width: w, height: spanH, chunks: 4);
				ThreadScope:open(
					onError: local Function of Boolean(SpecError is _err){ return false; },
					body: local Function(ThreadScope is scope){
						local Int is si: 0;
						while { si < strips:length() } {
							local RowSlice is strip: strips:get(index: si);
							scope:spawn(task: local Function(){
								roCtx:get():blitChunkRows(
									pixelsPtr: strip:pixelsPtr, chunkGridPtr: chunkGridPtr, minChunkX: minChunkX,
									minChunkY: minChunkY, gridW: gridW, strideW: strip:strideW,
									x: x, y: y, w: w, h: h, yStart: cY0 + strip:yStart, yEnd: cY0 + strip:yEnd,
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
				x: x, y: y, w: w, h: h, yStart: cY0, yEnd: cY1,
				cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r, offX: offX, offY: offY
			);
			releasePatternChunks(chunkGridPtr: chunkGridPtr, count: gridCount);
			Mem:free(ptr: chunkGridPtr);
			return;
		}
		if { area >= 16384 && spanH >= 16 } then {
			local ReadOnly of DrawContext is roCtx: ReadOnly(value: :);
			local ReadOnly of FillStyle is roFill: ReadOnly(value: fill);
			local Array of RowSlice is strips: RowSlice:split(pixelsPtr: pixelsPtr, strideW: strideW, width: w, height: spanH, chunks: 4);
			ThreadScope:open(
				onError: local Function of Boolean(SpecError is _err){ return false; },
				body: local Function(ThreadScope is scope){
					local Int is si: 0;
					while { si < strips:length() } {
						local RowSlice is strip: strips:get(index: si);
						scope:spawn(task: local Function(){
							roCtx:get():fillStyledRows(
								pixelsPtr: strip:pixelsPtr, strideW: strip:strideW, x: x, y: y, w: w, h: h,
								yStart: cY0 + strip:yStart, yEnd: cY0 + strip:yEnd,
								cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r, fill: roFill:get()
							);
						});
						si: si + 1;
					}
				}
			);
			return;
		}
		fillStyledRows(
			pixelsPtr: pixelsPtr, strideW: strideW, x: x, y: y, w: w, h: h,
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
		if { spread != 0 } then {
			local Int is ew: w + spread * 2;
			local Int is eh: h + spread * 2;
			local Int is er: if({ radius > 0 }, { Math:max(a: 0, b: radius + spread) }, { 0 });
			drawShadow(x: x - spread, y: y - spread, w: ew, h: eh, radius: er, offsetX: offsetX, offsetY: offsetY, blurRadius: blurRadius, color: color, spread: 0);
			return;
		}
		if { w <= 0 || h <= 0 || color == 0 } then { return; }
		local Int is sx: x + offsetX;
		local Int is sy: y + offsetY;
		if { blurRadius <= 0 } then {
			fillRoundRect(x: sx, y: sy, w: w, h: h, radius: radius, color: color);
			return;
		}
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 } then { return; }
		local Int is strideW: canvas:width;
		local Int is cX0: 0;
		local Int is cY0: 0;
		local Int is cX1: strideW;
		local Int is cY1: canvas:height;
		if { hasClip } then {
			if { cX0 < clipX } then { cX0: clipX; }
			if { cY0 < clipY } then { cY0: clipY; }
			if { cX1 > clipX + clipW } then { cX1: clipX + clipW; }
			if { cY1 > clipY + clipH } then { cY1: clipY + clipH; }
		}

		local Int is blur: blurRadius;
		local Int is maxR: if({ w < h }, { w / 2 }, { h / 2 });
		local Int is r: if({ radius > maxR }, { maxR }, { if({ radius < 0 }, { 0 }, { radius }) });
		local Color is baseC: Color:fromArgb(argb: color);
		local Int is srcR: baseC:red();
		local Int is srcG: baseC:green();
		local Int is srcB: baseC:blue();
		local Int is baseA: baseC:alpha();
		local Float is blurF: blur as Float;
		local Float is denom: blurF * 1.25;
		local Int is inset: if({ r > blur }, { r }, { blur });
		if { inset * 2 > w } then { inset: w / 2; }
		if { inset * 2 > h } then { inset: h / 2; }

		local Int is midX0: sx + inset;
		local Int is midX1: sx + w - inset;
		local Int is midY0: sy + inset;
		local Int is midY1: sy + h - inset;
		local Int is midW: midX1 - midX0;
		local Int is midH: midY1 - midY0;

		if { midW > 0 && midH > 0 } then {
			fillRect(x: midX0, y: midY0, w: midW, h: midH, color: color);
		}

		if { midW > 0 } then {
			local Int is ey: sy - blur;
			while { ey < midY0 } {
				local Float is sd: (sy as Float) - ((ey as Float) + 0.5);
				local Float is u: Math:clamp01(val: 1.0 - (sd + blurF * 0.25) / denom);
				if { u > 0.0 } then {
					local Float is smooth: u * u * (3.0 - 2.0 * u);
					local Int is ab: (((baseA as Float) * smooth) + 0.5) as Int;
					if { ab > 0 } then {
						local Int is rowCol: (ab << 24) | (srcR << 16) | (srcG << 8) | srcB;
						fillRect(x: midX0, y: ey, w: midW, h: 1, color: rowCol);
						local Int is botY: sy + h - 1 - (ey - sy);
						fillRect(x: midX0, y: botY, w: midW, h: 1, color: rowCol);
					}
				}
				ey: ey + 1;
			}
		}

		if { midH > 0 } then {
			local Int is ex: sx - blur;
			while { ex < midX0 } {
				local Float is sd: (sx as Float) - ((ex as Float) + 0.5);
				local Float is u: Math:clamp01(val: 1.0 - (sd + blurF * 0.25) / denom);
				if { u > 0.0 } then {
					local Float is smooth: u * u * (3.0 - 2.0 * u);
					local Int is ab: (((baseA as Float) * smooth) + 0.5) as Int;
					if { ab > 0 } then {
						local Int is colC: (ab << 24) | (srcR << 16) | (srcG << 8) | srcB;
						fillRect(x: ex, y: midY0, w: 1, h: midH, color: colC);
						local Int is rightX: sx + w - 1 - (ex - sx);
						fillRect(x: rightX, y: midY0, w: 1, h: midH, color: colC);
					}
				}
				ex: ex + 1;
			}
		}

		drawShadowCorners(
			pixelsPtr: pixelsPtr, strideW: strideW, sx: sx, sy: sy, w: w, h: h, blur: blur, r: r, inset: inset,
			cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, baseA: baseA, blurF: blurF, denom: denom
		);
	}

	local Function is drawShadowCorners(
		Int is pixelsPtr, Int is strideW, Int is sx, Int is sy, Int is w, Int is h, Int is blur, Int is r, Int is inset,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1, Int is srcR, Int is srcG, Int is srcB, Int is baseA, Float is blurF, Float is denom
	){
		local Int is cornerW: inset + blur;
		local Float is rf: r as Float;
		local Float is cornerPivot: (blur + r) as Float;
		local Boolean is useCornerSimd: Cpu:hasSimd() && cornerW >= 4;
		local Int is cScratch: 0;
		local Int is sOx: 0;
		local Int is sOy2: 0;
		local Int is sInD: 0;
		local Int is sSd: 0;
		local Int is sBaseU: 0;
		local Int is sU: 0;
		local Float is negInvDenom: (0.0 - 1.0) / denom;
		if { useCornerSimd } then {
			cScratch: Mem:alloc(bytes: 192);
			sOx: cScratch;
			sOy2: cScratch + 32;
			sInD: cScratch + 64;
			sSd: cScratch + 96;
			sBaseU: cScratch + 128;
			sU: cScratch + 160;
			Simd:fill4(dst: sBaseU, val: 1.0 - (blurF * 0.25 - rf) / denom);
		}
		local Int is dy: 0;
		while { dy < cornerW } {
			local Float is qy: cornerPivot - ((dy as Float) + 0.5);
			local Float is oyRow: if({ qy > 0.0 }, { qy }, { 0.0 });
			if { useCornerSimd } then {
				Simd:fill4(dst: sOy2, val: oyRow * oyRow);
			}
			local Int is dx: 0;
			if { useCornerSimd } then {
				while { dx + 4 <= cornerW } {
					local Int is lane: 0;
					while { lane < 4 } {
						local Float is qxl: cornerPivot - (((dx + lane) as Float) + 0.5);
						local Float is oxl: if({ qxl > 0.0 }, { qxl }, { 0.0 });
						local Float is maxDl: if({ qxl > qy }, { qxl }, { qy });
						local Float is inDl: if({ maxDl < 0.0 }, { maxDl }, { 0.0 });
						Mem:storeF64(ptr: sOx, byteOffset: lane * 8, val: oxl);
						Mem:storeF64(ptr: sInD, byteOffset: lane * 8, val: inDl);
						lane: lane + 1;
					}
					Simd:mul4(dst: sSd, a: sOx, b: sOx);
					Simd:add4(dst: sSd, a: sSd, b: sOy2);
					Simd:sqrt4(dst: sSd, a: sSd);
					Simd:add4(dst: sSd, a: sSd, b: sInD);
					Simd:axpy4(dst: sU, a: sSd, scalar: negInvDenom, c: sBaseU);
					Simd:clamp4(dst: sU, a: sU, lo: 0.0, hi: 1.0);
					lane: 0;
					while { lane < 4 } {
						blendShadowCorner4Way(
							pixelsPtr: pixelsPtr,
							strideW: strideW,
							sx: sx,
							sy: sy,
							w: w,
							h: h,
							blur: blur,
							dx: dx + lane,
							dy: dy,
							cX0: cX0,
							cY0: cY0,
							cX1: cX1,
							cY1: cY1,
							srcR: srcR,
							srcG: srcG,
							srcB: srcB,
							baseA: baseA,
							u: Mem:loadF64(ptr: sU, byteOffset: lane * 8)
						);
						lane: lane + 1;
					}
					dx: dx + 4;
				}
			}
			while { dx < cornerW } {
				local Float is qx: cornerPivot - ((dx as Float) + 0.5);
				local Float is ox: if({ qx > 0.0 }, { qx }, { 0.0 });
				local Float is oy: oyRow;
				local Float is maxD: if({ qx > qy }, { qx }, { qy });
				local Float is inD: if({ maxD < 0.0 }, { maxD }, { 0.0 });
				local Float is sd: sqrt(value: ox * ox + oy * oy) + inD - rf;
				local Float is u: Math:clamp01(val: 1.0 - (sd + blurF * 0.25) / denom);
				blendShadowCorner4Way(
					pixelsPtr: pixelsPtr,
					strideW: strideW,
					sx: sx,
					sy: sy,
					w: w,
					h: h,
					blur: blur,
					dx: dx,
					dy: dy,
					cX0: cX0,
					cY0: cY0,
					cX1: cX1,
					cY1: cY1,
					srcR: srcR,
					srcG: srcG,
					srcB: srcB,
					baseA: baseA,
					u: u
				);
				dx: dx + 1;
			}
			dy: dy + 1;
		}
		if { cScratch != 0 } then {
			Mem:free(ptr: cScratch);
		}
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
		if { blur <= 0 } then {
			return if({ sdShift >= 0.0 }, { 1.0 }, { 0.0 });
		}
		return Math:clamp01(val: (sdShift + blurF) / (blurF * 1.25));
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
		local Color is whiteC: Color(r: 255, g: 255, b: 255);
		local Color is blackC: Color(r: 0, g: 0, b: 0);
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
		if { thickness <= 0.0 || color == 0 } then { return; }
		local Int is pixelsPtr: canvas:pixelsAddr();
		local Int is cw: canvas:width;
		local Int is ch: canvas:height;
		if { pixelsPtr == 0 || cw <= 0 || ch <= 0 } then { return; }
		local Int is col: txColor(color: color);
		local Int is baseA: (col >> 24) & 255;
		if { baseA == 0 } then { return; }

		local Float is ax0: (:txX(x: x0) as Float) + 0.5;
		local Float is ay0: (:txY(y: y0) as Float) + 0.5;
		local Float is ax1: (:txX(x: x1) as Float) + 0.5;
		local Float is ay1: (:txY(y: y1) as Float) + 0.5;
		local Float is halfT: thickness * 0.5;
		local Int is pad: (halfT + 1.5) as Int;

		local Int is minX: if({ ax0 < ax1 }, { toInt(value: ax0) }, { toInt(value: ax1) }) - pad;
		local Int is maxX: if({ ax0 > ax1 }, { toInt(value: ax0) }, { toInt(value: ax1) }) + pad;
		local Int is minY: if({ ay0 < ay1 }, { toInt(value: ay0) }, { toInt(value: ay1) }) - pad;
		local Int is maxY: if({ ay0 > ay1 }, { toInt(value: ay0) }, { toInt(value: ay1) }) + pad;

		local Int is cX0: 0;
		local Int is cY0: 0;
		local Int is cX1: cw;
		local Int is cY1: ch;
		if { hasClip } then {
			if { clipX > cX0 } then { cX0: clipX; }
			if { clipY > cY0 } then { cY0: clipY; }
			if { clipX + clipW < cX1 } then { cX1: clipX + clipW; }
			if { clipY + clipH < cY1 } then { cY1: clipY + clipH; }
		}
		if { minX < cX0 } then { minX: cX0; }
		if { minY < cY0 } then { minY: cY0; }
		if { maxX >= cX1 } then { maxX: cX1 - 1; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minX > maxX || minY > maxY } then { return; }

		local Float is vx: ax1 - ax0;
		local Float is vy: ay1 - ay0;
		local Float is lenSq: vx * vx + vy * vy;
		local Int is srcR: (col >> 16) & 255;
		local Int is srcG: (col >> 8) & 255;
		local Int is srcB: col & 255;

		local Int is py: minY;
		while { py <= maxY } {
			local Float is pcy: (py as Float) + 0.5;
			local Int is px: minX;
			while { px <= maxX } {
				local Float is pcx: (px as Float) + 0.5;
				local Float is dx: pcx - ax0;
				local Float is dy: pcy - ay0;
				local Float is t: if({ lenSq > 0.0001 }, {
					Math:clamp01(val: (dx * vx + dy * vy) / lenSq)
				}, { 0.0 });
				local Float is qx: dx - vx * t;
				local Float is qy: dy - vy * t;
				local Float is dist: sqrt(value: qx * qx + qy * qy);
				local Float is cov: Math:clamp01(val: halfT + 0.5 - dist);
				if { cov > 0.001 } then {
					local Int is a: (((baseA as Float) * cov) + 0.5) as Int;
					if { a > 0 } then {
						blendDirect(pixelsPtr: pixelsPtr, strideW: cw, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: a);
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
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
		if { hasClip } then {
			if { x < clipX || x >= clipX + clipW || y < clipY || y >= clipY + clipH } then { return; }
		}
		canvas:setPixel(x: x, y: y, color: color);
	}

	## Fills a solid circle centered at ([cx], [cy]) with radius [r].
	Function is fillCircle(Int is cx, Int is cy, Int is r, Int is color){
		if { r <= 0 } then { return; }
		local Int is dy: 0 - r;
		local Int is r2: r * r;
		while { dy <= r } {
			local Int is dx: r;
			while { dx > 0 && (dx * dx + dy * dy) > r2 } {
				dx: dx - 1;
			}
			fillRect(x: cx - dx, y: cy + dy, w: dx * 2 + 1, h: 1, color: color);
			dy: dy + 1;
		}
	}

	## Draws a 1px circle outline centered at ([cx], [cy]) with radius [r].
	Function is strokeCircle(Int is cx, Int is cy, Int is r, Int is color){
		if { r <= 0 } then { return; }
		local Int is x: r;
		local Int is y: 0;
		local Int is err: 1 - x;
		while { x >= y } {
			plotClipped(x: cx + x, y: cy + y, color: color);
			plotClipped(x: cx + y, y: cy + x, color: color);
			plotClipped(x: cx - y, y: cy + x, color: color);
			plotClipped(x: cx - x, y: cy + y, color: color);
			plotClipped(x: cx - x, y: cy - y, color: color);
			plotClipped(x: cx - y, y: cy - x, color: color);
			plotClipped(x: cx + y, y: cy - x, color: color);
			plotClipped(x: cx + x, y: cy - y, color: color);
			y: y + 1;
			if { err < 0 } then {
				err: err + 2 * y + 1;
			} else {
				x: x - 1;
				err: err + 2 * (y - x) + 1;
			}
		}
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
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 || maskAddr == 0 || w <= 0 || h <= 0 } then { return; }
		local Int is bw: canvas:width;
		local Int is bh: canvas:height;
		local Int is x0: if({ x < 0 }, { 0 }, { x });
		local Int is y0: if({ y < 0 }, { 0 }, { y });
		local Int is x1: if({ x + w > bw }, { bw }, { x + w });
		local Int is y1: if({ y + h > bh }, { bh }, { y + h });
		if { hasClip } then {
			if { clipX > x0 } then { x0: clipX; }
			if { clipY > y0 } then { y0: clipY; }
			if { clipX + clipW < x1 } then { x1: clipX + clipW; }
			if { clipY + clipH < y1 } then { y1: clipY + clipH; }
		}
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is srcA: (color >> 24) & 255;
		local Int is srcR: (color >> 16) & 255;
		local Int is srcG: (color >> 8) & 255;
		local Int is srcB: color & 255;
		if { srcA == 0 } then { return; }

		local Int is py: y0;
		while { py < y1 } {
			local Int is sy: py - y;
			local Int is px: x0;
			while { px < x1 } {
				local Int is sx: px - x;
				local Int is cov: Mem:loadByte(ptr: maskAddr, byteOffset: sy * w + sx) & 255;
				if { cov > 0 } then {
					local Int is a: (cov * srcA) / 255;
					if { a >= 255 } then {
						Mem:storeI32(ptr: pixelsPtr, byteOffset: (py * bw + px) * 4, val: (255 << 24) | (srcR << 16) | (srcG << 8) | srcB);
					} else {
						if { a > 0 } then {
							local Int is dstOff: (py * bw + px) * 4;
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
							local Int is dstR: (dst >> 16) & 255;
							local Int is dstG: (dst >> 8) & 255;
							local Int is dstB: dst & 255;
							local Int is invA: 255 - a;
							local Int is outR: (srcR * a + dstR * invA) / 255;
							local Int is outG: (srcG * a + dstG * invA) / 255;
							local Int is outB: (srcB * a + dstB * invA) / 255;
							Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
						}
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) at ([x], [y]).
	Function is blendArgbBuffer(Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is opacity: 255){
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 || argbAddr == 0 || w <= 0 || h <= 0 || opacity <= 0 } then { return; }
		local Int is effOp: if({ opacity > 255 }, { 255 }, { opacity });
		local Int is bw: canvas:width;
		local Int is bh: canvas:height;
		local Int is x0: if({ x < 0 }, { 0 }, { x });
		local Int is y0: if({ y < 0 }, { 0 }, { y });
		local Int is x1: if({ x + w > bw }, { bw }, { x + w });
		local Int is y1: if({ y + h > bh }, { bh }, { y + h });
		if { hasClip } then {
			if { clipX > x0 } then { x0: clipX; }
			if { clipY > y0 } then { y0: clipY; }
			if { clipX + clipW < x1 } then { x1: clipX + clipW; }
			if { clipY + clipH < y1 } then { y1: clipY + clipH; }
		}
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is py: y0;
		while { py < y1 } {
			local Int is sy: py - y;
			local Int is px: x0;
			while { px < x1 } {
				local Int is sx: px - x;
				local Int is src: Mem:loadI32(ptr: argbAddr, byteOffset: (sy * w + sx) * 4);
				local Int is a: (src >> 24) & 255;
				if { effOp < 255 } then { a: (a * effOp) / 255; }
				if { a >= 255 } then {
					Mem:storeI32(ptr: pixelsPtr, byteOffset: (py * bw + px) * 4, val: src);
				} else {
					if { a > 0 } then {
						local Int is srcR: (src >> 16) & 255;
						local Int is srcG: (src >> 8) & 255;
						local Int is srcB: src & 255;
						local Int is dstOff: (py * bw + px) * 4;
						local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
						local Int is dstR: (dst >> 16) & 255;
						local Int is dstG: (dst >> 8) & 255;
						local Int is dstB: dst & 255;
						local Int is invA: 255 - a;
						local Int is outR: (srcR * a + dstR * invA) / 255;
						local Int is outG: (srcG * a + dstG * invA) / 255;
						local Int is outB: (srcB * a + dstB * invA) / 255;
						Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) tinted by [tintColor] using source luminance as intensity (255 = full tint).
	Function is blendTintedArgbBuffer(Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is tintColor){
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 || argbAddr == 0 || w <= 0 || h <= 0 } then { return; }
		local Int is bw: canvas:width;
		local Int is bh: canvas:height;
		local Int is x0: if({ x < 0 }, { 0 }, { x });
		local Int is y0: if({ y < 0 }, { 0 }, { y });
		local Int is x1: if({ x + w > bw }, { bw }, { x + w });
		local Int is y1: if({ y + h > bh }, { bh }, { y + h });
		if { hasClip } then {
			if { clipX > x0 } then { x0: clipX; }
			if { clipY > y0 } then { y0: clipY; }
			if { clipX + clipW < x1 } then { x1: clipX + clipW; }
			if { clipY + clipH < y1 } then { y1: clipY + clipH; }
		}
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is tintA: (tintColor >> 24) & 255;
		local Int is tintR: (tintColor >> 16) & 255;
		local Int is tintG: (tintColor >> 8) & 255;
		local Int is tintB: tintColor & 255;
		if { tintA == 0 } then { return; }

		local Int is py: y0;
		while { py < y1 } {
			local Int is sy: py - y;
			local Int is px: x0;
			while { px < x1 } {
				local Int is sx: px - x;
				local Int is src: Mem:loadI32(ptr: argbAddr, byteOffset: (sy * w + sx) * 4);
				local Int is cov: (src >> 24) & 255;
				if { cov > 0 } then {
					local Int is sR: (src >> 16) & 255;
					local Int is sG: (src >> 8) & 255;
					local Int is sB: src & 255;
					local Int is lum: (77 * sR + 150 * sG + 29 * sB) / 255;
					if { lum > 255 } then { lum: 255; }
					local Int is srcR: (tintR * lum) / 255;
					local Int is srcG: (tintG * lum) / 255;
					local Int is srcB: (tintB * lum) / 255;
					local Int is a: (cov * tintA) / 255;
					if { a >= 255 } then {
						Mem:storeI32(ptr: pixelsPtr, byteOffset: (py * bw + px) * 4, val: (255 << 24) | (srcR << 16) | (srcG << 8) | srcB);
					} else {
						if { a > 0 } then {
							local Int is dstOff: (py * bw + px) * 4;
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
							local Int is dstR: (dst >> 16) & 255;
							local Int is dstG: (dst >> 8) & 255;
							local Int is dstB: dst & 255;
							local Int is invA: 255 - a;
							local Int is outR: (srcR * a + dstR * invA) / 255;
							local Int is outG: (srcG * a + dstG * invA) / 255;
							local Int is outB: (srcB * a + dstB * invA) / 255;
							Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
						}
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) tinted per-pixel by [tintAddr] ([w]x[h]) using source luminance as intensity.
	Function is blendTintedArgbBufferFromBuffer(Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is tintAddr){
		local Int is pixelsPtr: canvas:pixelsAddr();
		if { pixelsPtr == 0 || argbAddr == 0 || tintAddr == 0 || w <= 0 || h <= 0 } then { return; }
		local Int is bw: canvas:width;
		local Int is bh: canvas:height;
		local Int is x0: if({ x < 0 }, { 0 }, { x });
		local Int is y0: if({ y < 0 }, { 0 }, { y });
		local Int is x1: if({ x + w > bw }, { bw }, { x + w });
		local Int is y1: if({ y + h > bh }, { bh }, { y + h });
		if { hasClip } then {
			if { clipX > x0 } then { x0: clipX; }
			if { clipY > y0 } then { y0: clipY; }
			if { clipX + clipW < x1 } then { x1: clipX + clipW; }
			if { clipY + clipH < y1 } then { y1: clipY + clipH; }
		}
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is py: y0;
		while { py < y1 } {
			local Int is sy: py - y;
			local Int is px: x0;
			while { px < x1 } {
				local Int is sx: px - x;
				local Int is bufOff: (sy * w + sx) * 4;
				local Int is src: Mem:loadI32(ptr: argbAddr, byteOffset: bufOff);
				local Int is cov: (src >> 24) & 255;
				if { cov > 0 } then {
					local Int is tintColor: Mem:loadI32(ptr: tintAddr, byteOffset: bufOff);
					local Int is tintA: (tintColor >> 24) & 255;
					if { tintA > 0 } then {
						local Int is tintR: (tintColor >> 16) & 255;
						local Int is tintG: (tintColor >> 8) & 255;
						local Int is tintB: tintColor & 255;
						local Int is sR: (src >> 16) & 255;
						local Int is sG: (src >> 8) & 255;
						local Int is sB: src & 255;
						local Int is lum: (77 * sR + 150 * sG + 29 * sB) / 255;
						if { lum > 255 } then { lum: 255; }
						local Int is srcR: (tintR * lum) / 255;
						local Int is srcG: (tintG * lum) / 255;
						local Int is srcB: (tintB * lum) / 255;
						local Int is a: (cov * tintA) / 255;
						if { a >= 255 } then {
							Mem:storeI32(ptr: pixelsPtr, byteOffset: (py * bw + px) * 4, val: (255 << 24) | (srcR << 16) | (srcG << 8) | srcB);
						} else {
							if { a > 0 } then {
								local Int is dstOff: (py * bw + px) * 4;
								local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
								local Int is dstR: (dst >> 16) & 255;
								local Int is dstG: (dst >> 8) & 255;
								local Int is dstB: dst & 255;
								local Int is invA: 255 - a;
								local Int is outR: (srcR * a + dstR * invA) / 255;
								local Int is outG: (srcG * a + dstG * invA) / 255;
								local Int is outB: (srcB * a + dstB * invA) / 255;
								Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
							}
						}
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}
}
