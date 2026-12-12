#! Package base:loom
#! Circle, ellipse, and quadratic/cubic Bezier curve rasterization targeting [FiberTarget].

## Stateless 2D curve, circle, and ellipse drawing primitives with [RenderQuality] tiers.
Class is LoomCurve{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberBlend, FiberTarget, RenderQuality]],
		['base', 'loom', [LoomLine, LoomRect]]
	];

	## Fills a solid circle centered at ([cx], [cy]) with radius [r] at [quality].
	held Function is fillCircle(
		FiberTarget is target, Int is cx, Int is cy, Int is r, Int is color,
		RenderQuality is quality: RenderQuality:HIGH
	){
		if { r <= 0 } then { return; }
		if { quality == RenderQuality:LOW } then {
			local Int is dy: 0 - r;
			local Int is r2: r * r;
			while { dy <= r } {
				local Int is dx: r;
				while { dx > 0 && (dx * dx + dy * dy) > r2 } {
					dx: dx - 1;
				}
				LoomRect:fillRect(target: target, x: cx - dx, y: cy + dy, w: dx * 2 + 1, h: 1, color: color);
				dy: dy + 1;
			}
			return;
		}
		LoomCurve:fillEllipse(target: target, cx: cx, cy: cy, rx: r, ry: r, color: color, quality: quality);
	}

	## Draws a 1px circle outline centered at ([cx], [cy]) with radius [r] at [quality].
	held Function is strokeCircle(
		FiberTarget is target, Int is cx, Int is cy, Int is r, Int is color,
		RenderQuality is quality: RenderQuality:HIGH
	){
		if { r <= 0 } then { return; }
		if { quality == RenderQuality:HIGH } then {
			LoomCurve:strokeEllipse(target: target, cx: cx, cy: cy, rx: r, ry: r, color: color, thickness: 1.0, quality: quality);
			return;
		}
		local Int is x: r;
		local Int is y: 0;
		local Int is err: 1 - x;
		while { x >= y } {
			FiberBlend:plotClipped(target: target, px: cx + x, py: cy + y, color: color);
			FiberBlend:plotClipped(target: target, px: cx + y, py: cy + x, color: color);
			FiberBlend:plotClipped(target: target, px: cx - y, py: cy + x, color: color);
			FiberBlend:plotClipped(target: target, px: cx - x, py: cy + y, color: color);
			FiberBlend:plotClipped(target: target, px: cx - x, py: cy - y, color: color);
			FiberBlend:plotClipped(target: target, px: cx - y, py: cy - x, color: color);
			FiberBlend:plotClipped(target: target, px: cx + y, py: cy - x, color: color);
			FiberBlend:plotClipped(target: target, px: cx + x, py: cy - y, color: color);
			y: y + 1;
			if { err < 0 } then {
				err: err + 2 * y + 1;
			} else {
				x: x - 1;
				err: err + 2 * (y - x) + 1;
			}
		}
	}

	## Fills an axis-aligned ellipse centered at ([cx], [cy]) with radii ([rx], [ry]) at [quality].
	held Function is fillEllipse(
		FiberTarget is target, Int is cx, Int is cy, Int is rx, Int is ry, Int is color,
		RenderQuality is quality: RenderQuality:HIGH
	){
		if { !target:isValid() || rx <= 0 || ry <= 0 } then { return; }
		local Int is baseA: (color >> 24) & 255;
		if { baseA == 0 } then { return; }

		if { quality == RenderQuality:HIGH } then {
			LoomCurve:fillEllipseSdf(target: target, cx: cx, cy: cy, rx: rx, ry: ry, color: color);
			return;
		}

		local Float is rxf: rx as Float;
		local Float is ryf: ry as Float;
		local Int is dy: 0 - ry;
		while { dy <= ry } {
			local Float is ny: (dy as Float) / ryf;
			local Float is rem: 1.0 - ny * ny;
			if { rem >= 0.0 } then {
				local Float is exactDx: rxf * Math:sqrt(value: rem);
				if { quality == RenderQuality:LOW } then {
					local Int is dx: (exactDx + 0.5) as Int;
					LoomRect:fillRect(target: target, x: cx - dx, y: cy + dy, w: dx * 2 + 1, h: 1, color: color);
				} else {
					local Int is dx: Math:floor(value: exactDx) as Int;
					local Float is frac: exactDx - (dx as Float);
					LoomRect:fillRect(target: target, x: cx - dx, y: cy + dy, w: dx * 2 + 1, h: 1, color: color);
					if { frac > 0.02 } then {
						local Int is edgeCol: FiberBlend:scaleAlpha(color: color, cov: frac);
						if { edgeCol != 0 } then {
							FiberBlend:plotClipped(target: target, px: cx - dx - 1, py: cy + dy, color: edgeCol);
							FiberBlend:plotClipped(target: target, px: cx + dx + 1, py: cy + dy, color: edgeCol);
						}
					}
				}
			}
			dy: dy + 1;
		}
	}

	local held Function of Float is ellipseSdf(Float is pcx, Float is pcy, Float is fcx, Float is fcy, Float is rxf, Float is ryf){
		local Float is nx: (pcx - fcx) / rxf;
		local Float is ny: (pcy - fcy) / ryf;
		local Float is d: Math:sqrt(value: nx * nx + ny * ny);
		if { d < 0.0001 } then {
			return 0.0 - if({ rxf < ryf }, { rxf }, { ryf });
		}
		local Float is gx: nx / rxf;
		local Float is gy: ny / ryf;
		local Float is gradLen: Math:sqrt(value: gx * gx + gy * gy);
		if { gradLen < 0.000001 } then { return 0.0; }
		return (d - 1.0) / gradLen;
	}

	local held Function is fillEllipseSdf(FiberTarget is target, Int is cx, Int is cy, Int is rx, Int is ry, Int is color){
		local Int is x0: cx - rx - 1;
		local Int is y0: cy - ry - 1;
		local Int is x1: cx + rx + 2;
		local Int is y1: cy + ry + 2;
		if { x0 < target:minX() } then { x0: target:minX(); }
		if { y0 < target:minY() } then { y0: target:minY(); }
		if { x1 > target:maxX() } then { x1: target:maxX(); }
		if { y1 > target:maxY() } then { y1: target:maxY(); }
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Float is fcx: (cx as Float) + 0.5;
		local Float is fcy: (cy as Float) + 0.5;
		local Float is rxf: rx as Float;
		local Float is ryf: ry as Float;
		local Int is baseA: (color >> 24) & 255;
		local Int is srcR: (color >> 16) & 255;
		local Int is srcG: (color >> 8) & 255;
		local Int is srcB: color & 255;
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is bw: target:width;

		local Int is py: y0;
		while { py < y1 } {
			local Float is pcy: (py as Float) + 0.5;
			local Int is rowOff: py * bw * 4;
			local Int is px: x0;
			while { px < x1 } {
				local Float is sd: LoomCurve:ellipseSdf(pcx: (px as Float) + 0.5, pcy: pcy, fcx: fcx, fcy: fcy, rxf: rxf, ryf: ryf);
				if { sd < 0.5 } then {
					local Float is cov: 0.5 - sd;
					if { cov > 1.0 } then { cov: 1.0; }
					local Int is a: ((baseA as Float) * cov + 0.5) as Int;
					if { a > 0 } then {
						local Int is off: rowOff + px * 4;
						if { a >= 255 } then {
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: color);
						} else {
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: FiberBlend:srcOver(
								dst: dst, srcA: a, srcR: srcR, srcG: srcG, srcB: srcB
							));
						}
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Fills an axis-aligned ellipse centered at ([cx], [cy]) with radii ([rx], [ry]) by sampling [sampleColor(px, py) -> Int].
	held Function is fillEllipseSampled(
		FiberTarget is target,
		Int is cx, Int is cy, Int is rx, Int is ry,
		Function of Int is sampleColor
	){
		if { !target:isValid() || rx <= 0 || ry <= 0 } then { return; }
		local Int is x0: cx - rx - 1;
		local Int is y0: cy - ry - 1;
		local Int is x1: cx + rx + 2;
		local Int is y1: cy + ry + 2;
		if { x0 < target:minX() } then { x0: target:minX(); }
		if { y0 < target:minY() } then { y0: target:minY(); }
		if { x1 > target:maxX() } then { x1: target:maxX(); }
		if { y1 > target:maxY() } then { y1: target:maxY(); }
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Float is fcx: (cx as Float) + 0.5;
		local Float is fcy: (cy as Float) + 0.5;
		local Float is rxf: rx as Float;
		local Float is ryf: ry as Float;
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is bw: target:width;

		local Int is py: y0;
		while { py < y1 } {
			local Float is pcy: (py as Float) + 0.5;
			local Int is rowOff: py * bw * 4;
			local Int is px: x0;
			while { px < x1 } {
				local Float is sd: LoomCurve:ellipseSdf(pcx: (px as Float) + 0.5, pcy: pcy, fcx: fcx, fcy: fcy, rxf: rxf, ryf: ryf);
				if { sd < 0.5 } then {
					local Float is cov: 0.5 - sd;
					if { cov > 1.0 } then { cov: 1.0; }
					local Int is col: sampleColor(px, py);
					local Int is baseA: (col >> 24) & 255;
					local Int is a: ((baseA as Float) * cov + 0.5) as Int;
					if { a > 0 } then {
						local Int is off: rowOff + px * 4;
						if { a >= 255 } then {
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: col);
						} else {
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: FiberBlend:srcOver(
								dst: dst, srcA: a,
								srcR: (col >> 16) & 255, srcG: (col >> 8) & 255, srcB: col & 255
							));
						}
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Strokes an axis-aligned ellipse centered at ([cx], [cy]) with radii ([rx], [ry]) at [quality].
	held Function is strokeEllipse(
		FiberTarget is target, Int is cx, Int is cy, Int is rx, Int is ry, Int is color, Float is thickness: 1.0,
		RenderQuality is quality: RenderQuality:HIGH
	){
		if { !target:isValid() || rx <= 0 || ry <= 0 || thickness <= 0.0 } then { return; }
		local Int is baseA: (color >> 24) & 255;
		if { baseA == 0 } then { return; }

		if { quality == RenderQuality:HIGH } then {
			LoomCurve:strokeEllipseSdf(target: target, cx: cx, cy: cy, rx: rx, ry: ry, color: color, thickness: thickness);
			return;
		}

		local Int is segs: (rx + ry) / 2;
		if { quality == RenderQuality:LOW } then {
			segs: (rx + ry) / 6;
			if { segs < 8 } then { segs: 8; }
			if { segs > 24 } then { segs: 24; }
		} else {
			if { segs < 24 } then { segs: 24; }
			if { segs > 64 } then { segs: 64; }
		}
		local Array of Int is xs: Array();
		local Array of Int is ys: Array();
		local Float is twoPi: 6.283185307179586;
		local Int is i: 0;
		while { i < segs } {
			local Float is ang: twoPi * ((i as Float) / (segs as Float));
			xs:add(item: cx + (((rx as Float) * Math:cos(value: ang)) + 0.5) as Int);
			ys:add(item: cy + (((ry as Float) * Math:sin(value: ang)) + 0.5) as Int);
			i: i + 1;
		}
		LoomLine:drawPolyline(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: true, quality: quality);
	}

	local held Function is strokeEllipseSdf(
		FiberTarget is target, Int is cx, Int is cy, Int is rx, Int is ry, Int is color, Float is thickness
	){
		local Float is halfT: thickness * 0.5;
		local Int is pad: (halfT + 2.0) as Int;
		local Int is x0: cx - rx - pad;
		local Int is y0: cy - ry - pad;
		local Int is x1: cx + rx + pad + 1;
		local Int is y1: cy + ry + pad + 1;
		if { x0 < target:minX() } then { x0: target:minX(); }
		if { y0 < target:minY() } then { y0: target:minY(); }
		if { x1 > target:maxX() } then { x1: target:maxX(); }
		if { y1 > target:maxY() } then { y1: target:maxY(); }
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Float is fcx: (cx as Float) + 0.5;
		local Float is fcy: (cy as Float) + 0.5;
		local Float is rxf: rx as Float;
		local Float is ryf: ry as Float;
		local Int is baseA: (color >> 24) & 255;
		local Int is srcR: (color >> 16) & 255;
		local Int is srcG: (color >> 8) & 255;
		local Int is srcB: color & 255;
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is bw: target:width;

		local Int is py: y0;
		while { py < y1 } {
			local Float is pcy: (py as Float) + 0.5;
			local Int is rowOff: py * bw * 4;
			local Int is px: x0;
			while { px < x1 } {
				local Float is sd: LoomCurve:ellipseSdf(pcx: (px as Float) + 0.5, pcy: pcy, fcx: fcx, fcy: fcy, rxf: rxf, ryf: ryf);
				local Float is dist: Math:abs(value: sd) - halfT;
				if { dist < 0.5 } then {
					local Float is cov: 0.5 - dist;
					if { cov > 1.0 } then { cov: 1.0; }
					local Int is a: ((baseA as Float) * cov + 0.5) as Int;
					if { a > 0 } then {
						local Int is off: rowOff + px * 4;
						if { a >= 255 } then {
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: color);
						} else {
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: FiberBlend:srcOver(
								dst: dst, srcA: a, srcR: srcR, srcG: srcG, srcB: srcB
							));
						}
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	local held Function of Int is resolveCurveSegs(Int is requested, RenderQuality is quality){
		local Int is segs: requested;
		if { quality == RenderQuality:LOW } then {
			segs: requested / 3;
			if { segs < 4 } then { segs: 4; }
			return segs;
		}
		if { quality == RenderQuality:MEDIUM } then {
			segs: (requested * 2) / 3;
			if { segs < 8 } then { segs: 8; }
			return segs;
		}
		if { segs < 48 } then { segs: 48; }
		return segs;
	}

	local held Function is flattenCubicAdaptive(
		Float is x0, Float is y0, Float is x1, Float is y1, Float is x2, Float is y2, Float is x3, Float is y3,
		Float is tol, Array of Float is outXs, Array of Float is outYs
	){
		outXs:add(item: x0);
		outYs:add(item: y0);
		local [Float] is stack: [x0, y0, x1, y1, x2, y2, x3, y3, 0.0];
		while { stack:length() >= 9 } {
			local Int is base: stack:length() - 9;
			local Float is ax0: stack:get(index: base, default: 0.0);
			local Float is ay0: stack:get(index: base + 1, default: 0.0);
			local Float is ax1: stack:get(index: base + 2, default: 0.0);
			local Float is ay1: stack:get(index: base + 3, default: 0.0);
			local Float is ax2: stack:get(index: base + 4, default: 0.0);
			local Float is ay2: stack:get(index: base + 5, default: 0.0);
			local Float is ax3: stack:get(index: base + 6, default: 0.0);
			local Float is ay3: stack:get(index: base + 7, default: 0.0);
			local Float is depth: stack:get(index: base + 8, default: 0.0);
			local Int is rm: 0;
			while { rm < 9 } { stack:pop(); rm: rm + 1; }

			local Float is d1x: ax1 - (ax0 + (ax3 - ax0) * 0.3333333);
			local Float is d1y: ay1 - (ay0 + (ay3 - ay0) * 0.3333333);
			local Float is d2x: ax2 - (ax0 + (ax3 - ax0) * 0.6666667);
			local Float is d2y: ay2 - (ay0 + (ay3 - ay0) * 0.6666667);
			local Float is err: Math:abs(value: d1x) + Math:abs(value: d1y);
			local Float is err2: Math:abs(value: d2x) + Math:abs(value: d2y);
			if { err2 > err } then { err: err2; }
			if { err <= tol || depth >= 7.5 } then {
				outXs:add(item: ax3);
				outYs:add(item: ay3);
			} else {
				local Float is m01x: (ax0 + ax1) * 0.5; local Float is m01y: (ay0 + ay1) * 0.5;
				local Float is m12x: (ax1 + ax2) * 0.5; local Float is m12y: (ay1 + ay2) * 0.5;
				local Float is m23x: (ax2 + ax3) * 0.5; local Float is m23y: (ay2 + ay3) * 0.5;
				local Float is m012x: (m01x + m12x) * 0.5; local Float is m012y: (m01y + m12y) * 0.5;
				local Float is m123x: (m12x + m23x) * 0.5; local Float is m123y: (m12y + m23y) * 0.5;
				local Float is mx: (m012x + m123x) * 0.5; local Float is my: (m012y + m123y) * 0.5;
				local Float is nd: depth + 1.0;
				stack:push(item: mx); stack:push(item: my);
				stack:push(item: m123x); stack:push(item: m123y);
				stack:push(item: m23x); stack:push(item: m23y);
				stack:push(item: ax3); stack:push(item: ay3);
				stack:push(item: nd);
				stack:push(item: ax0); stack:push(item: ay0);
				stack:push(item: m01x); stack:push(item: m01y);
				stack:push(item: m012x); stack:push(item: m012y);
				stack:push(item: mx); stack:push(item: my);
				stack:push(item: nd);
			}
		}
	}

	## Draws a quadratic Bezier curve from ([x0], [y0]) via ([cx], [cy]) to ([x1], [y1]) at [quality].
	held Function is drawQuadBezier(
		FiberTarget is target,
		Int is x0, Int is y0,
		Int is cx, Int is cy,
		Int is x1, Int is y1,
		Int is color,
		Float is thickness: 1.0,
		Int is segments: 24,
		RenderQuality is quality: RenderQuality:HIGH
	){
		local Float is tol: if({ quality == RenderQuality:LOW }, { 1.5 }, { if({ quality == RenderQuality:HIGH }, { 0.2 }, { 0.5 }) });
		local Float is fx0: x0 as Float; local Float is fy0: y0 as Float;
		local Float is fcx: cx as Float; local Float is fcy: cy as Float;
		local Float is fx1: x1 as Float; local Float is fy1: y1 as Float;
		local Float is c1x: fx0 + (fcx - fx0) * 0.6666667;
		local Float is c1y: fy0 + (fcy - fy0) * 0.6666667;
		local Float is c2x: fx1 + (fcx - fx1) * 0.6666667;
		local Float is c2y: fy1 + (fcy - fy1) * 0.6666667;
		local Array of Float is xs: Array();
		local Array of Float is ys: Array();
		LoomCurve:flattenCubicAdaptive(
			x0: fx0, y0: fy0, x1: c1x, y1: c1y, x2: c2x, y2: c2y, x3: fx1, y3: fy1,
			tol: tol, outXs: xs, outYs: ys
		);
		LoomLine:drawPolylineF(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: false, quality: quality);
	}

	## Draws a cubic Bezier curve from ([x0], [y0]) via ([cx0], [cy0]), ([cx1], [cy1]) to ([x1], [y1]) at [quality].
	held Function is drawCubicBezier(
		FiberTarget is target,
		Int is x0, Int is y0,
		Int is cx0, Int is cy0,
		Int is cx1, Int is cy1,
		Int is x1, Int is y1,
		Int is color,
		Float is thickness: 1.0,
		Int is segments: 32,
		RenderQuality is quality: RenderQuality:HIGH
	){
		local Float is tol: if({ quality == RenderQuality:LOW }, { 1.5 }, { if({ quality == RenderQuality:HIGH }, { 0.2 }, { 0.5 }) });
		local Array of Float is xs: Array();
		local Array of Float is ys: Array();
		LoomCurve:flattenCubicAdaptive(
			x0: x0 as Float, y0: y0 as Float, x1: cx0 as Float, y1: cy0 as Float,
			x2: cx1 as Float, y2: cy1 as Float, x3: x1 as Float, y3: y1 as Float,
			tol: tol, outXs: xs, outYs: ys
		);
		LoomLine:drawPolylineF(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: false, quality: quality);
	}
}
