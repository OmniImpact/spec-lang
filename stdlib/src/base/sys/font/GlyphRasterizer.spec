#! Package base:sys:font
#! Exact analytic signed-area scanline rasterizer for TrueType/OpenType glyph outlines.
#! Supports subpixel X shifts, nonzero winding rule, and adaptive quadratic Bezier flattening.

Class is GlyphRasterizer{
	replace [String] is namespace: ['base', 'sys', 'font'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()]
	];

	Int is scanBufPtr: 0;
	Int is scanBufBytes: 0;
	Int is gw: 0;
	Int is gh: 0;

	## Frees reusable native scanline accumulation buffers.
	Function is destroy(){
		if { scanBufPtr != 0 } then {
			Mem:free(ptr: scanBufPtr);
			scanBufPtr: 0;
			scanBufBytes: 0;
		}
	}

	## Prepares zeroed scanline accumulation buffers for a [w] x [h] glyph bitmap.
	Function of Boolean is begin(Int is w, Int is h){
		if { w <= 0 || h <= 0 } then { return false; }
		gw: w;
		gh: h;
		# Two Float (8-byte) arrays of size (w + 1) * h: area[0..n-1] and delta[0..n-1]
		local Int is stride: w + 1;
		local Int is needed: stride * h * 16;
		if { needed > scanBufBytes } then {
			local Int is next: Mem:realloc(ptr: scanBufPtr, bytes: needed);
			if { next == 0 } then { return false; }
			scanBufPtr: next;
			scanBufBytes: needed;
		}
		Mem:set(dst: scanBufPtr, byteVal: 0, bytes: needed);
		return true;
	}

	local Function is addCell(Int is rowOff, Int is x, Float is areaAdd, Float is deltaAdd){
		local Int is stride: gw + 1;
		local Int is off: (rowOff + x) * 8;
		local Int is deltaBase: stride * gh * 8;
		if { areaAdd != 0.0 } then {
			Mem:storeF64(ptr: scanBufPtr, byteOffset: off, val: Mem:loadF64(ptr: scanBufPtr, byteOffset: off) + areaAdd);
		}
		if { deltaAdd != 0.0 } then {
			Mem:storeF64(ptr: scanBufPtr, byteOffset: deltaBase + off, val: Mem:loadF64(ptr: scanBufPtr, byteOffset: deltaBase + off) + deltaAdd);
		}
	}

	## Adds a directed line segment ([x0], [y0]) -> ([x1], [y1]) in bitmap-local pixel coordinates.
	Function is addEdge(Float is x0, Float is y0, Float is x1, Float is y1){
		if { y0 == y1 } then { return; }
		local Float is dir: 1.0;
		local Float is ax: x0;
		local Float is ay: y0;
		local Float is bx: x1;
		local Float is by: y1;
		if { ay > by } then {
			dir: -1.0;
			ax: x1;
			ay: y1;
			bx: x0;
			by: y0;
		}
		if { by <= 0.0 || ay >= (gh as Float) } then { return; }

		local Float is dxdy: (bx - ax) / (by - ay);
		local Int is yStart: Math:floor(value: ay) as Int;
		local Int is yEnd: Math:ceil(value: by) as Int;
		if { yStart < 0 } then { yStart: 0; }
		if { yEnd > gh } then { yEnd: gh; }

		local Int is stride: gw + 1;
		local Int is y: yStart;
		while { y < yEnd } {
			local Float is yf: y as Float;
			local Float is sy0: if({ ay > yf }, { ay }, { yf });
			local Float is sy1: if({ by < yf + 1.0 }, { by }, { yf + 1.0 });
			local Float is dy: sy1 - sy0;
			if { dy > 0.0 } then {
				local Float is sx0: ax + (sy0 - ay) * dxdy;
				local Float is sx1: ax + (sy1 - ay) * dxdy;
				accumulateSpan(rowOff: y * stride, sx0: sx0, sx1: sx1, dy: dy, dir: dir);
			}
			y++;
		}
	}

	local Function is accumulateSpan(Int is rowOff, Float is sx0, Float is sx1, Float is dy, Float is dir){
		local Float is xMin: if({ sx0 < sx1 }, { sx0 }, { sx1 });
		local Float is xMax: if({ sx0 > sx1 }, { sx0 }, { sx1 });
		local Float is dSign: dir * dy;
		local Float is wf: gw as Float;
		if { xMax <= 0.0 } then {
			addCell(rowOff: rowOff, x: 0, areaAdd: 0.0, deltaAdd: dSign);
			return;
		}
		if { xMin >= wf } then { return; }

		local Int is ix0: Math:floor(value: xMin) as Int;
		local Int is ix1: Math:floor(value: xMax) as Int;
		if { ix0 == ix1 } then {
			if { ix0 >= 0 && ix0 < gw } then {
				local Float is midX: (xMin + xMax) * 0.5;
				local Float is frac: ((ix0 + 1) as Float) - midX;
				addCell(rowOff: rowOff, x: ix0, areaAdd: dSign * frac, deltaAdd: 0.0);
				addCell(rowOff: rowOff, x: ix0 + 1, areaAdd: 0.0, deltaAdd: dSign);
			}
			return;
		}

		local Float is invSpan: 1.0 / (xMax - xMin);
		local Int is xStart: if({ ix0 < 0 }, { 0 }, { ix0 });
		local Int is xEnd: if({ ix1 >= gw }, { gw - 1 }, { ix1 });
		if { ix0 < 0 } then {
			local Float is clipDy: (0.0 - xMin) * invSpan * dy;
			addCell(rowOff: rowOff, x: 0, areaAdd: 0.0, deltaAdd: dir * clipDy);
		}
		local Int is x: xStart;
		while { x <= xEnd } {
			local Float is xf: x as Float;
			local Float is segL: if({ xMin > xf }, { xMin }, { xf });
			local Float is segR: if({ xMax < xf + 1.0 }, { xMax }, { xf + 1.0 });
			local Float is segDy: (segR - segL) * invSpan * dy;
			local Float is dSeg: dir * segDy;
			local Float is frac: (xf + 1.0) - (segL + segR) * 0.5;
			addCell(rowOff: rowOff, x: x, areaAdd: dSeg * frac, deltaAdd: 0.0);
			addCell(rowOff: rowOff, x: x + 1, areaAdd: 0.0, deltaAdd: dSeg);
			x++;
		}
	}

	## Flattens a quadratic Bezier ([x0],[y0]) -> ([cx],[cy]) -> ([x1],[y1]) and adds edges.
	Function is addQuad(Float is x0, Float is y0, Float is cx, Float is cy, Float is x1, Float is y1){
		# Flatness distance from control point to chord midpoint: d = |c - (p0 + p1)/2|
		local Float is mx: (x0 + x1) * 0.5;
		local Float is my: (y0 + y1) * 0.5;
		local Float is dx: cx - mx;
		local Float is dy: cy - my;
		local Float is err2: dx * dx + dy * dy;
		# Flatness tolerance 0.18 px (err2 <= 0.0324)
		if { err2 <= 0.0324 } then {
			addEdge(x0: x0, y0: y0, x1: x1, y1: y1);
			return;
		}
		local Float is dist: Math:sqrt(value: err2);
		local Int is steps: Math:ceil(value: Math:sqrt(value: dist / 0.18)) as Int;
		if { steps < 2 } then { steps: 2; }
		if { steps > 32 } then { steps: 32; }
		local Float is invSteps: 1.0 / (steps as Float);
		local Float is px: x0;
		local Float is py: y0;
		local Int is i: 1;
		while { i <= steps } {
			local Float is t: (i as Float) * invSteps;
			local Float is mt: 1.0 - t;
			local Float is nx: mt * mt * x0 + 2.0 * mt * t * cx + t * t * x1;
			local Float is ny: mt * mt * y0 + 2.0 * mt * t * cy + t * t * y1;
			addEdge(x0: px, y0: py, x1: nx, y1: ny);
			px: nx;
			py: ny;
			i++;
		}
	}

	## Resolves accumulated scanlines into an 8-bit alpha coverage bitmap at [dstPtr].
	Function is resolveAlpha8(Int is dstPtr){
		if { dstPtr == 0 || scanBufPtr == 0 } then { return; }
		local Int is stride: gw + 1;
		local Int is deltaBase: stride * gh * 8;
		times gh { (Int is y)
			local Int is rowOff: y * stride;
			local Int is dstRow: y * gw;
			local Float is winding: 0.0;
			times gw { (Int is x)
				local Int is off: (rowOff + x) * 8;
				winding: winding + Mem:loadF64(ptr: scanBufPtr, byteOffset: deltaBase + off);
				local Float is cov: winding + Mem:loadF64(ptr: scanBufPtr, byteOffset: off);
				if { cov < 0.0 } then { cov: 0.0 - cov; }
				if { cov > 1.0 } then { cov: 1.0; }
				local Int is alpha: Math:floor(value: cov * 255.0 + 0.5) as Int;
				if { alpha > 255 } then { alpha: 255; }
				Mem:storeByte(ptr: dstPtr, byteOffset: dstRow + x, val: alpha);
			}
		}
	}
}
