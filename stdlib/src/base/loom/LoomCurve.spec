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
		local Int is segs: LoomCurve:resolveCurveSegs(requested: segments, quality: quality);
		local Array of Int is xs: Array();
		local Array of Int is ys: Array();
		local Int is i: 0;
		while { i <= segs } {
			local Float is t: (i as Float) / (segs as Float);
			local Float is u: 1.0 - t;
			local Float is px: u * u * (x0 as Float) + 2.0 * u * t * (cx as Float) + t * t * (x1 as Float);
			local Float is py: u * u * (y0 as Float) + 2.0 * u * t * (cy as Float) + t * t * (y1 as Float);
			xs:add(item: (px + 0.5) as Int);
			ys:add(item: (py + 0.5) as Int);
			i: i + 1;
		}
		LoomLine:drawPolyline(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: false, quality: quality);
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
		local Int is segs: LoomCurve:resolveCurveSegs(requested: segments, quality: quality);
		local Array of Int is xs: Array();
		local Array of Int is ys: Array();
		local Int is i: 0;
		while { i <= segs } {
			local Float is t: (i as Float) / (segs as Float);
			local Float is u: 1.0 - t;
			local Float is u2: u * u;
			local Float is t2: t * t;
			local Float is a: u2 * u;
			local Float is b: 3.0 * u2 * t;
			local Float is c: 3.0 * u * t2;
			local Float is d: t2 * t;
			local Float is px: a * (x0 as Float) + b * (cx0 as Float) + c * (cx1 as Float) + d * (x1 as Float);
			local Float is py: a * (y0 as Float) + b * (cy0 as Float) + c * (cy1 as Float) + d * (y1 as Float);
			xs:add(item: (px + 0.5) as Int);
			ys:add(item: (py + 0.5) as Int);
			i: i + 1;
		}
		LoomLine:drawPolyline(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: false, quality: quality);
	}
}
