#! Package specdraw:model
#! Pure geometric shape entity stored on a [DrawLayer].

## A vector primitive ([ShapeKind]) with bounding box, optional nodes, corner radius, and fill/stroke styling.
Class is DrawShape{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'sys', [as Defer(), SpinLock]],
		['base', 'struct', Array],
		['base', 'fabric', [Color, FillStyle, GradientFill, GradientKind, GradientSpread, GradientStop, SolidFill, VectorPath]],
		['base', 'wardrobe', TextAlign],
		['specdraw', 'model', [FillKind, ShapeKind, ShapeNode]]
	];

	held Float is BEZIER_CIRCLE_KAPPA: 0.5522847498;

	Int is id: 0;
	ShapeKind is kind: ShapeKind:RECTANGLE;
	Boolean is visible: true;
	Int is x: 0;
	Int is y: 0;
	Int is w: 0;
	Int is h: 0;
	Int is cornerRadius: 0;
	FillKind is fillKind: FillKind:SOLID;
	Int is fillColor: 0xFF4C8BF5;
	Int is fillColor2: 0xFF1E3A8A;
	Float is gradAngleDeg: 0.0;
	Float is gradX1: 0.0;
	Float is gradY1: 0.5;
	Float is gradX2: 1.0;
	Float is gradY2: 0.5;
	Float is gradCx: 0.5;
	Float is gradCy: 0.5;
	Float is gradR: 0.5;
	Float is gradRx: 0.5;
	Float is gradRy: 0.5;
	Float is gradFx: 0.5;
	Float is gradFy: 0.5;
	Boolean is hasCustomGradCoords: false;
	GradientSpread is gradSpread: GradientSpread:PAD;
	Array of GradientStop is gradStops: Array();
	Int is strokeColor: 0xFF1B3A70;
	Int is strokeWidth: 2;
	Boolean is closed: true;
	Array of ShapeNode is nodes: Array();
	String is imageHref: '';
	Int is imageNatW: 0;
	Int is imageNatH: 0;
	String is textContent: 'Text';
	Int is fontSize: 24;
	Boolean is textBold: false;
	Boolean is textItalic: false;
	Boolean is textMono: false;
	TextAlign is textAlign: TextAlign:LEFT;

	local VectorPath is cachedPath: ();
	local Boolean is hasCachedPath: false;
	local SpinLock is pathLock: ();

	## Builds the [FillStyle] matching this shape's [fillKind], stops, and gradient geometry.
	Function of FillStyle is buildFillStyle(){
		local Color is c1: DrawShape:argbToColor(argb: fillColor);
		if { fillKind == FillKind:SOLID } then {
			return SolidFill(colorA: c1) as FillStyle;
		}
		local Array of GradientStop is useStops: Array();
		if { gradStops:length() >= 2 } then {
			local Int is si: 0;
			while { si < gradStops:length() } {
				useStops:add(item: gradStops:get(index: si));
				si: si + 1;
			}
		} else {
			useStops:add(item: GradientStop(offset: 0.0, color: c1));
			useStops:add(item: GradientStop(offset: 1.0, color: DrawShape:argbToColor(argb: fillColor2)));
		}
		local GradientKind is gk: GradientKind:LINEAR;
		if { fillKind == FillKind:RADIAL_GRADIENT } then { gk: GradientKind:RADIAL; }
		if { fillKind == FillKind:CONICAL_GRADIENT } then { gk: GradientKind:CONICAL; }

		local Float is lx1: gradX1;
		local Float is ly1: gradY1;
		local Float is lx2: gradX2;
		local Float is ly2: gradY2;
		if { !hasCustomGradCoords && gk == GradientKind:LINEAR } then {
			local Float is rad: gradAngleRad();
			local Float is dx: Math:cos(value: rad) * 0.5;
			local Float is dy: Math:sin(value: rad) * 0.5;
			lx1: 0.5 - dx;
			ly1: 0.5 - dy;
			lx2: 0.5 + dx;
			ly2: 0.5 + dy;
		}
		return GradientFill(
			kind: gk,
			spread: gradSpread,
			stops: useStops,
			x1: lx1, y1: ly1, x2: lx2, y2: ly2,
			cx: gradCx, cy: gradCy, r: gradR, rx: effectiveGradRx(), ry: effectiveGradRy(), fx: gradFx, fy: gradFy,
			angleDeg: gradAngleDeg
		) as FillStyle;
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

	## Converts a `base:fabric:Color` into a packed ARGB `Int`.
	held Function of Int is colorToArgb(Color is c){
		return c:toArgb();
	}

	## Ensures [gradStops] has at least 2 stops, seeding from [fillColor] and [fillColor2] when empty.
	Function is ensureGradStops(){
		if { gradStops:length() >= 2 } then { return; }
		gradStops:clear();
		gradStops:add(item: GradientStop(offset: 0.0, color: DrawShape:argbToColor(argb: fillColor)));
		gradStops:add(item: GradientStop(offset: 1.0, color: DrawShape:argbToColor(argb: fillColor2)));
	}

	## Keeps legacy [fillColor] and [fillColor2] synchronized with the first and last [gradStops].
	Function is syncLegacyFillColorsFromStops(){
		if { gradStops:length() >= 1 } then {
			fillColor: DrawShape:colorToArgb(c: gradStops:get(index: 0):color);
		}
		if { gradStops:length() >= 2 } then {
			fillColor2: DrawShape:colorToArgb(c: gradStops:get(index: gradStops:length() - 1):color);
		}
	}

	## Effective normalized radial gradient horizontal radius (`> 0`).
	Function of Float is effectiveGradRx(){
		if { hasCustomGradCoords } then { return gradRx; }
		return gradR;
	}

	## Effective normalized radial gradient vertical radius (`> 0`).
	Function of Float is effectiveGradRy(){
		if { hasCustomGradCoords } then { return gradRy; }
		return gradR;
	}

	local Function of Float is gradAngleRad(){
		return gradAngleDeg * pi() / 180.0;
	}

	## Effective normalized linear gradient start X (`0..1`).
	Function of Float is effectiveGradX1(){
		if { hasCustomGradCoords } then { return gradX1; }
		return 0.5 - Math:cos(value: gradAngleRad()) * 0.5;
	}

	## Effective normalized linear gradient start Y (`0..1`).
	Function of Float is effectiveGradY1(){
		if { hasCustomGradCoords } then { return gradY1; }
		return 0.5 - Math:sin(value: gradAngleRad()) * 0.5;
	}

	## Effective normalized linear gradient end X (`0..1`).
	Function of Float is effectiveGradX2(){
		if { hasCustomGradCoords } then { return gradX2; }
		return 0.5 + Math:cos(value: gradAngleRad()) * 0.5;
	}

	## Effective normalized linear gradient end Y (`0..1`).
	Function of Float is effectiveGradY2(){
		if { hasCustomGradCoords } then { return gradY2; }
		return 0.5 + Math:sin(value: gradAngleRad()) * 0.5;
	}

	## Recomputes ([x], [y], [w], [h]) from [nodes] for `POLYGON` and `CURVE` shapes.
	Function is recomputeBoundsFromNodes(){
		invalidatePath();
		if { nodes:length() == 0 } then { return; }
		local [Int] is xs: [];
		local [Int] is ys: [];
		samplePolylineList(outXs: xs, outYs: ys, segsPerSpan: 8);
		if { xs:isEmpty() } then { return; }
		local Int is minX: xs:get(index: 0);
		local Int is maxX: minX;
		local Int is minY: ys:get(index: 0);
		local Int is maxY: minY;
		times xs:length() { (Int is i)
			if { i > 0 } then {
				local Int is px: xs:get(index: i);
				local Int is py: ys:get(index: i);
				if { px < minX } then { minX: px; }
				if { px > maxX } then { maxX: px; }
				if { py < minY } then { minY: py; }
				if { py > maxY } then { maxY: py; }
			}
		}
		x: minX;
		y: minY;
		w: if({ maxX - minX < 1 }, { 1 }, { maxX - minX });
		h: if({ maxY - minY < 1 }, { 1 }, { maxY - minY });
	}

	local Function is invalidatePath(){
		pathLock:lock();
		hasCachedPath: false;
		pathLock:unlock();
	}

	local Function is buildVectorPath(){
		if { hasCachedPath } then { return; }
		local VectorPath is nextPath: ();
		local Int is n: nodes:length();
		if { n == 0 } then {
			cachedPath: nextPath;
			hasCachedPath: true;
			return;
		}
		local ShapeNode is first: nodes:get(index: 0);
		nextPath:moveTo(x: first:x, y: first:y);
		if { kind == ShapeKind:POLYGON || n == 1 } then {
			if { n > 1 } then {
				times n - 1 { (Int is offset)
					local ShapeNode is nd: nodes:get(index: offset + 1);
					nextPath:lineTo(x: nd:x, y: nd:y);
				}
			}
		} else {
			local Int is spanCount: if({ closed && n >= 2 }, { n }, { n - 1 });
			times spanCount { (Int is si)
				local ShapeNode is n0: nodes:get(index: si);
				local ShapeNode is n1: nodes:get(index: (si + 1) % n);
				nextPath:curveTo(
					c1x: n0:cx2, c1y: n0:cy2,
					c2x: n1:cx1, c2y: n1:cy1,
					x: n1:x, y: n1:y
				);
			}
		}
		if { closed } then { nextPath:close(); }
		cachedPath: nextPath;
		hasCachedPath: true;
	}

	## Returns `true` if the adaptive [VectorPath] cache needs to be built or refined for [tolDoc].
	Function of Boolean is needsVectorPath(Float is tolDoc){
		pathLock:lock();
		Defer:push(action: local Function(){ pathLock:unlock(); });
		buildVectorPath();
		return cachedPath:needsFlatten(tolDoc: tolDoc);
	}

	## Ensures the adaptive [VectorPath] flattened polyline meets [tolDoc] precision.
	Function is ensureVectorPath(Float is tolDoc){
		pathLock:lock();
		Defer:push(action: local Function(){ pathLock:unlock(); });
		buildVectorPath();
		cachedPath:ensureFlattened(tolDoc: tolDoc);
	}

	## Returns the cached flattened X coordinates (call [ensureVectorPath] first).
	Function of Array of Float is cachedXsF(){
		pathLock:lock();
		Defer:push(action: local Function(){ pathLock:unlock(); });
		return cachedPath:flatXs;
	}

	## Returns the cached flattened Y coordinates (call [ensureVectorPath] first).
	Function of Array of Float is cachedYsF(){
		pathLock:lock();
		Defer:push(action: local Function(){ pathLock:unlock(); });
		return cachedPath:flatYs;
	}

	## Populates [outXs] and [outYs] with rounded integer points of the polygon or sampled Bezier curve.
	Function is samplePolyline(Array of Int is outXs, Array of Int is outYs, Int is segsPerSpan: 12){
		local [Int] is xs: [];
		local [Int] is ys: [];
		samplePolylineList(outXs: xs, outYs: ys, segsPerSpan: segsPerSpan);
		times xs:length() { (Int is i)
			outXs:add(item: xs:get(index: i));
			outYs:add(item: ys:get(index: i));
		}
	}

	local Function is samplePolylineList([Int] is outXs, [Int] is outYs, Int is segsPerSpan: 12){
		local [Float] is fxs: [];
		local [Float] is fys: [];
		samplePolylineFList(outXs: fxs, outYs: fys, segsPerSpan: segsPerSpan);
		times fxs:length() { (Int is i)
			outXs:push(item: Math:round(value: fxs:get(index: i)) as Int);
			outYs:push(item: Math:round(value: fys:get(index: i)) as Int);
		}
	}

	## Populates [outXs] and [outYs] with sub-pixel `Float` points of the polygon or sampled Bezier curve.
	Function is samplePolylineF(Array of Float is outXs, Array of Float is outYs, Int is segsPerSpan: 12){
		local [Float] is fxs: [];
		local [Float] is fys: [];
		samplePolylineFList(outXs: fxs, outYs: fys, segsPerSpan: segsPerSpan);
		times fxs:length() { (Int is i)
			outXs:add(item: fxs:get(index: i));
			outYs:add(item: fys:get(index: i));
		}
	}

	local Function is samplePolylineFList([Float] is outXs, [Float] is outYs, Int is segsPerSpan: 12){
		local Int is n: nodes:length();
		if { n == 0 } then { return; }
		if { kind == ShapeKind:POLYGON || n == 1 } then {
			nodes:each(action: local Function(ShapeNode is nd){
				outXs:push(item: nd:x);
				outYs:push(item: nd:y);
			});
			return;
		}
		local Int is spanCount: if({ closed && n >= 2 }, { n }, { n - 1 });
		local Int is segs: if({ segsPerSpan < 2 }, { 2 }, { segsPerSpan });
		times spanCount { (Int is si)
			local ShapeNode is n0: nodes:get(index: si);
			local ShapeNode is n1: nodes:get(index: (si + 1) % n);
			local Int is startStep: if({ si == 0 }, { 0 }, { 1 });
			times (segs - startStep + 1) { (Int is sOff)
				local Int is step: startStep + sOff;
				local Float is t: (step as Float) / (segs as Float);
				local Float is u: 1.0 - t;
				local Float is u2: u * u;
				local Float is t2: t * t;
				local Float is b0: u2 * u;
				local Float is b1: 3.0 * u2 * t;
				local Float is b2: 3.0 * u * t2;
				local Float is b3: t2 * t;
				local Float is fx: b0 * n0:x + b1 * n0:cx2 + b2 * n1:cx1 + b3 * n1:x;
				local Float is fy: b0 * n0:y + b1 * n0:cy2 + b2 * n1:cy1 + b3 * n1:y;
				outXs:push(item: fx);
				outYs:push(item: fy);
			}
		}
	}

	## Returns `true` if document point ([px], [py]) hits this shape's geometry.
	Function of Boolean is containsPoint(Int is px, Int is py){
		if { kind == ShapeKind:POLYGON || kind == ShapeKind:CURVE } then {
			local [Int] is xs: [];
			local [Int] is ys: [];
			samplePolylineList(outXs: xs, outYs: ys, segsPerSpan: 10);
			if { xs:length() < 2 } then { return false; }
			if { closed && xs:length() >= 3 } then {
				return pointInPoly(px: px, py: py, xs: xs, ys: ys);
			}
			return nearPolyline(px: px, py: py, xs: xs, ys: ys, tol: if({ strokeWidth > 4 }, { strokeWidth + 4 }, { 8 }));
		}
		if { w <= 0 || h <= 0 } then { return false; }
		if { px < x || px >= x + w || py < y || py >= y + h } then { return false; }
		if { kind == ShapeKind:RECTANGLE || kind == ShapeKind:IMAGE || isTextKind() } then { return true; }
		local Float is rx: (w as Float) * 0.5;
		local Float is ry: (h as Float) * 0.5;
		local Float is cx: (x as Float) + rx;
		local Float is cy: (y as Float) + ry;
		local Float is dx: ((px as Float) + 0.5 - cx) / rx;
		local Float is dy: ((py as Float) + 0.5 - cy) / ry;
		return (dx * dx + dy * dy) <= 1.0;
	}

	local Function of Boolean is pointInPoly(Int is px, Int is py, [Int] is xs, [Int] is ys){
		local Boolean is inside: false;
		local Int is n: xs:length();
		local Int is j: n - 1;
		times n { (Int is i)
			local Int is xi: xs:get(index: i);
			local Int is yi: ys:get(index: i);
			local Int is xj: xs:get(index: j);
			local Int is yj: ys:get(index: j);
			if { ((yi > py) != (yj > py)) && (yj != yi) } then {
				local Float is ix: (xi as Float) + ((py - yi) as Float) * ((xj - xi) as Float) / ((yj - yi) as Float);
				if { (px as Float) < ix } then { inside: !inside; }
			}
			j: i;
		}
		return inside;
	}

	local Function of Boolean is nearPolyline(Int is px, Int is py, [Int] is xs, [Int] is ys, Int is tol){
		local Int is tolSq: tol * tol;
		local Boolean is hit: false;
		if { xs:length() < 2 } then { return false; }
		times xs:length() - 1 { (Int is i)
			if { !hit } then {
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
				if { (dx * dx + dy * dy) <= (tolSq as Float) } then { hit: true; }
			}
		}
		return hit;
	}

	## Translates this shape and all its [nodes] by ([dx], [dy]).
	Function is moveBy(Int is dx, Int is dy){
		x: x + dx;
		y: y + dy;
		local Float is fdx: dx as Float;
		local Float is fdy: dy as Float;
		nodes:each(action: local Function(ShapeNode is nd){
			nd:moveBy(dx: fdx, dy: fdy);
		});
		invalidatePath();
	}

	## Resizes this shape to ([nx], [ny], [nw], [nh]), scaling any [nodes] proportionally.
	Function is resizeTo(Int is nx, Int is ny, Int is nw, Int is nh){
		if { nodes:length() > 0 } then {
			local Float is sx: if({ w > 0 }, { (nw as Float) / (w as Float) }, { 1.0 });
			local Float is sy: if({ h > 0 }, { (nh as Float) / (h as Float) }, { 1.0 });
			local Float is ox: x as Float;
			local Float is oy: y as Float;
			local Float is fnx: nx as Float;
			local Float is fny: ny as Float;
			nodes:each(action: local Function(ShapeNode is nd){
				nd:x: fnx + (nd:x - ox) * sx;
				nd:y: fny + (nd:y - oy) * sy;
				nd:cx1: fnx + (nd:cx1 - ox) * sx;
				nd:cy1: fny + (nd:cy1 - oy) * sy;
				nd:cx2: fnx + (nd:cx2 - ox) * sx;
				nd:cy2: fny + (nd:cy2 - oy) * sy;
			});
			invalidatePath();
		}
		x: nx;
		y: ny;
		w: nw;
		h: nh;
	}

	## Rotates this shape around ([cx], [cy]) by [angleRad] radians.
	Function is rotateBy(Float is cx, Float is cy, Float is angleRad){
		if { nodes:length() == 0 } then {
			local Float is fx0: x as Float;
			local Float is fy0: y as Float;
			local Float is fw: w as Float;
			local Float is fh: h as Float;
			if { kind == ShapeKind:RECTANGLE } then {
				kind: ShapeKind:POLYGON;
				closed: true;
				nodes:add(item: ShapeNode(x: fx0, y: fy0));
				nodes:add(item: ShapeNode(x: fx0 + fw, y: fy0));
				nodes:add(item: ShapeNode(x: fx0 + fw, y: fy0 + fh));
				nodes:add(item: ShapeNode(x: fx0, y: fy0 + fh));
			} else {
				local Float is rx: fw * 0.5;
				local Float is ry: fh * 0.5;
				local Float is mx: fx0 + rx;
				local Float is my: fy0 + ry;
				local Float is kx: rx * DrawShape:BEZIER_CIRCLE_KAPPA;
				local Float is ky: ry * DrawShape:BEZIER_CIRCLE_KAPPA;
				kind: ShapeKind:CURVE;
				closed: true;
				nodes:add(item: ShapeNode(x: mx, y: fy0, cx1: mx - kx, cy1: fy0, cx2: mx + kx, cy2: fy0, smooth: true));
				nodes:add(item: ShapeNode(x: fx0 + fw, y: my, cx1: fx0 + fw, cy1: my - ky, cx2: fx0 + fw, cy2: my + ky, smooth: true));
				nodes:add(item: ShapeNode(x: mx, y: fy0 + fh, cx1: mx + kx, cy1: fy0 + fh, cx2: mx - kx, cy2: fy0 + fh, smooth: true));
				nodes:add(item: ShapeNode(x: fx0, y: my, cx1: fx0, cy1: my + ky, cx2: fx0, cy2: my - ky, smooth: true));
			}
		}
		local Float is c: cos(value: angleRad);
		local Float is s: sin(value: angleRad);
		nodes:each(action: local Function(ShapeNode is nd){
			local Float is dx: nd:x - cx;
			local Float is dy: nd:y - cy;
			nd:x: cx + dx * c - dy * s;
			nd:y: cy + dx * s + dy * c;
			local Float is dcx1: nd:cx1 - cx;
			local Float is dcy1: nd:cy1 - cy;
			nd:cx1: cx + dcx1 * c - dcy1 * s;
			nd:cy1: cy + dcx1 * s + dcy1 * c;
			local Float is dcx2: nd:cx2 - cx;
			local Float is dcy2: nd:cy2 - cy;
			nd:cx2: cx + dcx2 * c - dcy2 * s;
			nd:cy2: cy + dcx2 * s + dcy2 * c;
		});
		recomputeBoundsFromNodes();
		invalidatePath();
	}

	## Returns `true` when this shape is either `TEXT` or `TEXT_BOX`.
	Function of Boolean is isTextKind(){
		return kind == ShapeKind:TEXT || kind == ShapeKind:TEXT_BOX;
	}

	## Returns a deep copy of this shape with [newId].
	Function of DrawShape is cloneWithId(Int is newId){
		local Array of ShapeNode is copyNodes: Array();
		nodes:each(action: local Function(ShapeNode is nd){
			copyNodes:add(item: ShapeNode(
				x: nd:x, y: nd:y, cx1: nd:cx1, cy1: nd:cy1, cx2: nd:cx2, cy2: nd:cy2, smooth: nd:smooth, mode: nd:mode
			));
		});
		local Array of GradientStop is copyStops: Array();
		gradStops:each(action: local Function(GradientStop is st){
			copyStops:add(item: GradientStop(offset: st:offset, color: st:color));
		});
		return DrawShape(
			id: newId,
			kind: kind,
			visible: visible,
			x: x, y: y, w: w, h: h,
			cornerRadius: cornerRadius,
			fillKind: fillKind,
			fillColor: fillColor,
			fillColor2: fillColor2,
			gradAngleDeg: gradAngleDeg,
			gradX1: gradX1, gradY1: gradY1, gradX2: gradX2, gradY2: gradY2,
			gradCx: gradCx, gradCy: gradCy, gradR: gradR,
			gradRx: gradRx, gradRy: gradRy,
			gradFx: gradFx, gradFy: gradFy,
			hasCustomGradCoords: hasCustomGradCoords,
			gradSpread: gradSpread,
			gradStops: copyStops,
			strokeColor: strokeColor,
			strokeWidth: strokeWidth,
			closed: closed,
			nodes: copyNodes,
			imageHref: imageHref,
			imageNatW: imageNatW,
			imageNatH: imageNatH,
			textContent: textContent,
			fontSize: fontSize,
			textBold: textBold,
			textItalic: textItalic,
			textMono: textMono,
			textAlign: textAlign
		);
	}
}
