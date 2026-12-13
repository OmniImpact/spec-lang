#! Package specdraw:coordinator
#! Stateless hit-testing and drag math for canvas gradient overlay handles using [GradHandle].

## Hit-tests and updates linear, radial, and conical gradient overlay handles on a [DrawShape].
Class is GradHandleHelper{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['specdraw', 'model', [DrawShape, FillKind, GradHandle]]
	];

	local held Function of Boolean is nearPt(Int is px, Int is py, Int is tx, Int is ty, Int is r){
		local Int is dx: px - tx;
		local Int is dy: py - ty;
		return dx * dx + dy * dy <= r * r;
	}

	## Hit-tests gradient overlay handles on [shape] at ([px], [py]) within radius [hitRadius].
	held Function of GradHandle is hitTest(DrawShape is shape, Int is px, Int is py, Int is hitRadius){
		if { shape:w <= 0 || shape:h <= 0 } then { return GradHandle:NONE; }
		local Float is fw: shape:w as Float;
		local Float is fh: shape:h as Float;
		shape:ensureGradStops();
		return match shape:fillKind when [
			FillKind:LINEAR_GRADIENT: { GradHandleHelper:hitTestLinear(shape: shape, px: px, py: py, r: hitRadius, fw: fw, fh: fh) },
			FillKind:RADIAL_GRADIENT: { GradHandleHelper:hitTestRadial(shape: shape, px: px, py: py, r: hitRadius, fw: fw, fh: fh) },
			FillKind:CONICAL_GRADIENT: { GradHandleHelper:hitTestConical(shape: shape, px: px, py: py, r: hitRadius, fw: fw, fh: fh) },
			else: { GradHandle:NONE }
		];
	}

	local held Function of GradHandle is hitTestLinear(DrawShape is shape, Int is px, Int is py, Int is r, Float is fw, Float is fh){
		local Float is x1: (shape:x as Float) + shape:effectiveGradX1() * fw;
		local Float is y1: (shape:y as Float) + shape:effectiveGradY1() * fh;
		local Float is x2: (shape:x as Float) + shape:effectiveGradX2() * fw;
		local Float is y2: (shape:y as Float) + shape:effectiveGradY2() * fh;
		local Int is si: 1;
		while { si + 1 < shape:gradStops:length() } {
			local Float is t: shape:gradStops:get(index: si):offset;
			local Int is sx: (x1 + (x2 - x1) * t + 0.5) as Int;
			local Int is sy: (y1 + (y2 - y1) * t + 0.5) as Int;
			if { GradHandleHelper:nearPt(px: px, py: py, tx: sx, ty: sy, r: r) } then {
				return GradHandle:STOP(index: si);
			}
			si: si + 1;
		}
		if { GradHandleHelper:nearPt(px: px, py: py, tx: (x1 + 0.5) as Int, ty: (y1 + 0.5) as Int, r: r) } then {
			return GradHandle:START_OR_CENTER;
		}
		if { GradHandleHelper:nearPt(px: px, py: py, tx: (x2 + 0.5) as Int, ty: (y2 + 0.5) as Int, r: r) } then {
			return GradHandle:END_OR_RX;
		}
		return GradHandle:NONE;
	}

	local held Function of GradHandle is hitTestRadial(DrawShape is shape, Int is px, Int is py, Int is r, Float is fw, Float is fh){
		local Float is cx: (shape:x as Float) + shape:gradCx * fw;
		local Float is cy: (shape:y as Float) + shape:gradCy * fh;
		local Float is rad: shape:gradAngleDeg * 3.141592653589793 / 180.0;
		local Float is cosA: Math:cos(value: rad);
		local Float is sinA: Math:sin(value: rad);
		local Float is rxN: shape:effectiveGradRx();
		local Float is ryN: shape:effectiveGradRy();
		local Float is hx: (shape:x as Float) + (shape:gradCx + cosA * rxN) * fw;
		local Float is hy: (shape:y as Float) + (shape:gradCy + sinA * rxN) * fh;
		local Float is vx: (shape:x as Float) + (shape:gradCx - sinA * ryN) * fw;
		local Float is vy: (shape:y as Float) + (shape:gradCy + cosA * ryN) * fh;
		local Int is si: 1;
		while { si + 1 < shape:gradStops:length() } {
			local Float is t: shape:gradStops:get(index: si):offset;
			local Int is sx: (cx + (hx - cx) * t + 0.5) as Int;
			local Int is sy: (cy + (hy - cy) * t + 0.5) as Int;
			if { GradHandleHelper:nearPt(px: px, py: py, tx: sx, ty: sy, r: r) } then {
				return GradHandle:STOP(index: si);
			}
			si: si + 1;
		}
		if { GradHandleHelper:nearPt(px: px, py: py, tx: (cx + 0.5) as Int, ty: (cy + 0.5) as Int, r: r) } then {
			return GradHandle:START_OR_CENTER;
		}
		if { GradHandleHelper:nearPt(px: px, py: py, tx: (hx + 0.5) as Int, ty: (hy + 0.5) as Int, r: r) } then {
			return GradHandle:END_OR_RX;
		}
		if { GradHandleHelper:nearPt(px: px, py: py, tx: (vx + 0.5) as Int, ty: (vy + 0.5) as Int, r: r) } then {
			return GradHandle:RADIAL_RY;
		}
		return GradHandle:NONE;
	}

	local held Function of GradHandle is hitTestConical(DrawShape is shape, Int is px, Int is py, Int is r, Float is fw, Float is fh){
		local Float is cx: (shape:x as Float) + shape:gradCx * fw;
		local Float is cy: (shape:y as Float) + shape:gradCy * fh;
		local Float is rad: shape:gradAngleDeg * 3.141592653589793 / 180.0;
		local Float is armU: 0.35;
		local Int is si: 1;
		while { si + 1 < shape:gradStops:length() } {
			local Float is stAng: rad + shape:gradStops:get(index: si):offset * 6.283185307179586;
			local Int is csx: ((shape:x as Float) + (shape:gradCx + Math:cos(value: stAng) * armU) * fw + 0.5) as Int;
			local Int is csy: ((shape:y as Float) + (shape:gradCy + Math:sin(value: stAng) * armU) * fh + 0.5) as Int;
			if { GradHandleHelper:nearPt(px: px, py: py, tx: csx, ty: csy, r: r) } then {
				return GradHandle:STOP(index: si);
			}
			si: si + 1;
		}
		local Int is ax: ((shape:x as Float) + (shape:gradCx + Math:cos(value: rad) * armU) * fw + 0.5) as Int;
		local Int is ay: ((shape:y as Float) + (shape:gradCy + Math:sin(value: rad) * armU) * fh + 0.5) as Int;
		if { GradHandleHelper:nearPt(px: px, py: py, tx: (cx + 0.5) as Int, ty: (cy + 0.5) as Int, r: r) } then {
			return GradHandle:START_OR_CENTER;
		}
		if { GradHandleHelper:nearPt(px: px, py: py, tx: ax, ty: ay, r: r) } then {
			return GradHandle:END_OR_RX;
		}
		return GradHandle:NONE;
	}

	## Applies a drag of [handle] to ([docX], [docY]) on [shape], invoking [onMoveStop] for stop drags
	## and returning the (potentially re-indexed) active [GradHandle].
	held Function of GradHandle is applyDrag(
		DrawShape is shape,
		GradHandle is handle,
		Int is docX,
		Int is docY,
		Function of Int(Int, Float) is onMoveStop
	){
		if { shape:w <= 0 || shape:h <= 0 } then { return handle; }
		local Float is nx: ((docX - shape:x) as Float) / (shape:w as Float);
		local Float is ny: ((docY - shape:y) as Float) / (shape:h as Float);
		return match shape:fillKind when [
			FillKind:LINEAR_GRADIENT: {
				GradHandleHelper:applyLinear(shape: shape, handle: handle, nx: nx, ny: ny, onMoveStop: onMoveStop)
			},
			FillKind:RADIAL_GRADIENT: {
				GradHandleHelper:applyRadial(shape: shape, handle: handle, nx: nx, ny: ny, onMoveStop: onMoveStop)
			},
			FillKind:CONICAL_GRADIENT: {
				GradHandleHelper:applyConical(shape: shape, handle: handle, nx: nx, ny: ny, onMoveStop: onMoveStop)
			},
			else: { handle }
		];
	}

	local held Function of GradHandle is applyLinear(
		DrawShape is shape,
		GradHandle is handle,
		Float is nx,
		Float is ny,
		Function of Int(Int, Float) is onMoveStop
	){
		if { !shape:hasCustomGradCoords } then {
			shape:gradX1: shape:effectiveGradX1();
			shape:gradY1: shape:effectiveGradY1();
			shape:gradX2: shape:effectiveGradX2();
			shape:gradY2: shape:effectiveGradY2();
			shape:hasCustomGradCoords: true;
		}
		return match handle when [
			GradHandle:START_OR_CENTER: {
				shape:gradX1: nx;
				shape:gradY1: ny;
				handle
			},
			GradHandle:END_OR_RX: {
				shape:gradX2: nx;
				shape:gradY2: ny;
				handle
			},
			GradHandle:STOP: { (Int is idx)
				local Float is dx: shape:gradX2 - shape:gradX1;
				local Float is dy: shape:gradY2 - shape:gradY1;
				local Float is len2: dx * dx + dy * dy;
				if { len2 > 0.0001 } then {
					local Float is t: ((nx - shape:gradX1) * dx + (ny - shape:gradY1) * dy) / len2;
					local Int is nextIdx: onMoveStop(idx, t);
					GradHandle:STOP(index: nextIdx)
				} else {
					handle
				}
			},
			else: { handle }
		];
	}

	local held Function of GradHandle is applyRadial(
		DrawShape is shape,
		GradHandle is handle,
		Float is nx,
		Float is ny,
		Function of Int(Int, Float) is onMoveStop
	){
		if { !shape:hasCustomGradCoords } then {
			shape:gradRx: shape:effectiveGradRx();
			shape:gradRy: shape:effectiveGradRy();
			shape:hasCustomGradCoords: true;
		}
		local Float is ddx: nx - shape:gradCx;
		local Float is ddy: ny - shape:gradCy;
		local Float is rr: Math:sqrt(value: ddx * ddx + ddy * ddy);
		return match handle when [
			GradHandle:START_OR_CENTER: {
				shape:gradCx: nx;
				shape:gradCy: ny;
				shape:gradFx: nx;
				shape:gradFy: ny;
				handle
			},
			GradHandle:END_OR_RX: {
				shape:gradRx: if({ rr < 0.02 }, { 0.02 }, { rr });
				shape:gradR: shape:gradRx;
				if { rr >= 0.02 } then {
					shape:gradAngleDeg: Math:atan2(y: ddy, x: ddx) * 180.0 / 3.141592653589793;
				}
				handle
			},
			GradHandle:RADIAL_RY: {
				shape:gradRy: if({ rr < 0.02 }, { 0.02 }, { rr });
				if { rr >= 0.02 } then {
					shape:gradAngleDeg: Math:atan2(y: ddy, x: ddx) * 180.0 / 3.141592653589793 - 90.0;
				}
				handle
			},
			GradHandle:STOP: { (Int is idx)
				if { shape:gradRx > 0.001 } then {
					local Float is rad: shape:gradAngleDeg * 3.141592653589793 / 180.0;
					local Float is proj: ddx * Math:cos(value: rad) + ddy * Math:sin(value: rad);
					local Int is nextIdx: onMoveStop(idx, proj / shape:gradRx);
					GradHandle:STOP(index: nextIdx)
				} else {
					handle
				}
			},
			else: { handle }
		];
	}

	local held Function of GradHandle is applyConical(
		DrawShape is shape,
		GradHandle is handle,
		Float is nx,
		Float is ny,
		Function of Int(Int, Float) is onMoveStop
	){
		local Float is cdx: nx - shape:gradCx;
		local Float is cdy: ny - shape:gradCy;
		return match handle when [
			GradHandle:START_OR_CENTER: {
				shape:gradCx: nx;
				shape:gradCy: ny;
				handle
			},
			GradHandle:END_OR_RX: {
				shape:gradAngleDeg: Math:atan2(y: cdy, x: cdx) * 180.0 / 3.141592653589793;
				handle
			},
			GradHandle:STOP: { (Int is idx)
				local Float is rad: shape:gradAngleDeg * 3.141592653589793 / 180.0;
				local Float is ang: Math:atan2(y: cdy, x: cdx) - rad;
				local Float is norm: ang / 6.283185307179586;
				local Float is t: norm - Math:floor(value: norm);
				local Int is nextIdx: onMoveStop(idx, t);
				GradHandle:STOP(index: nextIdx)
			},
			else: { handle }
		];
	}
}
