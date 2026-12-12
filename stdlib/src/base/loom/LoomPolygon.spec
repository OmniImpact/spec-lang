#! Package base:loom
#! Scanline polygon fill (solid or sampled, integer or float) with Active Edge Table and quality-based AA.

## Stateless even-odd scanline polygon fill and outline rasterizer using an Active Edge Table.
Class is LoomPolygon{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberBlend, FiberTarget, RenderQuality]],
		['base', 'loom', LoomLine]
	];

	local held Function is sortFloats(Array of Float is arr){
		local Int is i: 1;
		while { i < arr:length() } {
			local Float is key: arr:get(index: i);
			local Int is j: i - 1;
			while { j >= 0 && arr:get(index: j) > key } {
				arr:set(index: j + 1, item: arr:get(index: j));
				j: j - 1;
			}
			arr:set(index: j + 1, item: key);
			i: i + 1;
		}
	}

	local held Function is buildEdgesAndBucketsF(
		Array of Float is xs,
		Array of Float is ys,
		Int is n,
		Int is minY,
		Int is maxY,
		Array of Float is eYTop,
		Array of Float is eYBot,
		Array of Float is eXStart,
		Array of Float is eXEnd,
		Array of Array of Int is buckets
	){
		local Int is spanH: maxY - minY + 1;
		local Int is bi: 0;
		while { bi < spanH } {
			buckets:add(item: Array());
			bi: bi + 1;
		}
		local Float is minYf: minY as Float;
		local Float is maxYf: (maxY + 1) as Float;
		local Int is j: n - 1;
		local Int is i: 0;
		while { i < n } {
			local Float is yi: ys:get(index: i);
			local Float is yj: ys:get(index: j);
			if { yi != yj } then {
				local Float is yTop: if({ yi < yj }, { yi }, { yj });
				local Float is yBot: if({ yi < yj }, { yj }, { yi });
				local Float is xTop: if({ yi < yj }, { xs:get(index: i) }, { xs:get(index: j) });
				local Float is xBot: if({ yi < yj }, { xs:get(index: j) }, { xs:get(index: i) });
				if { yBot > minYf && yTop < maxYf } then {
					local Int is eIdx: eYTop:length();
					eYTop:add(item: yTop);
					eYBot:add(item: yBot);
					eXStart:add(item: xTop);
					eXEnd:add(item: xBot);
					local Int is bY: Math:floor(value: yTop) as Int;
					if { bY < minY } then { bY: minY; }
					if { bY > maxY } then { bY: maxY; }
					buckets:get(index: bY - minY):add(item: eIdx);
				}
			}
			j: i;
			i: i + 1;
		}
	}

	local held Function is advanceActiveEdges(
		Array of Int is active,
		Array of Int is bucket,
		Array of Float is eYBot,
		Float is pyf
	){
		local Int is bi: 0;
		while { bi < bucket:length() } {
			active:add(item: bucket:get(index: bi));
			bi: bi + 1;
		}
		local Int is ai: 0;
		while { ai < active:length() } {
			local Int is eIdx: active:get(index: ai);
			if { eYBot:get(index: eIdx) <= pyf } then {
				local Int is lastIdx: active:length() - 1;
				if { ai < lastIdx } then {
					active:set(index: ai, item: active:get(index: lastIdx));
				}
				active:removeAt(index: lastIdx);
			} else {
				ai: ai + 1;
			}
		}
	}

	local held Function is collectSubRowNodes(
		Array of Int is active,
		Array of Float is eYTop,
		Array of Float is eYBot,
		Array of Float is eXStart,
		Array of Float is eXEnd,
		Float is subY,
		Array of Float is nodes
	){
		nodes:clear();
		local Int is ai: 0;
		while { ai < active:length() } {
			local Int is eIdx: active:get(index: ai);
			local Float is yt: eYTop:get(index: eIdx);
			local Float is yb: eYBot:get(index: eIdx);
			if { yt <= subY && yb > subY } then {
				local Float is xt: eXStart:get(index: eIdx);
				local Float is xb: eXEnd:get(index: eIdx);
				nodes:add(item: xt + ((subY - yt) * (xb - xt)) / (yb - yt));
			}
			ai: ai + 1;
		}
		LoomPolygon:sortFloats(arr: nodes);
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

	local held Function is accumulateCovSpan(
		Array of Float is covRow,
		Int is rowX0,
		Int is rowW,
		Float is x0f,
		Float is x1f,
		Array of Int is touchedBounds
	){
		if { x1f <= x0f } then { return; }
		local Int is ix0: Math:floor(value: x0f) as Int;
		local Int is ix1: Math:floor(value: x1f) as Int;
		local Int is li0: ix0 - rowX0;
		local Int is li1: ix1 - rowX0;
		if { li0 < touchedBounds:get(index: 0) } then { touchedBounds:set(index: 0, item: li0); }
		if { li0 == li1 } then {
			if { li0 >= 0 && li0 < rowW } then {
				covRow:set(index: li0, item: covRow:get(index: li0) + (x1f - x0f));
				if { li0 > touchedBounds:get(index: 1) } then { touchedBounds:set(index: 1, item: li0); }
			}
			return;
		}
		if { li0 >= 0 && li0 < rowW } then {
			covRow:set(index: li0, item: covRow:get(index: li0) + (((ix0 + 1) as Float) - x0f));
			if { li0 > touchedBounds:get(index: 1) } then { touchedBounds:set(index: 1, item: li0); }
		}
		local Int is fullEnd: if({ li1 > rowW }, { rowW }, { li1 });
		local Int is fi: if({ li0 + 1 < 0 }, { 0 }, { li0 + 1 });
		while { fi < fullEnd } {
			covRow:set(index: fi, item: covRow:get(index: fi) + 1.0);
			if { fi > touchedBounds:get(index: 1) } then { touchedBounds:set(index: 1, item: fi); }
			fi: fi + 1;
		}
		local Float is tailCov: x1f - (ix1 as Float);
		if { tailCov > 0.0 && li1 >= 0 && li1 < rowW } then {
			covRow:set(index: li1, item: covRow:get(index: li1) + tailCov);
			if { li1 > touchedBounds:get(index: 1) } then { touchedBounds:set(index: 1, item: li1); }
		}
	}

	local held Function is flushCovRow(
		Int is ptr, Int is rowOff, Int is rowX0, Int is rowW,
		Array of Float is covRow, Array of Int is touchedBounds,
		Float is invSub, Int is color, Int is srcA, Int is srcR, Int is srcG, Int is srcB
	){
		local Int is minT: touchedBounds:get(index: 0);
		local Int is maxT: touchedBounds:get(index: 1);
		if { maxT < minT } then { return; }
		local Int is ti: if({ minT < 0 }, { 0 }, { minT });
		local Int is tEnd: if({ maxT >= rowW }, { rowW - 1 }, { maxT });
		while { ti <= tEnd } {
			local Float is cSum: covRow:get(index: ti);
			if { cSum > 0.0 } then {
				covRow:set(index: ti, item: 0.0);
				local Float is cov: cSum * invSub;
				if { cov > 1.0 } then { cov: 1.0; }
				local Int is a: ((srcA as Float) * cov + 0.5) as Int;
				if { a > 0 } then {
					local Int is off: rowOff + (rowX0 + ti) * 4;
					if { a >= 255 } then {
						Mem:storeI32(ptr: ptr, byteOffset: off, val: color);
					} else {
						local Int is dst: Mem:loadI32(ptr: ptr, byteOffset: off);
						Mem:storeI32(ptr: ptr, byteOffset: off, val: FiberBlend:srcOver(
							dst: dst, srcA: a, srcR: srcR, srcG: srcG, srcB: srcB
						));
					}
				}
			}
			ti: ti + 1;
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
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		if { !target:isValid() } then { return; }
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		local Int is srcA: (color >> 24) & 255;
		if { n < 3 || srcA == 0 } then { return; }

		local Float is minXf: xs:get(index: 0); local Float is maxXf: minXf;
		local Float is minYf: ys:get(index: 0); local Float is maxYf: minYf;
		local Int is vi: 1;
		while { vi < n } {
			local Float is vx: xs:get(index: vi); local Float is vy: ys:get(index: vi);
			if { vx < minXf } then { minXf: vx; }
			if { vx > maxXf } then { maxXf: vx; }
			if { vy < minYf } then { minYf: vy; }
			if { vy > maxYf } then { maxYf: vy; }
			vi: vi + 1;
		}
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

		local Array of Float is eYTop: Array(); local Array of Float is eYBot: Array();
		local Array of Float is eXStart: Array(); local Array of Float is eXEnd: Array();
		local Array of Array of Int is buckets: Array();
		LoomPolygon:buildEdgesAndBucketsF(
			xs: xs, ys: ys, n: n, minY: minY, maxY: maxY,
			eYTop: eYTop, eYBot: eYBot, eXStart: eXStart, eXEnd: eXEnd, buckets: buckets
		);
		if { eYTop:length() < 2 } then { return; }

		local Int is subRows: if({ quality == RenderQuality:LOW }, { 1 }, { if({ quality == RenderQuality:HIGH }, { 4 }, { 2 }) });
		local Float is invSub: 1.0 / (subRows as Float);
		local Array of Float is covRow: Array();
		if { subRows > 1 } then {
			local Int is ci: 0;
			while { ci < rowW } { covRow:add(item: 0.0); ci: ci + 1; }
		}

		local Int is ptr: target:pixelsPtr; local Int is bw: target:width;
		local Int is srcR: (color >> 16) & 255; local Int is srcG: (color >> 8) & 255; local Int is srcB: color & 255;
		local Array of Int is active: Array(); local Array of Float is nodes: Array();
		local Array of Int is touchedBounds: Array([rowW, -1]);
		local Int is py: minY;
		while { py <= maxY } {
			local Float is pyf: py as Float;
			LoomPolygon:advanceActiveEdges(active: active, bucket: buckets:get(index: py - minY), eYBot: eYBot, pyf: pyf);
			local Int is rowOff: py * bw * 4;
			if { subRows == 1 } then {
				LoomPolygon:collectSubRowNodes(active: active, eYTop: eYTop, eYBot: eYBot, eXStart: eXStart, eXEnd: eXEnd, subY: pyf + 0.5, nodes: nodes);
				local Int is k: 0;
				while { k + 1 < nodes:length() } {
					local Int is xStart: (nodes:get(index: k) + 0.5) as Int;
					local Int is xEnd: (nodes:get(index: k + 1) - 0.5) as Int;
					if { xStart < rowX0 } then { xStart: rowX0; }
					if { xEnd > rowX1 } then { xEnd: rowX1; }
					if { xEnd >= xStart } then {
						LoomPolygon:fillSolidSpan(ptr: ptr, rowOff: rowOff, xStart: xStart, xEnd: xEnd, color: color, srcA: srcA);
					}
					k: k + 2;
				}
			} else {
				touchedBounds:set(index: 0, item: rowW);
				touchedBounds:set(index: 1, item: -1);
				local Int is sr: 0;
				while { sr < subRows } {
					local Float is subY: pyf + ((sr as Float) + 0.5) * invSub;
					LoomPolygon:collectSubRowNodes(active: active, eYTop: eYTop, eYBot: eYBot, eXStart: eXStart, eXEnd: eXEnd, subY: subY, nodes: nodes);
					local Int is k: 0;
					while { k + 1 < nodes:length() } {
						local Float is x0f: nodes:get(index: k);
						local Float is x1f: nodes:get(index: k + 1);
						if { x0f < (rowX0 as Float) } then { x0f: rowX0 as Float; }
						if { x1f > ((rowX1 + 1) as Float) } then { x1f: (rowX1 + 1) as Float; }
						LoomPolygon:accumulateCovSpan(covRow: covRow, rowX0: rowX0, rowW: rowW, x0f: x0f, x1f: x1f, touchedBounds: touchedBounds);
						k: k + 2;
					}
					sr: sr + 1;
				}
				LoomPolygon:flushCovRow(
					ptr: ptr, rowOff: rowOff, rowX0: rowX0, rowW: rowW,
					covRow: covRow, touchedBounds: touchedBounds,
					invSub: invSub, color: color, srcA: srcA, srcR: srcR, srcG: srcG, srcB: srcB
				);
			}
			py: py + 1;
		}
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
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		if { !target:isValid() } then { return; }
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 3 } then { return; }

		local Float is minXf: xs:get(index: 0); local Float is maxXf: minXf;
		local Float is minYf: ys:get(index: 0); local Float is maxYf: minYf;
		local Int is vi: 1;
		while { vi < n } {
			local Float is vx: xs:get(index: vi); local Float is vy: ys:get(index: vi);
			if { vx < minXf } then { minXf: vx; }
			if { vx > maxXf } then { maxXf: vx; }
			if { vy < minYf } then { minYf: vy; }
			if { vy > maxYf } then { maxYf: vy; }
			vi: vi + 1;
		}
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

		local Array of Float is eYTop: Array(); local Array of Float is eYBot: Array();
		local Array of Float is eXStart: Array(); local Array of Float is eXEnd: Array();
		local Array of Array of Int is buckets: Array();
		LoomPolygon:buildEdgesAndBucketsF(
			xs: xs, ys: ys, n: n, minY: minY, maxY: maxY,
			eYTop: eYTop, eYBot: eYBot, eXStart: eXStart, eXEnd: eXEnd, buckets: buckets
		);
		if { eYTop:length() < 2 } then { return; }

		local Int is ptr: target:pixelsPtr; local Int is bw: target:width;
		local Array of Int is active: Array(); local Array of Float is nodes: Array();
		local Int is py: minY;
		while { py <= maxY } {
			local Float is pyf: py as Float;
			LoomPolygon:advanceActiveEdges(active: active, bucket: buckets:get(index: py - minY), eYBot: eYBot, pyf: pyf);
			LoomPolygon:collectSubRowNodes(active: active, eYTop: eYTop, eYBot: eYBot, eXStart: eXStart, eXEnd: eXEnd, subY: pyf + 0.5, nodes: nodes);
			local Int is rowOff: py * bw * 4;
			local Int is k: 0;
			while { k + 1 < nodes:length() } {
				LoomPolygon:fillSampledSpan(
					ptr: ptr, rowOff: rowOff, py: py, cX0: cX0, cX1: cX1,
					x0f: nodes:get(index: k), x1f: nodes:get(index: k + 1),
					sampleColor: sampleColor, quality: quality
				);
				k: k + 2;
			}
			py: py + 1;
		}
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
		RenderQuality is quality: RenderQuality:MEDIUM
	){
		LoomLine:drawPolylineF(target: target, xs: xs, ys: ys, color: color, thickness: thickness, closed: true, quality: quality);
	}
}
