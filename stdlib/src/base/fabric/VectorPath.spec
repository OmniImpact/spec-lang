#! Package base:fabric
#! Resolution-independent vector path with tight bounding box and monotonic flatness caching.

## Reusable 2D vector path supporting lines, cubic Beziers, and monotonic tolerance-bucket flattening.
Class is VectorPath{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fiber', RenderQuality]
	];

	# Segment ops: 0 = moveTo(x, y), 1 = lineTo(x, y), 2 = curveTo(c1x, c1y, c2x, c2y, x, y)
	local [Int] is ops: [];
	local [Float] is coords: [];
	Boolean is closed: false;

	Float is minX: 0.0;
	Float is minY: 0.0;
	Float is maxX: 0.0;
	Float is maxY: 0.0;
	local Boolean is boundsDirty: true;

	Array of Float is flatXs: Array();
	Array of Float is flatYs: Array();
	local Boolean is hasFlat: false;
	local Float is cachedTol: 1000000.0;

	## Clears all segments and resets cached bounds and flattened geometry.
	Function is clear(){
		ops:clear();
		coords:clear();
		closed: false;
		boundsDirty: true;
		hasFlat: false;
		cachedTol: 1000000.0;
		flatXs:clear();
		flatYs:clear();
	}

	## Starts a new subpath at ([x], [y]).
	Function is moveTo(Float is x, Float is y){
		ops:push(item: 0);
		coords:push(item: x);
		coords:push(item: y);
		boundsDirty: true;
		hasFlat: false;
	}

	## Appends a straight line segment to ([x], [y]).
	Function is lineTo(Float is x, Float is y){
		ops:push(item: 1);
		coords:push(item: x);
		coords:push(item: y);
		boundsDirty: true;
		hasFlat: false;
	}

	## Appends a cubic Bezier segment with control points ([c1x], [c1y]), ([c2x], [c2y]) to ([x], [y]).
	Function is curveTo(Float is c1x, Float is c1y, Float is c2x, Float is c2y, Float is x, Float is y){
		ops:push(item: 2);
		coords:push(item: c1x);
		coords:push(item: c1y);
		coords:push(item: c2x);
		coords:push(item: c2y);
		coords:push(item: x);
		coords:push(item: y);
		boundsDirty: true;
		hasFlat: false;
	}

	## Marks the path as closed.
	Function is close(){
		closed: true;
		hasFlat: false;
	}

	## Ensures [minX], [minY], [maxX], [maxY] reflect all current path coordinates.
	Function is ensureBounds(){
		if { !boundsDirty } then { return; }
		boundsDirty: false;
		if { coords:length() < 2 } then {
			minX: 0.0; minY: 0.0; maxX: 0.0; maxY: 0.0;
			return;
		}
		local Float is bx0: coords:get(index: 0, default: 0.0);
		local Float is bx1: bx0;
		local Float is by0: coords:get(index: 1, default: 0.0);
		local Float is by1: by0;
		local Int is i: 2;
		while { i + 1 < coords:length() } {
			local Float is x: coords:get(index: i, default: 0.0);
			local Float is y: coords:get(index: i + 1, default: 0.0);
			if { x < bx0 } then { bx0: x; }
			if { x > bx1 } then { bx1: x; }
			if { y < by0 } then { by0: y; }
			if { y > by1 } then { by1: y; }
			i: i + 2;
		}
		minX: bx0; minY: by0; maxX: bx1; maxY: by1;
	}

	## Returns the bounding box width in path units.
	Function of Float is width(){
		ensureBounds();
		return maxX - minX;
	}

	## Returns the bounding box height in path units.
	Function of Float is height(){
		ensureBounds();
		return maxY - minY;
	}

	## Computes the document-space flatness tolerance for [quality] and [scale].
	held Function of Float is toleranceFor(RenderQuality is quality, Float is scale){
		local Float is pxTol: if({ quality == RenderQuality:LOW }, { 1.5 }, { if({ quality == RenderQuality:HIGH }, { 0.2 }, { 0.5 }) });
		local Float is s: if({ scale > 1.0 }, { scale }, { 1.0 });
		return VectorPath:quantizeTol(tol: pxTol / s);
	}

	local held Function of Float is quantizeTol(Float is tol){
		local Float is b: 4.0;
		while { b > 0.0625 && b * 0.5 >= tol } {
			b: b * 0.5;
		}
		return b;
	}

	## Returns `true` if the flattened polyline cache needs refinement for [tolDoc].
	Function of Boolean is needsFlatten(Float is tolDoc){
		local Float is qTol: VectorPath:quantizeTol(tol: tolDoc);
		return !hasFlat || cachedTol > qTol;
	}

	## Ensures [flatXs] and [flatYs] are flattened to at least [tolDoc] precision.
	## Zooming out reuses finer cached geometry without re-tessellating.
	Function is ensureFlattened(Float is tolDoc){
		local Float is qTol: VectorPath:quantizeTol(tol: tolDoc);
		if { hasFlat && cachedTol <= qTol } then { return; }
		flatXs:clear();
		flatYs:clear();
		local Int is nOps: ops:length();
		local Int is ci: 0;
		local Float is curX: 0.0;
		local Float is curY: 0.0;
		local [Float] is stack: [];
		local Int is oi: 0;
		while { oi < nOps } {
			local Int is op: ops:get(index: oi, default: 0);
			if { op == 0 || op == 1 } then {
				local Float is x: coords:get(index: ci, default: 0.0);
				local Float is y: coords:get(index: ci + 1, default: 0.0);
				ci: ci + 2;
				flatXs:add(item: x);
				flatYs:add(item: y);
				curX: x;
				curY: y;
			} else if { op == 2 } then {
				local Float is c1x: coords:get(index: ci, default: 0.0);
				local Float is c1y: coords:get(index: ci + 1, default: 0.0);
				local Float is c2x: coords:get(index: ci + 2, default: 0.0);
				local Float is c2y: coords:get(index: ci + 3, default: 0.0);
				local Float is x3: coords:get(index: ci + 4, default: 0.0);
				local Float is y3: coords:get(index: ci + 5, default: 0.0);
				ci: ci + 6;
				flattenCubicIterative(
					x0: curX, y0: curY, x1: c1x, y1: c1y, x2: c2x, y2: c2y, x3: x3, y3: y3,
					tol: qTol, stack: stack
				);
				curX: x3;
				curY: y3;
			}
			oi: oi + 1;
		}
		cachedTol: qTol;
		hasFlat: true;
	}

	local Function is flattenCubicIterative(
		Float is x0, Float is y0, Float is x1, Float is y1, Float is x2, Float is y2, Float is x3, Float is y3,
		Float is tol, [Float] is stack
	){
		stack:clear();
		stack:push(item: x0); stack:push(item: y0);
		stack:push(item: x1); stack:push(item: y1);
		stack:push(item: x2); stack:push(item: y2);
		stack:push(item: x3); stack:push(item: y3);
		stack:push(item: 0.0);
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
				flatXs:add(item: ax3);
				flatYs:add(item: ay3);
			} else {
				local Float is m01x: (ax0 + ax1) * 0.5; local Float is m01y: (ay0 + ay1) * 0.5;
				local Float is m12x: (ax1 + ax2) * 0.5; local Float is m12y: (ay1 + ay2) * 0.5;
				local Float is m23x: (ax2 + ax3) * 0.5; local Float is m23y: (ay2 + ay3) * 0.5;
				local Float is m012x: (m01x + m12x) * 0.5; local Float is m012y: (m01y + m12y) * 0.5;
				local Float is m123x: (m12x + m23x) * 0.5; local Float is m123y: (m12y + m23y) * 0.5;
				local Float is mx: (m012x + m123x) * 0.5; local Float is my: (m012y + m123y) * 0.5;
				local Float is nd: depth + 1.0;
				# Push right half first so left half pops first (preserves point order)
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
}
