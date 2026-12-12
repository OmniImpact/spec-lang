#! Package base:loom
#! Scanline polygon fill (solid or sampled) and polygon stroke primitives targeting [FiberTarget].

## Stateless even-odd scanline polygon fill and outline rasterizer using an Active Edge Table.
Class is LoomPolygon{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberBlend, FiberTarget]],
		['base', 'loom', LoomLine]
	];

	local held Function is sortInts(Array of Int is arr){
		local Int is i: 1;
		while { i < arr:length() } {
			local Int is key: arr:get(index: i);
			local Int is j: i - 1;
			while { j >= 0 && arr:get(index: j) > key } {
				arr:set(index: j + 1, item: arr:get(index: j));
				j: j - 1;
			}
			arr:set(index: j + 1, item: key);
			i: i + 1;
		}
	}

	local held Function is buildEdgesAndBuckets(
		Array of Int is xs,
		Array of Int is ys,
		Int is n,
		Int is minY,
		Int is maxY,
		Array of Int is eYTop,
		Array of Int is eYBot,
		Array of Int is eXStart,
		Array of Int is eXEnd,
		Array of Array of Int is buckets
	){
		local Int is spanH: maxY - minY + 1;
		local Int is bi: 0;
		while { bi < spanH } {
			buckets:add(item: Array());
			bi: bi + 1;
		}
		local Int is j: n - 1;
		local Int is i: 0;
		while { i < n } {
			local Int is yi: ys:get(index: i);
			local Int is yj: ys:get(index: j);
			if { yi != yj } then {
				local Int is xi: xs:get(index: i);
				local Int is xj: xs:get(index: j);
				local Int is yTop: yi;
				local Int is yBot: yj;
				local Int is xTop: xi;
				local Int is xBot: xj;
				if { yTop > yBot } then {
					yTop: yj; yBot: yi;
					xTop: xj; xBot: xi;
				}
				if { yBot > minY && yTop <= maxY } then {
					local Int is eIdx: eYTop:length();
					eYTop:add(item: yTop);
					eYBot:add(item: yBot);
					eXStart:add(item: xTop);
					eXEnd:add(item: xBot);
					local Int is bY: if({ yTop < minY }, { minY }, { yTop });
					buckets:get(index: bY - minY):add(item: eIdx);
				}
			}
			j: i;
			i: i + 1;
		}
	}

	local held Function is fillSolidSpan(
		Int is ptr, Int is rowOff, Int is xStart, Int is xEnd, Int is color, Int is srcA
	){
		local Int is off: rowOff + xStart * 4;
		local Int is count: (xEnd - xStart) + 1;
		if { srcA >= 255 } then {
			local Int is i: 0;
			while { i < count } {
				Mem:storeI32(ptr: ptr, byteOffset: off, val: color);
				off: off + 4;
				i: i + 1;
			}
			return;
		}
		local Int is srcR: (color >> 16) & 255;
		local Int is srcG: (color >> 8) & 255;
		local Int is srcB: color & 255;
		local Int is i: 0;
		while { i < count } {
			local Int is dst: Mem:loadI32(ptr: ptr, byteOffset: off);
			Mem:storeI32(ptr: ptr, byteOffset: off, val: FiberBlend:srcOver(
				dst: dst, srcA: srcA, srcR: srcR, srcG: srcG, srcB: srcB
			));
			off: off + 4;
			i: i + 1;
		}
	}

	## Fills a polygon defined by vertex arrays ([xs], [ys]) using the even-odd rule and solid [color].
	held Function is fillPolygon(FiberTarget is target, Array of Int is xs, Array of Int is ys, Int is color){
		if { !target:isValid() } then { return; }
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		local Int is srcA: (color >> 24) & 255;
		if { n < 3 || srcA == 0 } then { return; }

		local Int is minX: xs:get(index: 0);
		local Int is maxX: minX;
		local Int is minY: ys:get(index: 0);
		local Int is maxY: minY;
		local Int is vi: 1;
		while { vi < n } {
			local Int is vx: xs:get(index: vi);
			local Int is vy: ys:get(index: vi);
			if { vx < minX } then { minX: vx; }
			if { vx > maxX } then { maxX: vx; }
			if { vy < minY } then { minY: vy; }
			if { vy > maxY } then { maxY: vy; }
			vi: vi + 1;
		}
		local Int is cX0: target:minX();
		local Int is cY0: target:minY();
		local Int is cX1: target:maxX();
		local Int is cY1: target:maxY();
		if { maxX < cX0 || minX >= cX1 } then { return; }
		if { minY < cY0 } then { minY: cY0; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minY > maxY } then { return; }

		local Array of Int is eYTop: Array();
		local Array of Int is eYBot: Array();
		local Array of Int is eXStart: Array();
		local Array of Int is eXEnd: Array();
		local Array of Array of Int is buckets: Array();
		LoomPolygon:buildEdgesAndBuckets(
			xs: xs, ys: ys, n: n, minY: minY, maxY: maxY,
			eYTop: eYTop, eYBot: eYBot, eXStart: eXStart, eXEnd: eXEnd, buckets: buckets
		);
		if { eYTop:length() < 2 } then { return; }

		local Int is ptr: target:pixelsPtr;
		local Int is bw: target:width;
		local Array of Int is active: Array();
		local Array of Int is nodes: Array();
		local Int is py: minY;
		while { py <= maxY } {
			local Array of Int is b: buckets:get(index: py - minY);
			local Int is bi: 0;
			while { bi < b:length() } {
				active:add(item: b:get(index: bi));
				bi: bi + 1;
			}
			local Int is ai: 0;
			while { ai < active:length() } {
				local Int is eIdx: active:get(index: ai);
				if { eYBot:get(index: eIdx) <= py } then {
					local Int is lastIdx: active:length() - 1;
					if { ai < lastIdx } then {
						active:set(index: ai, item: active:get(index: lastIdx));
					}
					active:removeAt(index: lastIdx);
				} else {
					ai: ai + 1;
				}
			}
			nodes:clear();
			ai: 0;
			while { ai < active:length() } {
				local Int is eIdx: active:get(index: ai);
				local Int is yt: eYTop:get(index: eIdx);
				local Int is yb: eYBot:get(index: eIdx);
				local Int is xt: eXStart:get(index: eIdx);
				local Int is xb: eXEnd:get(index: eIdx);
				nodes:add(item: xt + ((py - yt) * (xb - xt)) / (yb - yt));
				ai: ai + 1;
			}
			LoomPolygon:sortInts(arr: nodes);
			local Int is rowOff: py * bw * 4;
			local Int is k: 0;
			while { k + 1 < nodes:length() } {
				local Int is xStart: nodes:get(index: k);
				local Int is xEnd: nodes:get(index: k + 1);
				if { xStart < cX0 } then { xStart: cX0; }
				if { xEnd >= cX1 } then { xEnd: cX1 - 1; }
				if { xEnd >= xStart } then {
					LoomPolygon:fillSolidSpan(
						ptr: ptr, rowOff: rowOff, xStart: xStart, xEnd: xEnd, color: color, srcA: srcA
					);
				}
				k: k + 2;
			}
			py: py + 1;
		}
	}

	## Fills a polygon defined by ([xs], [ys]) by sampling [sampleColor(x, y) -> Int] per pixel.
	held Function is fillPolygonSampled(
		FiberTarget is target,
		Array of Int is xs,
		Array of Int is ys,
		Function of Int is sampleColor
	){
		if { !target:isValid() } then { return; }
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 3 } then { return; }

		local Int is minX: xs:get(index: 0);
		local Int is maxX: minX;
		local Int is minY: ys:get(index: 0);
		local Int is maxY: minY;
		local Int is vi: 1;
		while { vi < n } {
			local Int is vx: xs:get(index: vi);
			local Int is vy: ys:get(index: vi);
			if { vx < minX } then { minX: vx; }
			if { vx > maxX } then { maxX: vx; }
			if { vy < minY } then { minY: vy; }
			if { vy > maxY } then { maxY: vy; }
			vi: vi + 1;
		}
		local Int is cX0: target:minX();
		local Int is cY0: target:minY();
		local Int is cX1: target:maxX();
		local Int is cY1: target:maxY();
		if { maxX < cX0 || minX >= cX1 } then { return; }
		if { minY < cY0 } then { minY: cY0; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minY > maxY } then { return; }

		local Array of Int is eYTop: Array();
		local Array of Int is eYBot: Array();
		local Array of Int is eXStart: Array();
		local Array of Int is eXEnd: Array();
		local Array of Array of Int is buckets: Array();
		LoomPolygon:buildEdgesAndBuckets(
			xs: xs, ys: ys, n: n, minY: minY, maxY: maxY,
			eYTop: eYTop, eYBot: eYBot, eXStart: eXStart, eXEnd: eXEnd, buckets: buckets
		);
		if { eYTop:length() < 2 } then { return; }

		local Int is ptr: target:pixelsPtr;
		local Int is bw: target:width;
		local Array of Int is active: Array();
		local Array of Int is nodes: Array();
		local Int is py: minY;
		while { py <= maxY } {
			local Array of Int is b: buckets:get(index: py - minY);
			local Int is bi: 0;
			while { bi < b:length() } {
				active:add(item: b:get(index: bi));
				bi: bi + 1;
			}
			local Int is ai: 0;
			while { ai < active:length() } {
				local Int is eIdx: active:get(index: ai);
				if { eYBot:get(index: eIdx) <= py } then {
					local Int is lastIdx: active:length() - 1;
					if { ai < lastIdx } then {
						active:set(index: ai, item: active:get(index: lastIdx));
					}
					active:removeAt(index: lastIdx);
				} else {
					ai: ai + 1;
				}
			}
			nodes:clear();
			ai: 0;
			while { ai < active:length() } {
				local Int is eIdx: active:get(index: ai);
				local Int is yt: eYTop:get(index: eIdx);
				local Int is yb: eYBot:get(index: eIdx);
				local Int is xt: eXStart:get(index: eIdx);
				local Int is xb: eXEnd:get(index: eIdx);
				nodes:add(item: xt + ((py - yt) * (xb - xt)) / (yb - yt));
				ai: ai + 1;
			}
			LoomPolygon:sortInts(arr: nodes);
			local Int is rowOff: py * bw * 4;
			local Int is k: 0;
			while { k + 1 < nodes:length() } {
				local Int is xStart: nodes:get(index: k);
				local Int is xEnd: nodes:get(index: k + 1);
				if { xStart < cX0 } then { xStart: cX0; }
				if { xEnd >= cX1 } then { xEnd: cX1 - 1; }
				local Int is px: xStart;
				while { px <= xEnd } {
					local Int is col: sampleColor(px, py);
					local Int is srcA: (col >> 24) & 255;
					if { srcA > 0 } then {
						local Int is off: rowOff + px * 4;
						if { srcA >= 255 } then {
							Mem:storeI32(ptr: ptr, byteOffset: off, val: col);
						} else {
							local Int is dst: Mem:loadI32(ptr: ptr, byteOffset: off);
							Mem:storeI32(ptr: ptr, byteOffset: off, val: FiberBlend:srcOverArgb(dst: dst, color: col));
						}
					}
					px: px + 1;
				}
				k: k + 2;
			}
			py: py + 1;
		}
	}

	## Strokes a closed polygon outline through ([xs], [ys]) with [thickness].
	held Function is strokePolygon(FiberTarget is target, Array of Int is xs, Array of Int is ys, Int is color, Float is thickness: 1.0){
		LoomLine:drawPolyline(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: true);
	}
}
