#! Package base:loom
#! Anti-aliased line, polyline, dashed-line, and arrow rasterizers targeting [FiberTarget].

## Stateless 2D line and polyline drawing primitives.
Class is LoomLine{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberBlend, FiberTarget, RenderQuality]]
	];

	## Draws a line segment from ([x0], [y0]) to ([x1], [y1]) with [thickness] and [quality].
	held Function is drawLine(
		FiberTarget is target, Int is x0, Int is y0, Int is x1, Int is y1, Int is color, Float is thickness: 1.0,
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		LoomLine:drawLineF(
			target: target,
			x0: (x0 as Float) + 0.5, y0: (y0 as Float) + 0.5,
			x1: (x1 as Float) + 0.5, y1: (y1 as Float) + 0.5,
			color: color, thickness: thickness, quality: quality
		);
	}

	## Draws a sub-pixel line segment from ([x0], [y0]) to ([x1], [y1]) with [thickness] and [quality].
	held Function is drawLineF(
		FiberTarget is target, Float is x0, Float is y0, Float is x1, Float is y1, Int is color, Float is thickness: 1.0,
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		if { !target:isValid() || thickness <= 0.0 || color == 0 } then { return; }
		local Int is baseA: (color >> 24) & 255;
		if { baseA == 0 } then { return; }

		local Float is ax0: x0;
		local Float is ay0: y0;
		local Float is ax1: x1;
		local Float is ay1: y1;
		local Float is halfT: thickness * 0.5;
		local Int is pad: (halfT + 1.5) as Int;

		local Int is minX: (Math:floor(value: if({ x0 < x1 }, { x0 }, { x1 })) as Int) - pad;
		local Int is maxX: (Math:ceil(value: if({ x0 > x1 }, { x0 }, { x1 })) as Int) + pad;
		local Int is minY: (Math:floor(value: if({ y0 < y1 }, { y0 }, { y1 })) as Int) - pad;
		local Int is maxY: (Math:ceil(value: if({ y0 > y1 }, { y0 }, { y1 })) as Int) + pad;

		local Int is cX0: target:minX();
		local Int is cY0: target:minY();
		local Int is cX1: target:maxX();
		local Int is cY1: target:maxY();
		if { minX < cX0 } then { minX: cX0; }
		if { minY < cY0 } then { minY: cY0; }
		if { maxX >= cX1 } then { maxX: cX1 - 1; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minX > maxX || minY > maxY } then { return; }

		local Int is pixelsPtr: target:pixelsPtr;
		local Int is cw: target:width;
		local Float is vx: ax1 - ax0;
		local Float is vy: ay1 - ay0;
		local Float is lenSq: vx * vx + vy * vy;
		local Int is srcR: (color >> 16) & 255;
		local Int is srcG: (color >> 8) & 255;
		local Int is srcB: color & 255;

		local Float is absVx: Math:abs(value: vx);
		local Float is absVy: Math:abs(value: vy);
		local Int is band: pad * 2 + 1;

		if { absVx >= absVy } then {
			local Float is slope: if({ absVx > 0.0001 }, { vy / vx }, { 0.0 });
			local Int is px: minX;
			while { px <= maxX } {
				local Float is pcx: (px as Float) + 0.5;
				local Float is yCenter: ay0 + (pcx - ax0) * slope;
				local Int is yStart: (Math:floor(value: yCenter) as Int) - band;
				local Int is yEnd: (Math:ceil(value: yCenter) as Int) + band;
				if { yStart < minY } then { yStart: minY; }
				if { yEnd > maxY } then { yEnd: maxY; }
				local Float is dx: pcx - ax0;
				local Int is py: yStart;
				while { py <= yEnd } {
					local Float is dy: ((py as Float) + 0.5) - ay0;
					local Float is t: if({ lenSq > 0.0001 }, {
						Math:clamp01(val: (dx * vx + dy * vy) / lenSq)
					}, { 0.0 });
					local Float is qx: dx - vx * t;
					local Float is qy: dy - vy * t;
					local Float is dist: Math:sqrt(value: qx * qx + qy * qy);
					local Float is cov: Math:clamp01(val: halfT + 0.5 - dist);
					if { quality == RenderQuality:LOW } then {
						cov: if({ dist <= halfT + 0.25 }, { 1.0 }, { 0.0 });
					}
					if { cov > 0.001 } then {
						local Int is a: (((baseA as Float) * cov) + 0.5) as Int;
						if { a > 0 } then {
							local Int is off: (py * cw + px) * 4;
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: FiberBlend:srcOver(dst: dst, srcA: a, srcR: srcR, srcG: srcG, srcB: srcB));
						}
					}
					py: py + 1;
				}
				px: px + 1;
			}
		} else {
			local Float is invSlope: vx / vy;
			local Int is py: minY;
			while { py <= maxY } {
				local Float is pcy: (py as Float) + 0.5;
				local Float is xCenter: ax0 + (pcy - ay0) * invSlope;
				local Int is xStart: (Math:floor(value: xCenter) as Int) - band;
				local Int is xEnd: (Math:ceil(value: xCenter) as Int) + band;
				if { xStart < minX } then { xStart: minX; }
				if { xEnd > maxX } then { xEnd: maxX; }
				local Float is dy: pcy - ay0;
				local Int is px: xStart;
				while { px <= xEnd } {
					local Float is dx: ((px as Float) + 0.5) - ax0;
					local Float is t: if({ lenSq > 0.0001 }, {
						Math:clamp01(val: (dx * vx + dy * vy) / lenSq)
					}, { 0.0 });
					local Float is qx: dx - vx * t;
					local Float is qy: dy - vy * t;
					local Float is dist: Math:sqrt(value: qx * qx + qy * qy);
					local Float is cov: Math:clamp01(val: halfT + 0.5 - dist);
					if { quality == RenderQuality:LOW } then {
						cov: if({ dist <= halfT + 0.25 }, { 1.0 }, { 0.0 });
					}
					if { cov > 0.001 } then {
						local Int is a: (((baseA as Float) * cov) + 0.5) as Int;
						if { a > 0 } then {
							local Int is off: (py * cw + px) * 4;
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
							Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: FiberBlend:srcOver(dst: dst, srcA: a, srcR: srcR, srcG: srcG, srcB: srcB));
						}
					}
					px: px + 1;
				}
				py: py + 1;
			}
		}
	}

	local held Function is blendGradientPixel(
		Int is pixelsPtr, Int is cw, Int is px, Int is py,
		Float is dx, Float is dy, Float is vx, Float is vy, Float is lenSq,
		Float is halfT, RenderQuality is quality,
		Int is a0, Int is r0, Int is g0, Int is b0,
		Int is a1, Int is r1, Int is g1, Int is b1
	){
		local Float is t: if({ lenSq > 0.0001 }, { Math:clamp01(val: (dx * vx + dy * vy) / lenSq) }, { 0.0 });
		local Float is qx: dx - vx * t;
		local Float is qy: dy - vy * t;
		local Float is dist: Math:sqrt(value: qx * qx + qy * qy);
		local Float is cov: Math:clamp01(val: halfT + 0.5 - dist);
		if { quality == RenderQuality:LOW } then {
			cov: if({ dist <= halfT + 0.25 }, { 1.0 }, { 0.0 });
		}
		if { cov <= 0.001 } then { return; }
		local Float is inv: 1.0 - t;
		local Int is interpA: (((a0 as Float) * inv + (a1 as Float) * t) + 0.5) as Int;
		local Int is a: (((interpA as Float) * cov) + 0.5) as Int;
		if { a <= 0 } then { return; }
		local Int is srcR: (((r0 as Float) * inv + (r1 as Float) * t) + 0.5) as Int;
		local Int is srcG: (((g0 as Float) * inv + (g1 as Float) * t) + 0.5) as Int;
		local Int is srcB: (((b0 as Float) * inv + (b1 as Float) * t) + 0.5) as Int;
		local Int is off: (py * cw + px) * 4;
		local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
		Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: FiberBlend:srcOver(dst: dst, srcA: a, srcR: srcR, srcG: srcG, srcB: srcB));
	}

	## Draws a sub-pixel line segment from ([x0], [y0]) to ([x1], [y1]) with a per-pixel color gradient.
	held Function is drawLineGradientF(
		FiberTarget is target,
		Float is x0, Float is y0,
		Float is x1, Float is y1,
		Int is color0, Int is color1,
		Float is thickness: 1.0,
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		if { color0 == color1 } then {
			LoomLine:drawLineF(target: target, x0: x0, y0: y0, x1: x1, y1: y1, color: color0, thickness: thickness, quality: quality);
			return;
		}
		if { !target:isValid() || thickness <= 0.0 } then { return; }
		local Int is a0: (color0 >> 24) & 255;
		local Int is a1: (color1 >> 24) & 255;
		if { a0 == 0 && a1 == 0 } then { return; }

		local Float is halfT: thickness * 0.5;
		local Int is pad: (halfT + 1.5) as Int;
		local Int is minX: (Math:floor(value: if({ x0 < x1 }, { x0 }, { x1 })) as Int) - pad;
		local Int is maxX: (Math:ceil(value: if({ x0 > x1 }, { x0 }, { x1 })) as Int) + pad;
		local Int is minY: (Math:floor(value: if({ y0 < y1 }, { y0 }, { y1 })) as Int) - pad;
		local Int is maxY: (Math:ceil(value: if({ y0 > y1 }, { y0 }, { y1 })) as Int) + pad;

		local Int is cX0: target:minX();
		local Int is cY0: target:minY();
		local Int is cX1: target:maxX();
		local Int is cY1: target:maxY();
		if { minX < cX0 } then { minX: cX0; }
		if { minY < cY0 } then { minY: cY0; }
		if { maxX >= cX1 } then { maxX: cX1 - 1; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minX > maxX || minY > maxY } then { return; }

		local Int is pixelsPtr: target:pixelsPtr;
		local Int is cw: target:width;
		local Float is vx: x1 - x0;
		local Float is vy: y1 - y0;
		local Float is lenSq: vx * vx + vy * vy;
		local Int is r0: (color0 >> 16) & 255;
		local Int is g0: (color0 >> 8) & 255;
		local Int is b0: color0 & 255;
		local Int is r1: (color1 >> 16) & 255;
		local Int is g1: (color1 >> 8) & 255;
		local Int is b1: color1 & 255;

		local Float is absVx: Math:abs(value: vx);
		local Float is absVy: Math:abs(value: vy);
		local Int is band: pad * 2 + 1;

		if { absVx >= absVy } then {
			local Float is slope: if({ absVx > 0.0001 }, { vy / vx }, { 0.0 });
			local Int is px: minX;
			while { px <= maxX } {
				local Float is pcx: (px as Float) + 0.5;
				local Float is yCenter: y0 + (pcx - x0) * slope;
				local Int is yStart: (Math:floor(value: yCenter) as Int) - band;
				local Int is yEnd: (Math:ceil(value: yCenter) as Int) + band;
				if { yStart < minY } then { yStart: minY; }
				if { yEnd > maxY } then { yEnd: maxY; }
				local Float is dx: pcx - x0;
				local Int is py: yStart;
				while { py <= yEnd } {
					LoomLine:blendGradientPixel(
						pixelsPtr: pixelsPtr, cw: cw, px: px, py: py,
						dx: dx, dy: ((py as Float) + 0.5) - y0, vx: vx, vy: vy, lenSq: lenSq,
						halfT: halfT, quality: quality, a0: a0, r0: r0, g0: g0, b0: b0, a1: a1, r1: r1, g1: g1, b1: b1
					);
					py: py + 1;
				}
				px: px + 1;
			}
		} else {
			local Float is invSlope: vx / vy;
			local Int is py: minY;
			while { py <= maxY } {
				local Float is pcy: (py as Float) + 0.5;
				local Float is xCenter: x0 + (pcy - y0) * invSlope;
				local Int is xStart: (Math:floor(value: xCenter) as Int) - band;
				local Int is xEnd: (Math:ceil(value: xCenter) as Int) + band;
				if { xStart < minX } then { xStart: minX; }
				if { xEnd > maxX } then { xEnd: maxX; }
				local Float is dy: pcy - y0;
				local Int is px: xStart;
				while { px <= xEnd } {
					LoomLine:blendGradientPixel(
						pixelsPtr: pixelsPtr, cw: cw, px: px, py: py,
						dx: ((px as Float) + 0.5) - x0, dy: dy, vx: vx, vy: vy, lenSq: lenSq,
						halfT: halfT, quality: quality, a0: a0, r0: r0, g0: g0, b0: b0, a1: a1, r1: r1, g1: g1, b1: b1
					);
					px: px + 1;
				}
				py: py + 1;
			}
		}
	}

	## Draws a connected polyline through ([xs], [ys]), optionally closing the loop.
	held Function is drawPolyline(
		FiberTarget is target,
		Array of Int is xs,
		Array of Int is ys,
		Int is color,
		Float is thickness: 1.0,
		Boolean is closed: false,
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 2 } then { return; }
		local Int is i: 0;
		while { i + 1 < n } {
			LoomLine:drawLine(
				target: target,
				x0: xs:get(index: i),
				y0: ys:get(index: i),
				x1: xs:get(index: i + 1),
				y1: ys:get(index: i + 1),
				color: color,
				thickness: thickness,
				quality: quality
			);
			i: i + 1;
		}
		if { closed && n >= 3 } then {
			LoomLine:drawLine(
				target: target,
				x0: xs:get(index: n - 1),
				y0: ys:get(index: n - 1),
				x1: xs:get(index: 0),
				y1: ys:get(index: 0),
				color: color,
				thickness: thickness,
				quality: quality
			);
		}
	}

	## Draws a connected sub-pixel polyline through ([xs], [ys]), optionally closing the loop.
	held Function is drawPolylineF(
		FiberTarget is target,
		Array of Float is xs,
		Array of Float is ys,
		Int is color,
		Float is thickness: 1.0,
		Boolean is closed: false,
		RenderQuality is quality: RenderQuality:MEDIUM,
		Float is scaleX: 1.0,
		Float is scaleY: 1.0,
		Float is biasX: 0.0,
		Float is biasY: 0.0
	){
		if { !target:isValid() || thickness <= 0.0 || color == 0 } then { return; }
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 2 } then { return; }
		local Float is pad: thickness * 0.5 + 2.0;
		local Float is cX0: (target:minX() as Float) - pad;
		local Float is cY0: (target:minY() as Float) - pad;
		local Float is cX1: (target:maxX() as Float) + pad;
		local Float is cY1: (target:maxY() as Float) + pad;
		local Int is i: 0;
		while { i + 1 < n } {
			local Float is ax: xs:get(index: i) * scaleX + biasX;
			local Float is ay: ys:get(index: i) * scaleY + biasY;
			local Float is bx: xs:get(index: i + 1) * scaleX + biasX;
			local Float is by: ys:get(index: i + 1) * scaleY + biasY;
			if { !(ay < cY0 && by < cY0) && !(ay > cY1 && by > cY1) && !(ax < cX0 && bx < cX0) && !(ax > cX1 && bx > cX1) } then {
				LoomLine:drawLineF(
					target: target, x0: ax, y0: ay, x1: bx, y1: by,
					color: color, thickness: thickness, quality: quality
				);
			}
			i: i + 1;
		}
		if { closed && n >= 3 } then {
			local Float is ax: xs:get(index: n - 1) * scaleX + biasX;
			local Float is ay: ys:get(index: n - 1) * scaleY + biasY;
			local Float is bx: xs:get(index: 0) * scaleX + biasX;
			local Float is by: ys:get(index: 0) * scaleY + biasY;
			if { !(ay < cY0 && by < cY0) && !(ay > cY1 && by > cY1) && !(ax < cX0 && bx < cX0) && !(ax > cX1 && bx > cX1) } then {
				LoomLine:drawLineF(
					target: target, x0: ax, y0: ay, x1: bx, y1: by,
					color: color, thickness: thickness, quality: quality
				);
			}
		}
	}

	## Draws a dashed line segment from ([x0], [y0]) to ([x1], [y1]).
	held Function is drawDashedLine(
		FiberTarget is target,
		Int is x0,
		Int is y0,
		Int is x1,
		Int is y1,
		Int is color,
		Float is thickness: 1.0,
		Float is dashLen: 6.0,
		Float is gapLen: 4.0
	){
		local Float is dx: (x1 - x0) as Float;
		local Float is dy: (y1 - y0) as Float;
		local Float is dist: Math:sqrt(value: dx * dx + dy * dy);
		if { dist < 0.5 || dashLen <= 0.0 } then {
			LoomLine:drawLine(target: target, x0: x0, y0: y0, x1: x1, y1: y1, color: color, thickness: thickness);
			return;
		}
		local Float is ux: dx / dist;
		local Float is uy: dy / dist;
		local Float is step: dashLen + if({ gapLen > 0.0 }, { gapLen }, { 0.0 });
		local Float is pos: 0.0;
		while { pos < dist } {
			local Float is endPos: pos + dashLen;
			if { endPos > dist } then { endPos: dist; }
			local Int is sx0: x0 + ((ux * pos) + 0.5) as Int;
			local Int is sy0: y0 + ((uy * pos) + 0.5) as Int;
			local Int is sx1: x0 + ((ux * endPos) + 0.5) as Int;
			local Int is sy1: y0 + ((uy * endPos) + 0.5) as Int;
			LoomLine:drawLine(target: target, x0: sx0, y0: sy0, x1: sx1, y1: sy1, color: color, thickness: thickness);
			pos: pos + step;
		}
	}

	## Draws an arrow from ([x0], [y0]) to ([x1], [y1]) with a triangular arrowhead of [headSize] px.
	held Function is drawArrow(
		FiberTarget is target,
		Int is x0,
		Int is y0,
		Int is x1,
		Int is y1,
		Int is color,
		Float is thickness: 1.5,
		Float is headSize: 8.0
	){
		LoomLine:drawLine(target: target, x0: x0, y0: y0, x1: x1, y1: y1, color: color, thickness: thickness);
		local Float is dx: (x1 - x0) as Float;
		local Float is dy: (y1 - y0) as Float;
		local Float is len: Math:sqrt(value: dx * dx + dy * dy);
		if { len < 1.0 || headSize <= 0.0 } then { return; }
		local Float is ux: dx / len;
		local Float is uy: dy / len;
		local Float is nx: 0.0 - uy;
		local Float is ny: ux;
		local Float is backX: (x1 as Float) - ux * headSize;
		local Float is backY: (y1 as Float) - uy * headSize;
		local Float is wing: headSize * 0.45;
		local Int is wx1: (backX + nx * wing + 0.5) as Int;
		local Int is wy1: (backY + ny * wing + 0.5) as Int;
		local Int is wx2: (backX - nx * wing + 0.5) as Int;
		local Int is wy2: (backY - ny * wing + 0.5) as Int;
		LoomLine:drawLine(target: target, x0: x1, y0: y1, x1: wx1, y1: wy1, color: color, thickness: thickness);
		LoomLine:drawLine(target: target, x0: x1, y0: y1, x1: wx2, y1: wy2, color: color, thickness: thickness);
	}
}
