#! Package specdraw:model
#! Pure geometric shape entity stored on a [DrawLayer].

## A vector primitive ([ShapeKind]) with bounding box, optional nodes, corner radius, and fill/stroke styling.
Class is DrawShape{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [Color, FillStyle, GradientBounds, LinearFill, RadialFill, SolidFill]],
		['specdraw', 'model', [FillKind, ShapeKind, ShapeNode]]
	];

	Int is id: 0;
	ShapeKind is kind: ShapeKind:RECTANGLE;
	Int is x: 0;
	Int is y: 0;
	Int is w: 0;
	Int is h: 0;
	Int is cornerRadius: 0;
	FillKind is fillKind: FillKind:SOLID;
	Int is fillColor: 0xFF4C8BF5;
	Int is fillColor2: 0xFF1E3A8A;
	Float is gradAngleDeg: 0.0;
	Int is strokeColor: 0xFF1B3A70;
	Int is strokeWidth: 2;
	Boolean is closed: true;
	Array of ShapeNode is nodes: Array();

	## Builds the [FillStyle] matching this shape's [fillKind], [fillColor], [fillColor2], and [gradAngleDeg].
	Function of FillStyle is buildFillStyle(){
		local Color is c1: DrawShape:argbToColor(argb: fillColor);
		local Color is c2: DrawShape:argbToColor(argb: fillColor2);
		if { fillKind == FillKind:LINEAR_GRADIENT } then {
			return LinearFill(
				bounds: GradientBounds:INSCRIBE,
				colorA: c1,
				colorB: c2,
				angleDeg: gradAngleDeg,
				blendWidth: 1.0,
				smooth: 0.5
			) as FillStyle;
		}
		if { fillKind == FillKind:RADIAL_GRADIENT } then {
			return RadialFill(
				bounds: GradientBounds:INSCRIBE,
				colorA: c1,
				colorB: c2,
				blendWidth: 1.0,
				smooth: 0.5
			) as FillStyle;
		}
		return SolidFill(colorA: c1) as FillStyle;
	}

	## Converts a packed ARGB `Int` into a `base:fabric:Color`.
	held Function of Color is argbToColor(Int is argb){
		return Color(
			r: (argb >> 16) & 255,
			g: (argb >> 8) & 255,
			b: argb & 255,
			a: (argb >> 24) & 255
		);
	}

	## Recomputes ([x], [y], [w], [h]) from [nodes] for `POLYGON` and `CURVE` shapes.
	Function is recomputeBoundsFromNodes(){
		if { nodes:length() == 0 } then { return; }
		local Array of Int is xs: Array();
		local Array of Int is ys: Array();
		samplePolyline(outXs: xs, outYs: ys, segsPerSpan: 8);
		if { xs:length() == 0 } then { return; }
		local Int is minX: xs:get(index: 0);
		local Int is maxX: minX;
		local Int is minY: ys:get(index: 0);
		local Int is maxY: minY;
		local Int is i: 1;
		while { i < xs:length() } {
			local Int is px: xs:get(index: i);
			local Int is py: ys:get(index: i);
			if { px < minX } then { minX: px; }
			if { px > maxX } then { maxX: px; }
			if { py < minY } then { minY: py; }
			if { py > maxY } then { maxY: py; }
			i: i + 1;
		}
		x: minX;
		y: minY;
		w: if({ maxX - minX < 1 }, { 1 }, { maxX - minX });
		h: if({ maxY - minY < 1 }, { 1 }, { maxY - minY });
	}

	## Populates [outXs] and [outYs] with the polygon vertices or sampled Bezier curve points.
	Function is samplePolyline(Array of Int is outXs, Array of Int is outYs, Int is segsPerSpan: 12){
		local Int is n: nodes:length();
		if { n == 0 } then { return; }
		if { kind == ShapeKind:POLYGON || n == 1 } then {
			local Int is i: 0;
			while { i < n } {
				local ShapeNode is nd: nodes:get(index: i);
				outXs:add(item: nd:x);
				outYs:add(item: nd:y);
				i: i + 1;
			}
			return;
		}
		local Int is spanCount: if({ closed && n >= 2 }, { n }, { n - 1 });
		local Int is segs: if({ segsPerSpan < 2 }, { 2 }, { segsPerSpan });
		local Int is si: 0;
		while { si < spanCount } {
			local ShapeNode is n0: nodes:get(index: si);
			local ShapeNode is n1: nodes:get(index: (si + 1) % n);
			local Int is startStep: if({ si == 0 }, { 0 }, { 1 });
			local Int is step: startStep;
			while { step <= segs } {
				local Float is t: (step as Float) / (segs as Float);
				local Float is u: 1.0 - t;
				local Float is u2: u * u;
				local Float is t2: t * t;
				local Float is b0: u2 * u;
				local Float is b1: 3.0 * u2 * t;
				local Float is b2: 3.0 * u * t2;
				local Float is b3: t2 * t;
				local Float is fx: b0 * (n0:x as Float) + b1 * (n0:cx2 as Float) + b2 * (n1:cx1 as Float) + b3 * (n1:x as Float);
				local Float is fy: b0 * (n0:y as Float) + b1 * (n0:cy2 as Float) + b2 * (n1:cy1 as Float) + b3 * (n1:y as Float);
				outXs:add(item: (fx + 0.5) as Int);
				outYs:add(item: (fy + 0.5) as Int);
				step: step + 1;
			}
			si: si + 1;
		}
	}

	## Returns `true` if document point ([px], [py]) hits this shape's geometry.
	Function of Boolean is containsPoint(Int is px, Int is py){
		if { kind == ShapeKind:POLYGON || kind == ShapeKind:CURVE } then {
			local Array of Int is xs: Array();
			local Array of Int is ys: Array();
			samplePolyline(outXs: xs, outYs: ys, segsPerSpan: 10);
			if { xs:length() < 2 } then { return false; }
			if { closed && xs:length() >= 3 } then {
				return pointInPoly(px: px, py: py, xs: xs, ys: ys);
			}
			return nearPolyline(px: px, py: py, xs: xs, ys: ys, tol: if({ strokeWidth > 4 }, { strokeWidth + 4 }, { 8 }));
		}
		if { w <= 0 || h <= 0 } then { return false; }
		if { px < x || px >= x + w || py < y || py >= y + h } then { return false; }
		if { kind == ShapeKind:RECTANGLE } then { return true; }
		local Float is rx: (w as Float) * 0.5;
		local Float is ry: (h as Float) * 0.5;
		local Float is cx: (x as Float) + rx;
		local Float is cy: (y as Float) + ry;
		local Float is dx: ((px as Float) + 0.5 - cx) / rx;
		local Float is dy: ((py as Float) + 0.5 - cy) / ry;
		return (dx * dx + dy * dy) <= 1.0;
	}

	local Function of Boolean is pointInPoly(Int is px, Int is py, Array of Int is xs, Array of Int is ys){
		local Boolean is inside: false;
		local Int is n: xs:length();
		local Int is j: n - 1;
		local Int is i: 0;
		while { i < n } {
			local Int is xi: xs:get(index: i);
			local Int is yi: ys:get(index: i);
			local Int is xj: xs:get(index: j);
			local Int is yj: ys:get(index: j);
			if { ((yi > py) != (yj > py)) && (yj != yi) } then {
				local Float is ix: (xi as Float) + ((py - yi) as Float) * ((xj - xi) as Float) / ((yj - yi) as Float);
				if { (px as Float) < ix } then { inside: !inside; }
			}
			j: i;
			i: i + 1;
		}
		return inside;
	}

	local Function of Boolean is nearPolyline(Int is px, Int is py, Array of Int is xs, Array of Int is ys, Int is tol){
		local Int is tolSq: tol * tol;
		local Int is i: 0;
		while { i + 1 < xs:length() } {
			local Int is ax: xs:get(index: i);
			local Int is ay: ys:get(index: i);
			local Int is bx: xs:get(index: i + 1);
			local Int is by: ys:get(index: i + 1);
			local Float is vx: (bx - ax) as Float;
			local Float is vy: (by - ay) as Float;
			local Float is lenSq: vx * vx + vy * vy;
			local Float is t: if({ lenSq > 0.001 }, { (((px - ax) as Float) * vx + ((py - ay) as Float) * vy) / lenSq }, { 0.0 });
			if { t < 0.0 } then { t: 0.0; }
			if { t > 1.0 } then { t: 1.0; }
			local Float is dx: (px as Float) - ((ax as Float) + vx * t);
			local Float is dy: (py as Float) - ((ay as Float) + vy * t);
			if { (dx * dx + dy * dy) <= (tolSq as Float) } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Translates this shape and all its [nodes] by ([dx], [dy]).
	Function is moveBy(Int is dx, Int is dy){
		x: x + dx;
		y: y + dy;
		local Int is i: 0;
		while { i < nodes:length() } {
			nodes:get(index: i):moveBy(dx: dx, dy: dy);
			i: i + 1;
		}
	}
}
