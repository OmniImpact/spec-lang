#! Package base:loom
#! Reusable per-pixel stroke color accumulator for blending overlapping anti-aliased line segments.

## Accumulates per-pixel weighted RGB and max coverage across multiple line segments, then composites once onto a [FiberTarget].
Class is LoomLineAccum{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'fiber', [FiberBlend, FiberTarget, RenderQuality]]
	];

	local Int is bufPtr: 0;
	local Int is capBytes: 0;
	local Int is originX: 0;
	local Int is originY: 0;
	local Int is width: 0;
	local Int is height: 0;
	local Int is dirtyMinX: 0;
	local Int is dirtyMinY: 0;
	local Int is dirtyMaxX: -1;
	local Int is dirtyMaxY: -1;

	## Prepares the accumulator for a stroke pass covering ([originX], [originY], [width], [height]).
	Function is begin(Int is originX, Int is originY, Int is width, Int is height){
		:originX: originX;
		:originY: originY;
		:width: width;
		:height: height;
		dirtyMinX: width;
		dirtyMinY: height;
		dirtyMaxX: -1;
		dirtyMaxY: -1;
		if { width <= 0 || height <= 0 } then { return; }
		local Int is needBytes: width * height * 40;
		if { needBytes > capBytes } then {
			if { bufPtr != 0 } then { Mem:free(ptr: bufPtr); }
			bufPtr: Mem:alloc(bytes: needBytes);
			capBytes: if({ bufPtr != 0 }, { needBytes }, { 0 });
		}
		if { bufPtr != 0 } then {
			Mem:set(dst: bufPtr, byteVal: 0, bytes: needBytes);
		}
	}

	## Releases the backing accumulation buffer.
	Function is dispose(){
		if { bufPtr != 0 } then {
			Mem:free(ptr: bufPtr);
			bufPtr: 0;
			capBytes: 0;
		}
		width: 0;
		height: 0;
		dirtyMaxX: -1;
		dirtyMaxY: -1;
	}

	## Ensures native memory is freed if the accumulator is reclaimed without an explicit [dispose].
	replace Function is destroy(){
		dispose();
	}

	local held Function of Int is pixelWeight(Int is a, Int is r, Int is g, Int is b, Boolean is tintWeighted){
		if { !tintWeighted } then { return a; }
		local Int is hi: if({ r > g }, { r }, { g });
		if { b > hi } then { hi: b; }
		local Int is lo: if({ r < g }, { r }, { g });
		if { b < lo } then { lo: b; }
		local Int is chroma: hi - lo;
		return a * (1 + (chroma * 31) / 255);
	}

	## Rasterizes a sub-pixel line segment from ([x0], [y0]) to ([x1], [y1]) with a per-pixel color gradient into the accumulator.
	Function is drawLineGradientF(
		Float is x0, Float is y0,
		Float is x1, Float is y1,
		Int is color0, Int is color1,
		Float is thickness: 1.0,
		RenderQuality is quality: RenderQuality:MEDIUM,
		Boolean is tintWeighted: false
	){
		if { bufPtr == 0 || width <= 0 || height <= 0 || thickness <= 0.0 } then { return; }
		local Int is a0: (color0 >> 24) & 255;
		local Int is a1: (color1 >> 24) & 255;
		if { a0 == 0 && a1 == 0 } then { return; }

		local Float is halfT: thickness * 0.5;
		local Int is pad: (halfT + 1.5) as Int;
		local Int is minX: (Math:floor(value: if({ x0 < x1 }, { x0 }, { x1 })) as Int) - pad;
		local Int is maxX: (Math:ceil(value: if({ x0 > x1 }, { x0 }, { x1 })) as Int) + pad;
		local Int is minY: (Math:floor(value: if({ y0 < y1 }, { y0 }, { y1 })) as Int) - pad;
		local Int is maxY: (Math:ceil(value: if({ y0 > y1 }, { y0 }, { y1 })) as Int) + pad;

		local Int is limX1: originX + width - 1;
		local Int is limY1: originY + height - 1;
		if { minX < originX } then { minX: originX; }
		if { minY < originY } then { minY: originY; }
		if { maxX > limX1 } then { maxX: limX1; }
		if { maxY > limY1 } then { maxY: limY1; }
		if { minX > maxX || minY > maxY } then { return; }

		local Int is lMinX: minX - originX;
		local Int is lMaxX: maxX - originX;
		local Int is lMinY: minY - originY;
		local Int is lMaxY: maxY - originY;
		if { lMinX < dirtyMinX } then { dirtyMinX: lMinX; }
		if { lMinY < dirtyMinY } then { dirtyMinY: lMinY; }
		if { lMaxX > dirtyMaxX } then { dirtyMaxX: lMaxX; }
		if { lMaxY > dirtyMaxY } then { dirtyMaxY: lMaxY; }

		local Float is vx: x1 - x0;
		local Float is vy: y1 - y0;
		local Float is lenSq: vx * vx + vy * vy;
		local Boolean is isSolid: color0 == color1;
		local Int is r0: (color0 >> 16) & 255;
		local Int is g0: (color0 >> 8) & 255;
		local Int is b0: color0 & 255;
		local Int is r1: (color1 >> 16) & 255;
		local Int is g1: (color1 >> 8) & 255;
		local Int is b1: color1 & 255;

		local Int is py: minY;
		while { py <= maxY } {
			local Float is pcy: (py as Float) + 0.5;
			local Int is rowBase: (py - originY) * width;
			local Int is px: minX;
			while { px <= maxX } {
				local Float is pcx: (px as Float) + 0.5;
				local Float is dx: pcx - x0;
				local Float is dy: pcy - y0;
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
					local Int is interpA: a0;
					local Int is srcR: r0;
					local Int is srcG: g0;
					local Int is srcB: b0;
					if { !isSolid } then {
						local Float is inv: 1.0 - t;
						interpA: (((a0 as Float) * inv + (a1 as Float) * t) + 0.5) as Int;
						srcR: (((r0 as Float) * inv + (r1 as Float) * t) + 0.5) as Int;
						srcG: (((g0 as Float) * inv + (g1 as Float) * t) + 0.5) as Int;
						srcB: (((b0 as Float) * inv + (b1 as Float) * t) + 0.5) as Int;
					}
					local Int is a: (((interpA as Float) * cov) + 0.5) as Int;
					if { a > 0 } then {
						local Int is w: LoomLineAccum:pixelWeight(a: a, r: srcR, g: srcG, b: srcB, tintWeighted: tintWeighted);
						local Int is off: (rowBase + (px - originX)) * 40;
						Mem:storeI64(ptr: bufPtr, byteOffset: off, val: Mem:loadI64(ptr: bufPtr, byteOffset: off) + srcR * w);
						Mem:storeI64(ptr: bufPtr, byteOffset: off + 8, val: Mem:loadI64(ptr: bufPtr, byteOffset: off + 8) + srcG * w);
						Mem:storeI64(ptr: bufPtr, byteOffset: off + 16, val: Mem:loadI64(ptr: bufPtr, byteOffset: off + 16) + srcB * w);
						Mem:storeI64(ptr: bufPtr, byteOffset: off + 24, val: Mem:loadI64(ptr: bufPtr, byteOffset: off + 24) + w);
						local Int is prevA: Mem:loadI64(ptr: bufPtr, byteOffset: off + 32);
						if { a > prevA } then {
							Mem:storeI64(ptr: bufPtr, byteOffset: off + 32, val: a);
						}
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Composites all accumulated stroke pixels onto [target] using [FiberBlend:srcOver].
	Function is composite(FiberTarget is target){
		if { bufPtr == 0 || !target:isValid() || dirtyMaxX < dirtyMinX || dirtyMaxY < dirtyMinY } then { return; }
		local Int is cX0: target:minX();
		local Int is cY0: target:minY();
		local Int is cX1: target:maxX() - 1;
		local Int is cY1: target:maxY() - 1;

		local Int is startX: originX + dirtyMinX;
		local Int is endX: originX + dirtyMaxX;
		local Int is startY: originY + dirtyMinY;
		local Int is endY: originY + dirtyMaxY;
		if { startX < cX0 } then { startX: cX0; }
		if { startY < cY0 } then { startY: cY0; }
		if { endX > cX1 } then { endX: cX1; }
		if { endY > cY1 } then { endY: cY1; }
		if { startX > endX || startY > endY } then { return; }

		local Int is pixelsPtr: target:pixelsPtr;
		local Int is cw: target:width;
		local Int is py: startY;
		while { py <= endY } {
			local Int is rowBase: (py - originY) * width;
			local Int is dstRow: py * cw;
			local Int is px: startX;
			while { px <= endX } {
				local Int is off: (rowBase + (px - originX)) * 40;
				local Int is sumW: Mem:loadI64(ptr: bufPtr, byteOffset: off + 24);
				if { sumW > 0 } then {
					local Int is maxA: Mem:loadI64(ptr: bufPtr, byteOffset: off + 32);
					if { maxA > 0 } then {
						local Int is halfW: sumW / 2;
						local Int is r: (Mem:loadI64(ptr: bufPtr, byteOffset: off) + halfW) / sumW;
						local Int is g: (Mem:loadI64(ptr: bufPtr, byteOffset: off + 8) + halfW) / sumW;
						local Int is b: (Mem:loadI64(ptr: bufPtr, byteOffset: off + 16) + halfW) / sumW;
						local Int is dstOff: (dstRow + px) * 4;
						local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
						Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: FiberBlend:srcOver(dst: dst, srcA: maxA, srcR: r, srcG: g, srcB: b));
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}
}
