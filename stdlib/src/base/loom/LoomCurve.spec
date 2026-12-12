#! Package base:loom
#! Circle, ellipse, and quadratic/cubic Bezier curve rasterization targeting [FiberTarget].

## Stateless 2D curve, circle, and ellipse drawing primitives.
Class is LoomCurve{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberBlend, FiberTarget]],
		['base', 'loom', [LoomLine, LoomRect]]
	];

	## Fills a solid circle centered at ([cx], [cy]) with radius [r].
	held Function is fillCircle(FiberTarget is target, Int is cx, Int is cy, Int is r, Int is color){
		if { r <= 0 } then { return; }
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
	}

	## Draws a 1px circle outline centered at ([cx], [cy]) with radius [r].
	held Function is strokeCircle(FiberTarget is target, Int is cx, Int is cy, Int is r, Int is color){
		if { r <= 0 } then { return; }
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

	## Fills an axis-aligned ellipse centered at ([cx], [cy]) with radii ([rx], [ry]).
	held Function is fillEllipse(FiberTarget is target, Int is cx, Int is cy, Int is rx, Int is ry, Int is color){
		if { rx <= 0 || ry <= 0 } then { return; }
		local Float is rxf: rx as Float;
		local Float is ryf: ry as Float;
		local Int is dy: 0 - ry;
		while { dy <= ry } {
			local Float is ny: (dy as Float) / ryf;
			local Float is rem: 1.0 - ny * ny;
			if { rem >= 0.0 } then {
				local Int is dx: ((rxf * Math:sqrt(value: rem)) + 0.5) as Int;
				LoomRect:fillRect(target: target, x: cx - dx, y: cy + dy, w: dx * 2 + 1, h: 1, color: color);
			}
			dy: dy + 1;
		}
	}

	## Strokes an axis-aligned ellipse centered at ([cx], [cy]) with radii ([rx], [ry]).
	held Function is strokeEllipse(FiberTarget is target, Int is cx, Int is cy, Int is rx, Int is ry, Int is color, Float is thickness: 1.0){
		if { rx <= 0 || ry <= 0 || thickness <= 0.0 } then { return; }
		local Int is segs: ((rx + ry) / 2);
		if { segs < 24 } then { segs: 24; }
		if { segs > 128 } then { segs: 128; }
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
		LoomLine:drawPolyline(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: true);
	}

	## Draws a quadratic Bezier curve from ([x0], [y0]) via ([cx], [cy]) to ([x1], [y1]).
	held Function is drawQuadBezier(
		FiberTarget is target,
		Int is x0, Int is y0,
		Int is cx, Int is cy,
		Int is x1, Int is y1,
		Int is color,
		Float is thickness: 1.0,
		Int is segments: 24
	){
		local Int is segs: if({ segments < 4 }, { 4 }, { segments });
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
		LoomLine:drawPolyline(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: false);
	}

	## Draws a cubic Bezier curve from ([x0], [y0]) via ([cx0], [cy0]), ([cx1], [cy1]) to ([x1], [y1]).
	held Function is drawCubicBezier(
		FiberTarget is target,
		Int is x0, Int is y0,
		Int is cx0, Int is cy0,
		Int is cx1, Int is cy1,
		Int is x1, Int is y1,
		Int is color,
		Float is thickness: 1.0,
		Int is segments: 32
	){
		local Int is segs: if({ segments < 4 }, { 4 }, { segments });
		local Array of Int is xs: Array();
		local Array of Int is ys: Array();
		local Int is i: 0;
		while { i <= segs } {
			local Float is t: (i as Float) / (segs as Float);
			local Float is u: 1.0 - t;
			local Float is u2: u * u;
			local Float is t2: t * t;
			local Float is b0: u2 * u;
			local Float is b1: 3.0 * u2 * t;
			local Float is b2: 3.0 * u * t2;
			local Float is b3: t2 * t;
			local Float is px: b0 * (x0 as Float) + b1 * (cx0 as Float) + b2 * (cx1 as Float) + b3 * (x1 as Float);
			local Float is py: b0 * (y0 as Float) + b1 * (cy0 as Float) + b2 * (cy1 as Float) + b3 * (y1 as Float);
			xs:add(item: (px + 0.5) as Int);
			ys:add(item: (py + 0.5) as Int);
			i: i + 1;
		}
		LoomLine:drawPolyline(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: false);
	}
}
