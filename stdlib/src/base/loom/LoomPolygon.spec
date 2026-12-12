#! Package base:loom
#! Scanline polygon fill (solid or sampled, integer or float) with Active Edge Table, SIMD spans, and quality-based AA.

## Stateless even-odd scanline polygon fill and outline rasterizer using an Active Edge Table.
Class is LoomPolygon{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', [as Mem(), as Simd()]],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberBlend, FiberTarget, RenderQuality]],
		['base', 'loom', LoomLine]
	];

	local held Function is sortFloatsPtr(Int is ptr, Int is count){
		local Int is i: 1;
		while { i < count } {
			local Float is key: Mem:loadF64(ptr: ptr, byteOffset: i * 8);
			local Int is j: i - 1;
			while { j >= 0 && Mem:loadF64(ptr: ptr, byteOffset: j * 8) > key } {
				Mem:storeF64(ptr: ptr, byteOffset: (j + 1) * 8, val: Mem:loadF64(ptr: ptr, byteOffset: j * 8));
				j: j - 1;
			}
			Mem:storeF64(ptr: ptr, byteOffset: (j + 1) * 8, val: key);
			i: i + 1;
		}
	}

	local held Function is computeTransformedBoundsF(
		Array of Float is xs,
		Array of Float is ys,
		Int is n,
		Float is scaleX,
		Float is scaleY,
		Float is biasX,
		Float is biasY,
		Array of Float is outBounds
	){
		local Float is minXf: xs:get(index: 0) * scaleX + biasX;
		local Float is maxXf: minXf;
		local Float is minYf: ys:get(index: 0) * scaleY + biasY;
		local Float is maxYf: minYf;
		local Int is vi: 1;
		while { vi < n } {
			local Float is vx: xs:get(index: vi) * scaleX + biasX;
			local Float is vy: ys:get(index: vi) * scaleY + biasY;
			if { vx < minXf } then { minXf: vx; }
			if { vx > maxXf } then { maxXf: vx; }
			if { vy < minYf } then { minYf: vy; }
			if { vy > maxYf } then { maxYf: vy; }
			vi: vi + 1;
		}
		outBounds:add(item: minXf);
		outBounds:add(item: maxXf);
		outBounds:add(item: minYf);
		outBounds:add(item: maxYf);
	}

	# Edge arena layout (48 bytes per edge):
	# +0: yTop (F64), +8: yBot (F64), +16: xStart (F64), +24: invSlope (F64), +32: dir (F64), +40: next (I64)
	local held Function of Int is buildEdgeArenaF(
		Array of Float is xs,
		Array of Float is ys,
		Int is n,
		Int is minY,
		Int is maxY,
		Float is scaleX,
		Float is scaleY,
		Float is biasX,
		Float is biasY,
		Int is edgePtr,
		Int is headPtr
	){
		local Int is spanH: maxY - minY + 1;
		local Int is hi: 0;
		while { hi < spanH } {
			Mem:storeI64(ptr: headPtr, byteOffset: hi * 8, val: -1);
			hi: hi + 1;
		}
		local Float is minYf: minY as Float;
		local Float is maxYf: (maxY + 1) as Float;
		local Int is edgeCount: 0;
		local Int is j: n - 1;
		local Int is i: 0;
		while { i < n } {
			local Float is yi: ys:get(index: i) * scaleY + biasY;
			local Float is yj: ys:get(index: j) * scaleY + biasY;
			if { yi != yj } then {
				local Float is xi: xs:get(index: i) * scaleX + biasX;
				local Float is xj: xs:get(index: j) * scaleX + biasX;
				local Boolean is down: yi < yj;
				local Float is yTop: if({ down }, { yi }, { yj });
				local Float is yBot: if({ down }, { yj }, { yi });
				local Float is xTop: if({ down }, { xi }, { xj });
				local Float is xBot: if({ down }, { xj }, { xi });
				if { yBot > minYf && yTop < maxYf } then {
					local Int is eOff: edgeCount * 48;
					Mem:storeF64(ptr: edgePtr, byteOffset: eOff, val: yTop);
					Mem:storeF64(ptr: edgePtr, byteOffset: eOff + 8, val: yBot);
					Mem:storeF64(ptr: edgePtr, byteOffset: eOff + 16, val: xTop);
					Mem:storeF64(ptr: edgePtr, byteOffset: eOff + 24, val: (xBot - xTop) / (yBot - yTop));
					Mem:storeF64(ptr: edgePtr, byteOffset: eOff + 32, val: if({ down }, { 1.0 }, { -1.0 }));
					local Int is bY: Math:floor(value: yTop) as Int;
					if { bY < minY } then { bY: minY; }
					if { bY > maxY } then { bY: maxY; }
					local Int is bOff: (bY - minY) * 8;
					Mem:storeI64(ptr: edgePtr, byteOffset: eOff + 40, val: Mem:loadI64(ptr: headPtr, byteOffset: bOff));
					Mem:storeI64(ptr: headPtr, byteOffset: bOff, val: edgeCount);
					edgeCount: edgeCount + 1;
				}
			}
			j: i;
			i: i + 1;
		}
		return edgeCount;
	}

	local held Function of Int is advanceActiveArena(
		Int is activePtr,
		Int is activeCount,
		Int is headVal,
		Int is edgePtr,
		Float is pyf
	){
		local Int is cnt: activeCount;
		local Int is eIdx: headVal;
		while { eIdx >= 0 } {
			Mem:storeI64(ptr: activePtr, byteOffset: cnt * 8, val: eIdx);
			cnt: cnt + 1;
			eIdx: Mem:loadI64(ptr: edgePtr, byteOffset: eIdx * 48 + 40);
		}
		local Int is ai: 0;
		while { ai < cnt } {
			local Int is id: Mem:loadI64(ptr: activePtr, byteOffset: ai * 8);
			if { Mem:loadF64(ptr: edgePtr, byteOffset: id * 48 + 8) <= pyf } then {
				cnt: cnt - 1;
				if { ai < cnt } then {
					Mem:storeI64(ptr: activePtr, byteOffset: ai * 8, val: Mem:loadI64(ptr: activePtr, byteOffset: cnt * 8));
				}
			} else {
				ai: ai + 1;
			}
		}
		return cnt;
	}

	local held Function of Int is collectNodesArena(
		Int is activePtr,
		Int is activeCount,
		Int is edgePtr,
		Float is subY,
		Int is nodesPtr
	){
		local Int is nodeCount: 0;
		local Int is ai: 0;
		while { ai < activeCount } {
			local Int is eOff: Mem:loadI64(ptr: activePtr, byteOffset: ai * 8) * 48;
			local Float is yt: Mem:loadF64(ptr: edgePtr, byteOffset: eOff);
			local Float is yb: Mem:loadF64(ptr: edgePtr, byteOffset: eOff + 8);
			if { yt <= subY && yb > subY } then {
				local Float is xt: Mem:loadF64(ptr: edgePtr, byteOffset: eOff + 16);
				local Float is slope: Mem:loadF64(ptr: edgePtr, byteOffset: eOff + 24);
				Mem:storeF64(ptr: nodesPtr, byteOffset: nodeCount * 8, val: xt + (subY - yt) * slope);
				nodeCount: nodeCount + 1;
			}
			ai: ai + 1;
		}
		LoomPolygon:sortFloatsPtr(ptr: nodesPtr, count: nodeCount);
		return nodeCount;
	}

	local held Function is accumulateAnalyticEdge(
		Int is areaPtr,
		Int is coverPtr,
		Int is rowX0,
		Int is rowW,
		Float is x0,
		Float is y0,
		Float is x1,
		Float is y1,
		Float is dir,
		Array of Float is rowState
	){
		local Float is dy: y1 - y0;
		if { dy <= 0.0 } then { return; }
		local Int is ix0: Math:floor(value: x0) as Int;
		local Int is ix1: Math:floor(value: x1) as Int;
		local Float is signedDy: dir * dy;
		if { ix0 == ix1 } then {
			local Int is li: ix0 - rowX0;
			if { li < 0 } then {
				rowState:set(index: 0, item: rowState:get(index: 0) + signedDy);
				return;
			}
			if { li >= rowW } then {
				rowState:set(index: 2, item: (rowW - 1) as Float);
				return;
			}
			local Float is fxMid: (x0 + x1) * 0.5 - (ix0 as Float);
			local Int is off: li * 8;
			Mem:storeF64(ptr: areaPtr, byteOffset: off, val: Mem:loadF64(ptr: areaPtr, byteOffset: off) + signedDy * (1.0 - fxMid));
			Mem:storeF64(ptr: coverPtr, byteOffset: off, val: Mem:loadF64(ptr: coverPtr, byteOffset: off) + signedDy);
			local Float is fli: li as Float;
			if { fli < rowState:get(index: 1) } then { rowState:set(index: 1, item: fli); }
			if { fli > rowState:get(index: 2) } then { rowState:set(index: 2, item: fli); }
			return;
		}
		local Int is step: if({ x1 >= x0 }, { 1 }, { -1 });
		local Float is dx: x1 - x0;
		local Float is invDx: dy / dx;
		local Float is curX: x0;
		local Float is curY: y0;
		local Int is curPx: ix0;
		while { curPx != ix1 } {
			local Float is nextBnd: if({ step > 0 }, { (curPx + 1) as Float }, { curPx as Float });
			local Float is nextY: y0 + (nextBnd - x0) * invDx;
			if { nextY < curY } then { nextY: curY; }
			if { nextY > y1 } then { nextY: y1; }
			local Float is segDy: dir * (nextY - curY);
			local Int is li: curPx - rowX0;
			if { li < 0 } then {
				rowState:set(index: 0, item: rowState:get(index: 0) + segDy);
			} else if { li < rowW } then {
				local Float is fxMid: (curX + nextBnd) * 0.5 - (curPx as Float);
				local Int is off: li * 8;
				Mem:storeF64(ptr: areaPtr, byteOffset: off, val: Mem:loadF64(ptr: areaPtr, byteOffset: off) + segDy * (1.0 - fxMid));
				Mem:storeF64(ptr: coverPtr, byteOffset: off, val: Mem:loadF64(ptr: coverPtr, byteOffset: off) + segDy);
				local Float is fli: li as Float;
				if { fli < rowState:get(index: 1) } then { rowState:set(index: 1, item: fli); }
				if { fli > rowState:get(index: 2) } then { rowState:set(index: 2, item: fli); }
			} else {
				rowState:set(index: 2, item: (rowW - 1) as Float);
			}
			curX: nextBnd;
			curY: nextY;
			curPx: curPx + step;
		}
		local Float is tailDy: dir * (y1 - curY);
		local Int is tailLi: ix1 - rowX0;
		if { tailLi < 0 } then {
			rowState:set(index: 0, item: rowState:get(index: 0) + tailDy);
		} else if { tailLi < rowW } then {
			local Float is fxMid: (curX + x1) * 0.5 - (ix1 as Float);
			local Int is off: tailLi * 8;
			Mem:storeF64(ptr: areaPtr, byteOffset: off, val: Mem:loadF64(ptr: areaPtr, byteOffset: off) + tailDy * (1.0 - fxMid));
			Mem:storeF64(ptr: coverPtr, byteOffset: off, val: Mem:loadF64(ptr: coverPtr, byteOffset: off) + tailDy);
			local Float is fli: tailLi as Float;
			if { fli < rowState:get(index: 1) } then { rowState:set(index: 1, item: fli); }
			if { fli > rowState:get(index: 2) } then { rowState:set(index: 2, item: fli); }
		} else {
			rowState:set(index: 2, item: (rowW - 1) as Float);
		}
	}

	local held Function is flushAnalyticRow(
		Int is ptr, Int is rowOff, Int is rowX0, Int is rowW,
		Int is areaPtr, Int is coverPtr, Int is covPtr,
		Float is startAcc, Int is minTIn, Int is maxTIn, Int is color
	){
		local Float is acc: startAcc;
		local Int is minT: minTIn;
		local Int is maxT: maxTIn;
		if { Math:abs(value: acc) > 0.001 } then {
			minT: 0;
			maxT: rowW - 1;
		} else {
			if { maxT < minT } then { return; }
			if { minT < 0 } then { minT: 0; }
			if { maxT >= rowW } then { maxT: rowW - 1; }
		}
		local Int is count: (maxT - minT) + 1;
		if { count <= 0 } then { return; }
		local Int is i: minT;
		while { i <= maxT } {
			local Int is off: i * 8;
			local Float is aDelta: Mem:loadF64(ptr: areaPtr, byteOffset: off);
			local Float is cDelta: Mem:loadF64(ptr: coverPtr, byteOffset: off);
			local Float is v: Math:abs(value: acc + aDelta);
			if { v > 1.0 } then { v: 1.0; }
			Mem:storeF64(ptr: covPtr, byteOffset: off, val: v);
			acc: acc + cDelta;
			i: i + 1;
		}
		local Int is clearBytes: count * 8;
		local Int is clearOff: minT * 8;
		Mem:set(dst: areaPtr + clearOff, byteVal: 0, bytes: clearBytes);
		Mem:set(dst: coverPtr + clearOff, byteVal: 0, bytes: clearBytes);
		Simd:blendSpanAlphaCov(
			dst: ptr + rowOff + (rowX0 + minT) * 4,
			covPtr: covPtr + clearOff,
			count: count,
			argb: color
		);
	}

	local held Function is fillSolidSpan(
		Int is ptr, Int is rowOff, Int is xStart, Int is xEnd, Int is color, Int is srcA
	){
		local Int is dst: ptr + rowOff + xStart * 4;
		local Int is count: (xEnd - xStart) + 1;
		if { srcA >= 255 } then {
			Simd:fillSpanI32(dst: dst, count: count, argb: color);
		} else {
			Simd:blendSpanConstArgb(dst: dst, count: count, argb: color);
		}
	}

	## Fills a polygon defined by integer vertex arrays ([xs], [ys]) using the even-odd rule at [quality].
	held Function is fillPolygon(
		FiberTarget is target, Array of Int is xs, Array of Int is ys, Int is color,
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 3 } then { return; }
		local Array of Float is fxs: Array();
		local Array of Float is fys: Array();
		local Int is i: 0;
		while { i < n } {
			fxs:add(item: (xs:get(index: i) as Float) + 0.5);
			fys:add(item: (ys:get(index: i) as Float) + 0.5);
			i: i + 1;
		}
		LoomPolygon:fillPolygonF(target: target, xs: fxs, ys: fys, color: color, quality: quality);
	}

	## Fills a polygon defined by sub-pixel vertex arrays ([xs], [ys]) using supersampled AA at [quality].
	held Function is fillPolygonF(
		FiberTarget is target, Array of Float is xs, Array of Float is ys, Int is color,
		RenderQuality is quality: RenderQuality:MEDIUM,
		Float is scaleX: 1.0, Float is scaleY: 1.0, Float is biasX: 0.0, Float is biasY: 0.0
	){
		if { !target:isValid() } then { return; }
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		local Int is srcA: (color >> 24) & 255;
		if { n < 3 || srcA == 0 } then { return; }

		local Array of Float is tb: Array();
		LoomPolygon:computeTransformedBoundsF(
			xs: xs, ys: ys, n: n, scaleX: scaleX, scaleY: scaleY, biasX: biasX, biasY: biasY, outBounds: tb
		);
		local Float is minXf: tb:get(index: 0); local Float is maxXf: tb:get(index: 1);
		local Float is minYf: tb:get(index: 2); local Float is maxYf: tb:get(index: 3);
		local Int is cX0: target:minX(); local Int is cY0: target:minY();
		local Int is cX1: target:maxX(); local Int is cY1: target:maxY();
		local Int is minX: Math:floor(value: minXf) as Int;
		local Int is maxX: Math:floor(value: maxXf) as Int;
		if { maxX < cX0 || minX >= cX1 } then { return; }
		local Int is rowX0: if({ minX < cX0 }, { cX0 }, { minX });
		local Int is rowX1: if({ maxX >= cX1 }, { cX1 - 1 }, { maxX });
		local Int is rowW: (rowX1 - rowX0) + 1;
		if { rowW <= 0 } then { return; }

		local Int is minY: Math:floor(value: minYf) as Int;
		local Int is maxY: Math:floor(value: maxYf) as Int;
		if { minY < cY0 } then { minY: cY0; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minY > maxY } then { return; }

		local Int is spanH: (maxY - minY) + 1;
		local Int is edgePtr: Mem:alloc(bytes: n * 48);
		local Int is headPtr: Mem:alloc(bytes: spanH * 8);
		local Int is activePtr: Mem:alloc(bytes: n * 8);
		local Int is edgeCount: LoomPolygon:buildEdgeArenaF(
			xs: xs, ys: ys, n: n, minY: minY, maxY: maxY,
			scaleX: scaleX, scaleY: scaleY, biasX: biasX, biasY: biasY,
			edgePtr: edgePtr, headPtr: headPtr
		);
		if { edgeCount < 2 } then {
			Mem:free(ptr: edgePtr);
			Mem:free(ptr: headPtr);
			Mem:free(ptr: activePtr);
			return;
		}

		local Boolean is useAA: quality != RenderQuality:LOW;
		local Int is areaPtr: 0;
		local Int is coverPtr: 0;
		local Int is covPtr: 0;
		local Int is nodesPtr: 0;
		if { useAA } then {
			areaPtr: Mem:alloc(bytes: rowW * 8);
			coverPtr: Mem:alloc(bytes: rowW * 8);
			covPtr: Mem:alloc(bytes: rowW * 8);
			Mem:set(dst: areaPtr, byteVal: 0, bytes: rowW * 8);
			Mem:set(dst: coverPtr, byteVal: 0, bytes: rowW * 8);
		} else {
			nodesPtr: Mem:alloc(bytes: n * 8);
		}

		local Int is ptr: target:pixelsPtr; local Int is bw: target:width;
		local Int is activeCount: 0;
		local Array of Float is rowState: Array([0.0, rowW as Float, -1.0]);
		local Int is py: minY;
		while { py <= maxY } {
			local Float is pyf: py as Float;
			local Int is headVal: Mem:loadI64(ptr: headPtr, byteOffset: (py - minY) * 8);
			activeCount: LoomPolygon:advanceActiveArena(
				activePtr: activePtr, activeCount: activeCount, headVal: headVal, edgePtr: edgePtr, pyf: pyf
			);
			local Int is rowOff: py * bw * 4;
			if { !useAA } then {
				local Int is nodeCount: LoomPolygon:collectNodesArena(
					activePtr: activePtr, activeCount: activeCount, edgePtr: edgePtr, subY: pyf + 0.5, nodesPtr: nodesPtr
				);
				local Int is k: 0;
				while { k + 1 < nodeCount } {
					local Int is xStart: (Mem:loadF64(ptr: nodesPtr, byteOffset: k * 8) + 0.5) as Int;
					local Int is xEnd: (Mem:loadF64(ptr: nodesPtr, byteOffset: (k + 1) * 8) - 0.5) as Int;
					if { xStart < rowX0 } then { xStart: rowX0; }
					if { xEnd > rowX1 } then { xEnd: rowX1; }
					if { xEnd >= xStart } then {
						LoomPolygon:fillSolidSpan(ptr: ptr, rowOff: rowOff, xStart: xStart, xEnd: xEnd, color: color, srcA: srcA);
					}
					k: k + 2;
				}
			} else {
				LoomPolygon:rasterizeAnalyticRow(
					ptr: ptr, rowOff: rowOff, rowX0: rowX0, rowW: rowW, pyf: pyf,
					activePtr: activePtr, activeCount: activeCount, edgePtr: edgePtr,
					areaPtr: areaPtr, coverPtr: coverPtr, covPtr: covPtr, rowState: rowState, color: color
				);
			}
			py: py + 1;
		}
		Mem:free(ptr: edgePtr);
		Mem:free(ptr: headPtr);
		Mem:free(ptr: activePtr);
		if { areaPtr != 0 } then { Mem:free(ptr: areaPtr); }
		if { coverPtr != 0 } then { Mem:free(ptr: coverPtr); }
		if { covPtr != 0 } then { Mem:free(ptr: covPtr); }
		if { nodesPtr != 0 } then { Mem:free(ptr: nodesPtr); }
	}

	local held Function is rasterizeAnalyticRow(
		Int is ptr, Int is rowOff, Int is rowX0, Int is rowW, Float is pyf,
		Int is activePtr, Int is activeCount, Int is edgePtr,
		Int is areaPtr, Int is coverPtr, Int is covPtr, Array of Float is rowState, Int is color
	){
		rowState:set(index: 0, item: 0.0);
		rowState:set(index: 1, item: rowW as Float);
		rowState:set(index: 2, item: -1.0);
		local Float is pyEnd: pyf + 1.0;
		local Int is ai: 0;
		while { ai < activeCount } {
			local Int is eOff: Mem:loadI64(ptr: activePtr, byteOffset: ai * 8) * 48;
			local Float is yt: Mem:loadF64(ptr: edgePtr, byteOffset: eOff);
			local Float is yb: Mem:loadF64(ptr: edgePtr, byteOffset: eOff + 8);
			if { yt < pyEnd && yb > pyf } then {
				local Float is xt: Mem:loadF64(ptr: edgePtr, byteOffset: eOff + 16);
				local Float is slope: Mem:loadF64(ptr: edgePtr, byteOffset: eOff + 24);
				local Float is dir: Mem:loadF64(ptr: edgePtr, byteOffset: eOff + 32);
				local Float is ey0: if({ yt > pyf }, { yt }, { pyf });
				local Float is ey1: if({ yb < pyEnd }, { yb }, { pyEnd });
				local Float is ex0: xt + (ey0 - yt) * slope;
				local Float is ex1: xt + (ey1 - yt) * slope;
				LoomPolygon:accumulateAnalyticEdge(
					areaPtr: areaPtr, coverPtr: coverPtr, rowX0: rowX0, rowW: rowW,
					x0: ex0, y0: ey0, x1: ex1, y1: ey1, dir: dir, rowState: rowState
				);
			}
			ai: ai + 1;
		}
		LoomPolygon:flushAnalyticRow(
			ptr: ptr, rowOff: rowOff, rowX0: rowX0, rowW: rowW,
			areaPtr: areaPtr, coverPtr: coverPtr, covPtr: covPtr,
			startAcc: rowState:get(index: 0),
			minTIn: rowState:get(index: 1) as Int,
			maxTIn: rowState:get(index: 2) as Int,
			color: color
		);
	}

	## Fills a polygon defined by ([xs], [ys]) by sampling [sampleColor(x, y) -> Int] per pixel.
	held Function is fillPolygonSampled(
		FiberTarget is target,
		Array of Int is xs,
		Array of Int is ys,
		Function of Int is sampleColor,
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 3 } then { return; }
		local Array of Float is fxs: Array();
		local Array of Float is fys: Array();
		local Int is i: 0;
		while { i < n } {
			fxs:add(item: (xs:get(index: i) as Float) + 0.5);
			fys:add(item: (ys:get(index: i) as Float) + 0.5);
			i: i + 1;
		}
		LoomPolygon:fillPolygonSampledF(target: target, xs: fxs, ys: fys, sampleColor: sampleColor, quality: quality);
	}

	local held Function is fillSampledSpan(
		Int is ptr, Int is rowOff, Int is py, Int is cX0, Int is cX1,
		Float is x0f, Float is x1f, Function of Int is sampleColor, RenderQuality is quality
	){
		local Float is cx0f: if({ x0f < (cX0 as Float) }, { cX0 as Float }, { x0f });
		local Float is cx1f: if({ x1f > (cX1 as Float) }, { cX1 as Float }, { x1f });
		local Int is xStart: Math:floor(value: cx0f) as Int;
		local Int is xEnd: Math:floor(value: cx1f - 0.0001) as Int;
		if { xStart < cX0 } then { xStart: cX0; }
		if { xEnd >= cX1 } then { xEnd: cX1 - 1; }
		local Int is px: xStart;
		while { px <= xEnd } {
			local Int is col: sampleColor(px, py);
			local Int is baseA: (col >> 24) & 255;
			if { baseA > 0 } then {
				local Float is cov: 1.0;
				if { quality != RenderQuality:LOW } then {
					if { px == xStart } then {
						local Float is cL: ((px + 1) as Float) - cx0f;
						if { cL < cov } then { cov: cL; }
					}
					if { px == xEnd } then {
						local Float is cR: cx1f - (px as Float);
						if { cR < cov } then { cov: cR; }
					}
				}
				local Int is a: ((baseA as Float) * cov + 0.5) as Int;
				if { a > 0 } then {
					local Int is off: rowOff + px * 4;
					if { a >= 255 } then {
						Mem:storeI32(ptr: ptr, byteOffset: off, val: col);
					} else {
						local Int is dst: Mem:loadI32(ptr: ptr, byteOffset: off);
						Mem:storeI32(ptr: ptr, byteOffset: off, val: FiberBlend:srcOver(
							dst: dst, srcA: a,
							srcR: (col >> 16) & 255, srcG: (col >> 8) & 255, srcB: col & 255
						));
					}
				}
			}
			px: px + 1;
		}
	}

	## Fills a polygon defined by sub-pixel ([xs], [ys]) by sampling [sampleColor(x, y) -> Int] per pixel.
	held Function is fillPolygonSampledF(
		FiberTarget is target,
		Array of Float is xs,
		Array of Float is ys,
		Function of Int is sampleColor,
		RenderQuality is quality: RenderQuality:MEDIUM,
		Float is scaleX: 1.0,
		Float is scaleY: 1.0,
		Float is biasX: 0.0,
		Float is biasY: 0.0
	){
		if { !target:isValid() } then { return; }
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 3 } then { return; }

		local Array of Float is tb: Array();
		LoomPolygon:computeTransformedBoundsF(
			xs: xs, ys: ys, n: n, scaleX: scaleX, scaleY: scaleY, biasX: biasX, biasY: biasY, outBounds: tb
		);
		local Float is minXf: tb:get(index: 0); local Float is maxXf: tb:get(index: 1);
		local Float is minYf: tb:get(index: 2); local Float is maxYf: tb:get(index: 3);
		local Int is cX0: target:minX(); local Int is cY0: target:minY();
		local Int is cX1: target:maxX(); local Int is cY1: target:maxY();
		local Int is minX: Math:floor(value: minXf) as Int;
		local Int is maxX: Math:floor(value: maxXf) as Int;
		if { maxX < cX0 || minX >= cX1 } then { return; }
		local Int is minY: Math:floor(value: minYf) as Int;
		local Int is maxY: Math:floor(value: maxYf) as Int;
		if { minY < cY0 } then { minY: cY0; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minY > maxY } then { return; }

		local Int is spanH: (maxY - minY) + 1;
		local Int is edgePtr: Mem:alloc(bytes: n * 48);
		local Int is headPtr: Mem:alloc(bytes: spanH * 8);
		local Int is activePtr: Mem:alloc(bytes: n * 8);
		local Int is nodesPtr: Mem:alloc(bytes: n * 8);
		local Int is edgeCount: LoomPolygon:buildEdgeArenaF(
			xs: xs, ys: ys, n: n, minY: minY, maxY: maxY,
			scaleX: scaleX, scaleY: scaleY, biasX: biasX, biasY: biasY,
			edgePtr: edgePtr, headPtr: headPtr
		);
		if { edgeCount < 2 } then {
			Mem:free(ptr: edgePtr);
			Mem:free(ptr: headPtr);
			Mem:free(ptr: activePtr);
			Mem:free(ptr: nodesPtr);
			return;
		}

		local Int is ptr: target:pixelsPtr; local Int is bw: target:width;
		local Int is activeCount: 0;
		local Int is py: minY;
		while { py <= maxY } {
			local Float is pyf: py as Float;
			local Int is headVal: Mem:loadI64(ptr: headPtr, byteOffset: (py - minY) * 8);
			activeCount: LoomPolygon:advanceActiveArena(
				activePtr: activePtr, activeCount: activeCount, headVal: headVal, edgePtr: edgePtr, pyf: pyf
			);
			local Int is nodeCount: LoomPolygon:collectNodesArena(
				activePtr: activePtr, activeCount: activeCount, edgePtr: edgePtr, subY: pyf + 0.5, nodesPtr: nodesPtr
			);
			local Int is rowOff: py * bw * 4;
			local Int is k: 0;
			while { k + 1 < nodeCount } {
				LoomPolygon:fillSampledSpan(
					ptr: ptr, rowOff: rowOff, py: py, cX0: cX0, cX1: cX1,
					x0f: Mem:loadF64(ptr: nodesPtr, byteOffset: k * 8),
					x1f: Mem:loadF64(ptr: nodesPtr, byteOffset: (k + 1) * 8),
					sampleColor: sampleColor, quality: quality
				);
				k: k + 2;
			}
			py: py + 1;
		}
		Mem:free(ptr: edgePtr);
		Mem:free(ptr: headPtr);
		Mem:free(ptr: activePtr);
		Mem:free(ptr: nodesPtr);
	}

	## Strokes a closed polygon outline through ([xs], [ys]) with [thickness] at [quality].
	held Function is strokePolygon(
		FiberTarget is target, Array of Int is xs, Array of Int is ys, Int is color, Float is thickness: 1.0,
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		LoomLine:drawPolyline(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: true, quality: quality);
	}

	## Strokes a closed sub-pixel polygon outline through ([xs], [ys]) with [thickness] at [quality].
	held Function is strokePolygonF(
		FiberTarget is target, Array of Float is xs, Array of Float is ys, Int is color, Float is thickness: 1.0,
		RenderQuality is quality: RenderQuality:MEDIUM,
		Float is scaleX: 1.0, Float is scaleY: 1.0, Float is biasX: 0.0, Float is biasY: 0.0
	){
		LoomLine:drawPolylineF(
			target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: true, quality: quality,
			scaleX: scaleX, scaleY: scaleY, biasX: biasX, biasY: biasY
		);
	}
}
