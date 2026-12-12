#! Package base:loom
#! Scanline polygon fill (solid or sampled) and polygon stroke primitives targeting [FiberTarget].

## Stateless even-odd scanline polygon fill and outline rasterizer.
Class is LoomPolygon{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'fiber', [FiberBlend, FiberTarget]],
		['base', 'loom', [LoomLine, LoomRect]]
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

	## Fills a polygon defined by vertex arrays ([xs], [ys]) using the even-odd rule and solid [color].
	held Function is fillPolygon(FiberTarget is target, Array of Int is xs, Array of Int is ys, Int is color){
		if { !target:isValid() } then { return; }
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 3 || ((color >> 24) & 255) == 0 } then { return; }

		local Int is minY: ys:get(index: 0);
		local Int is maxY: minY;
		local Int is vi: 1;
		while { vi < n } {
			local Int is vy: ys:get(index: vi);
			if { vy < minY } then { minY: vy; }
			if { vy > maxY } then { maxY: vy; }
			vi: vi + 1;
		}
		local Int is cY0: target:minY();
		local Int is cY1: target:maxY();
		if { minY < cY0 } then { minY: cY0; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minY > maxY } then { return; }

		local Array of Int is nodes: Array();
		local Int is py: minY;
		while { py <= maxY } {
			nodes:clear();
			local Int is j: n - 1;
			local Int is i: 0;
			while { i < n } {
				local Int is yi: ys:get(index: i);
				local Int is yj: ys:get(index: j);
				if { (yi < py && yj >= py) || (yj < py && yi >= py) } then {
					local Int is xi: xs:get(index: i);
					local Int is xj: xs:get(index: j);
					local Int is ix: xi + ((py - yi) * (xj - xi)) / (yj - yi);
					nodes:add(item: ix);
				}
				j: i;
				i: i + 1;
			}
			LoomPolygon:sortInts(arr: nodes);
			local Int is k: 0;
			while { k + 1 < nodes:length() } {
				local Int is xStart: nodes:get(index: k);
				local Int is xEnd: nodes:get(index: k + 1);
				if { xEnd >= xStart } then {
					LoomRect:fillRect(target: target, x: xStart, y: py, w: (xEnd - xStart) + 1, h: 1, color: color);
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

		local Int is minY: ys:get(index: 0);
		local Int is maxY: minY;
		local Int is vi: 1;
		while { vi < n } {
			local Int is vy: ys:get(index: vi);
			if { vy < minY } then { minY: vy; }
			if { vy > maxY } then { maxY: vy; }
			vi: vi + 1;
		}
		local Int is cX0: target:minX();
		local Int is cY0: target:minY();
		local Int is cX1: target:maxX();
		local Int is cY1: target:maxY();
		if { minY < cY0 } then { minY: cY0; }
		if { maxY >= cY1 } then { maxY: cY1 - 1; }
		if { minY > maxY } then { return; }

		local Int is ptr: target:pixelsPtr;
		local Int is bw: target:width;
		local Array of Int is nodes: Array();
		local Int is py: minY;
		while { py <= maxY } {
			nodes:clear();
			local Int is j: n - 1;
			local Int is i: 0;
			while { i < n } {
				local Int is yi: ys:get(index: i);
				local Int is yj: ys:get(index: j);
				if { (yi < py && yj >= py) || (yj < py && yi >= py) } then {
					local Int is xi: xs:get(index: i);
					local Int is xj: xs:get(index: j);
					local Int is ix: xi + ((py - yi) * (xj - xi)) / (yj - yi);
					nodes:add(item: ix);
				}
				j: i;
				i: i + 1;
			}
			LoomPolygon:sortInts(arr: nodes);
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
						local Int is off: (py * bw + px) * 4;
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
