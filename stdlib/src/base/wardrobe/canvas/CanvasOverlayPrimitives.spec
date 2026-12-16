#! Package base:wardrobe:canvas
#! Theme-driven embossed screen-space overlay primitives (lines, boundaries, and directional handles) for [ICanvasOverlay].

## Reusable screen-space overlay geometry primitives mapped from document coordinates and styled from [Theme].
Class is CanvasOverlayPrimitives{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fabric', [Color, DrawContext, SolidFill]],
		['base', 'suit', Theme],
		['base', 'wardrobe', 'canvas', OverlayHandleKind]
	];

	## Maps document X coordinate [x] into screen space relative to canvas origin [ox] at [zoom].
	held Function of Int is docToScreenX(Int is ox, Int is x, Float is zoom: 1.0){
		local Float is z: if({ zoom > 0.05 }, { zoom }, { 1.0 });
		return ox + (((x as Float) * z) + 0.5) as Int;
	}

	## Maps document Y coordinate [y] into screen space relative to canvas origin [oy] at [zoom].
	held Function of Int is docToScreenY(Int is oy, Int is y, Float is zoom: 1.0){
		local Float is z: if({ zoom > 0.05 }, { zoom }, { 1.0 });
		return oy + (((y as Float) * z) + 0.5) as Int;
	}

	## Maps document span [d] into screen-space pixels at [zoom] (clamped to at least 1 when [d] > 0).
	held Function of Int is docToScreenDim(Int is d, Float is zoom: 1.0){
		if { d <= 0 } then { return 0; }
		local Float is z: if({ zoom > 0.05 }, { zoom }, { 1.0 });
		local Int is scaled: (((d as Float) * z) + 0.5) as Int;
		return if({ scaled < 1 }, { 1 }, { scaled });
	}

	local held Function of Int is mixOpaqueArgb(Color is a, Color is b, Float is t){
		local Float is u: 1.0 - t;
		local Int is r: ((a:red() as Float) * u + (b:red() as Float) * t + 0.5) as Int;
		local Int is g: ((a:green() as Float) * u + (b:green() as Float) * t + 0.5) as Int;
		local Int is bl: ((a:blue() as Float) * u + (b:blue() as Float) * t + 0.5) as Int;
		if { r < 0 } then { r: 0; } else if { r > 255 } then { r: 255; }
		if { g < 0 } then { g: 0; } else if { g > 255 } then { g: 255; }
		if { bl < 0 } then { bl: 0; } else if { bl > 255 } then { bl: 255; }
		return (255 << 24) | (r << 16) | (g << 8) | bl;
	}

	## Resolves [lightArgb, darkArgb, surfaceArgb] from [theme] button, edge, background, and foreground colors.
	local held Function of [Int] is resolveThemePalette(Theme is theme, Boolean is accent: false){
		local Color is bgC: theme:background:resolvedBackground():fill:baseColorA();
		local Color is fgC: theme:foreground:resolvedBackground():fill:baseColorA();
		local Int is bgLum: bgC:red() * 77 + bgC:green() * 150 + bgC:blue() * 29;
		local Int is fgLum: fgC:red() * 77 + fgC:green() * 150 + fgC:blue() * 29;
		local Color is lightRef: if({ bgLum >= fgLum }, { bgC }, { fgC });
		local Color is darkRef: if({ bgLum >= fgLum }, { fgC }, { bgC });
		local Color is btnC: theme:button:resolvedBackground():fill:baseColorA();
		local Color is edgeC: theme:button:resolvedEdge():color;
		local Int is lightArgb: CanvasOverlayPrimitives:mixOpaqueArgb(a: btnC, b: lightRef, t: 0.65);
		local Int is darkArgb: CanvasOverlayPrimitives:mixOpaqueArgb(a: edgeC, b: darkRef, t: 0.45);
		local Int is surfArgb: if({ accent }, {
			(255 << 24) | (theme:accent:resolvedBackground():fill:baseColorA():toArgb() & 0x00FFFFFF)
		}, {
			CanvasOverlayPrimitives:mixOpaqueArgb(a: btnC, b: edgeC, t: 0.35)
		});
		return [lightArgb, darkArgb, surfArgb];
	}

	## Computes total embossed line thickness in pixels (`1.4 pt` at [scale], minimum `3 px`).
	held Function of Int is embossedLinePx(Float is scale: 1.0){
		local Float is s: if({ scale > 0.25 }, { scale }, { 1.0 });
		local Int is total: (1.4 * s + 0.5) as Int;
		return if({ total < 3 }, { 3 }, { total });
	}

	## Computes handle bevel thickness in pixels (`1.5 pt` at [scale], minimum `2 px`) for thicker handle embossing.
	local held Function of Int is handleBevelPx(Float is scale: 1.0){
		local Float is s: if({ scale > 0.25 }, { scale }, { 1.0 });
		local Int is b: (1.5 * s + 0.5) as Int;
		return if({ b < 2 }, { 2 }, { b });
	}

	## Draws an embossed line segment (`1 pt` total, minimum `2 px`) with light on the top/left side.
	held Function is paintEmbossedLine(
		DrawContext is ctx,
		Int is x0, Int is y0, Int is x1, Int is y1,
		Theme is theme: (),
		Float is scale: 1.0
	){
		local [Int] is pal: CanvasOverlayPrimitives:resolveThemePalette(theme: theme);
		local Int is lightCol: pal:get(index: 0, default: 0xFFFFFFFF);
		local Int is darkCol: pal:get(index: 1, default: 0xFF18181B);
		local Int is total: CanvasOverlayPrimitives:embossedLinePx(scale: scale);
		local Int is lightPx: total / 2;
		local Int is darkPx: total - lightPx;
		local Float is dx: (x1 - x0) as Float;
		local Float is dy: (y1 - y0) as Float;
		local Float is len: Math:sqrt(value: dx * dx + dy * dy);
		if { len < 0.5 } then { return; }
		# Unit normal oriented toward top (ny < 0) or left (ny == 0 && nx < 0)
		local Float is nx: -dy / len;
		local Float is ny: dx / len;
		if { ny > 0.0 || (ny == 0.0 && nx > 0.0) } then {
			nx: -nx;
			ny: -ny;
		}
		local Float is offL: (lightPx as Float) * 0.5;
		local Float is offD: (darkPx as Float) * 0.5;
		ctx:drawLineF(
			x0: (x0 as Float) + nx * offL, y0: (y0 as Float) + ny * offL,
			x1: (x1 as Float) + nx * offL, y1: (y1 as Float) + ny * offL,
			color: lightCol, thickness: lightPx as Float
		);
		ctx:drawLineF(
			x0: (x0 as Float) - nx * offD, y0: (y0 as Float) - ny * offD,
			x1: (x1 as Float) - nx * offD, y1: (y1 as Float) - ny * offD,
			color: darkCol, thickness: darkPx as Float
		);
	}

	## Draws a screen-space embossed rectangular boundary for document ([x], [y], [w], [h]) at [zoom].
	held Function is paintBoundaryRect(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Theme is theme: (),
		Float is scale: 1.0,
		Int is fillColor: 0
	){
		if { w <= 0 || h <= 0 } then { return; }
		local Int is x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x, zoom: zoom);
		local Int is y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y, zoom: zoom);
		local Int is sw: CanvasOverlayPrimitives:docToScreenDim(d: w, zoom: zoom);
		local Int is sh: CanvasOverlayPrimitives:docToScreenDim(d: h, zoom: zoom);
		if { fillColor != 0 } then {
			ctx:fillRect(x: x0, y: y0, w: sw, h: sh, color: fillColor);
		}
		local Int is x1: x0 + sw;
		local Int is y1: y0 + sh;
		CanvasOverlayPrimitives:paintEmbossedLine(ctx: ctx, x0: x0, y0: y0, x1: x1, y1: y0, theme: theme, scale: scale);
		CanvasOverlayPrimitives:paintEmbossedLine(ctx: ctx, x0: x1, y0: y0, x1: x1, y1: y1, theme: theme, scale: scale);
		CanvasOverlayPrimitives:paintEmbossedLine(ctx: ctx, x0: x0, y0: y1, x1: x1, y1: y1, theme: theme, scale: scale);
		CanvasOverlayPrimitives:paintEmbossedLine(ctx: ctx, x0: x0, y0: y0, x1: x0, y1: y1, theme: theme, scale: scale);
	}

	## Draws a screen-space embossed elliptical boundary for document ([x], [y], [w], [h]) at [zoom].
	held Function is paintBoundaryEllipse(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Theme is theme: (),
		Float is scale: 1.0,
		Int is fillColor: 0
	){
		if { w <= 0 || h <= 0 } then { return; }
		local Int is x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x, zoom: zoom);
		local Int is y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y, zoom: zoom);
		local Int is sw: CanvasOverlayPrimitives:docToScreenDim(d: w, zoom: zoom);
		local Int is sh: CanvasOverlayPrimitives:docToScreenDim(d: h, zoom: zoom);
		local Int is rx: sw / 2;
		local Int is ry: sh / 2;
		if { fillColor != 0 } then {
			ctx:fillEllipse(cx: x0 + rx, cy: y0 + ry, rx: rx, ry: ry, color: fillColor);
		}
		local [Int] is pal: CanvasOverlayPrimitives:resolveThemePalette(theme: theme);
		local Int is lightCol: pal:get(index: 0, default: 0xFFFFFFFF);
		local Int is darkCol: pal:get(index: 1, default: 0xFF18181B);
		local Int is total: CanvasOverlayPrimitives:embossedLinePx(scale: scale);
		local Int is lightPx: total / 2;
		local Int is darkPx: total - lightPx;
		ctx:strokeEllipse(cx: x0 + rx, cy: y0 + ry + darkPx, rx: rx, ry: ry, color: darkCol, thickness: darkPx as Float);
		ctx:strokeEllipse(cx: x0 + rx, cy: y0 + ry, rx: rx, ry: ry, color: lightCol, thickness: lightPx as Float);
	}

	## Draws an embossed [kind] handle centered at ([hx], [hy]) with thicker theme bevels around a compact surface core.
	held Function is paintHandle(
		DrawContext is ctx,
		Int is hx, Int is hy,
		OverlayHandleKind is kind: OverlayHandleKind:SQUARE,
		Theme is theme: (),
		Float is scale: 1.0,
		Int is radius: 4,
		Boolean is accent: false
	){
		local [Int] is pal: CanvasOverlayPrimitives:resolveThemePalette(theme: theme, accent: accent);
		local Int is lightCol: pal:get(index: 0, default: 0xFFFFFFFF);
		local Int is darkCol: pal:get(index: 1, default: 0xFF18181B);
		local Int is surfCol: pal:get(index: 2, default: 0xFFE2E8F0);
		local Int is bevel: CanvasOverlayPrimitives:handleBevelPx(scale: scale);
		local Int is r: if({ radius >= 3 }, { radius }, { 3 });

		if { kind == OverlayHandleKind:CIRCLE } then {
			local Int is outerR: r + bevel - 1;
			local Int is outerSz: outerR * 2 + 1;
			ctx:fillRoundRect(x: hx - outerR, y: hy - outerR, w: outerSz, h: outerSz, radius: outerR, color: surfCol);
			ctx:strokeRoundRectSplit(
				x: hx - outerR, y: hy - outerR, w: outerSz, h: outerSz,
				radius: outerR, topLeftColor: lightCol, botRightColor: darkCol, thickness: bevel
			);
			return;
		}
		if { kind == OverlayHandleKind:SQUARE } then {
			local Int is outerR: r + bevel - 1;
			local Int is outerSz: outerR * 2 + 1;
			local Int is cornerR: if({ bevel >= 3 }, { 2 }, { 1 });
			ctx:fillRoundRect(x: hx - outerR, y: hy - outerR, w: outerSz, h: outerSz, radius: cornerR, color: surfCol);
			ctx:strokeRoundRectSplit(
				x: hx - outerR, y: hy - outerR, w: outerSz, h: outerSz,
				radius: cornerR, topLeftColor: lightCol, botRightColor: darkCol, thickness: bevel
			);
			return;
		}
		if { kind == OverlayHandleKind:SPIKE } then {
			local Float is outer: (r + bevel) as Float;
			local Int is coreI: if({ r - 1 >= 1 }, { r - 1 }, { 1 });
			local Float is core: coreI as Float;
			local Float is fx: hx as Float;
			local Float is fy: hy as Float;
			CanvasOverlayPrimitives:fillEmbossedPoly(
				ctx: ctx,
				xs: Array([fx, fx + outer, fx, fx - outer]),
				ys: Array([fy - outer, fy, fy + outer, fy]),
				lightCol: lightCol, darkCol: darkCol, surfCol: surfCol,
				coreXs: Array([fx, fx + core, fx, fx - core]),
				coreYs: Array([fy - core, fy, fy + core, fy]),
				bevel: bevel
			);
			return;
		}
		if { kind:ordinal() >= OverlayHandleKind:CORNER_TL:ordinal() && kind:ordinal() <= OverlayHandleKind:CORNER_R:ordinal() } then {
			CanvasOverlayPrimitives:paintCornerHandle(
				ctx: ctx, hx: hx, hy: hy, kind: kind, r: r, bevel: bevel,
				lightCol: lightCol, darkCol: darkCol, surfCol: surfCol
			);
			return;
		}
		if { kind:ordinal() >= OverlayHandleKind:CURVE_TL:ordinal() && kind:ordinal() <= OverlayHandleKind:CURVE_R:ordinal() } then {
			CanvasOverlayPrimitives:paintCurveHandle(
				ctx: ctx, hx: hx, hy: hy, kind: kind, r: r, bevel: bevel,
				lightCol: lightCol, darkCol: darkCol, surfCol: surfCol
			);
			return;
		}
		CanvasOverlayPrimitives:paintTriangleHandle(
			ctx: ctx, hx: hx, hy: hy, kind: kind, r: r, bevel: bevel,
			lightCol: lightCol, darkCol: darkCol, surfCol: surfCol
		);
	}

	local held Function is fillEmbossedPoly(
		DrawContext is ctx,
		Array of Float is xs, Array of Float is ys,
		Int is lightCol, Int is darkCol, Int is surfCol,
		Array of Float is coreXs, Array of Float is coreYs,
		Int is bevel
	){
		local Float is shift: if({ bevel >= 2 }, { 1.5 }, { 1.0 });
		ctx:fillPolygonStyledF(xs: xs, ys: ys, fill: SolidFill(colorA: Color:fromArgb(argb: darkCol)), offX: shift, offY: shift);
		ctx:fillPolygonStyledF(xs: xs, ys: ys, fill: SolidFill(colorA: Color:fromArgb(argb: lightCol)), offX: -shift, offY: -shift);
		ctx:fillPolygonStyledF(xs: coreXs, ys: coreYs, fill: SolidFill(colorA: Color:fromArgb(argb: surfCol)));
	}

	local held Function is paintCornerHandle(
		DrawContext is ctx, Int is hx, Int is hy, OverlayHandleKind is kind, Int is r, Int is bevel,
		Int is lightCol, Int is darkCol, Int is surfCol
	){
		local Float is fx: hx as Float;
		local Float is fy: hy as Float;
		local Float is arm: (r + bevel) as Float;
		local Float is thk: ((bevel + 1) as Float) * 1.4;
		local Float is coreThk: if({ thk * 0.45 >= 1.5 }, { thk * 0.45 }, { 1.5 });
		local Int is sx: 1;
		local Int is sy: 1;
		if { kind == OverlayHandleKind:CORNER_TR || kind == OverlayHandleKind:CORNER_BR } then { sx: -1; }
		if { kind == OverlayHandleKind:CORNER_BL || kind == OverlayHandleKind:CORNER_BR } then { sy: -1; }
		if { kind == OverlayHandleKind:CORNER_T || kind == OverlayHandleKind:CORNER_B } then {
			local Float is dirY: if({ kind == OverlayHandleKind:CORNER_T }, { 1.0 }, { -1.0 });
			local Float is halfW: arm;
			local Array of Float is xs: Array([fx - halfW, fx + halfW, fx + halfW, fx - halfW]);
			local Array of Float is ys: Array([fy - dirY * thk * 0.5, fy - dirY * thk * 0.5, fy + dirY * thk * 0.5, fy + dirY * thk * 0.5]);
			local Array of Float is cxs: Array([fx - halfW + 1.5, fx + halfW - 1.5, fx + halfW - 1.5, fx - halfW + 1.5]);
			local Array of Float is cys: Array([fy - dirY * coreThk * 0.5, fy - dirY * coreThk * 0.5, fy + dirY * coreThk * 0.5, fy + dirY * coreThk * 0.5]);
			CanvasOverlayPrimitives:fillEmbossedPoly(
				ctx: ctx, xs: xs, ys: ys, lightCol: lightCol, darkCol: darkCol, surfCol: surfCol,
				coreXs: cxs, coreYs: cys, bevel: bevel
			);
			return;
		}
		if { kind == OverlayHandleKind:CORNER_L || kind == OverlayHandleKind:CORNER_R } then {
			local Float is dirX: if({ kind == OverlayHandleKind:CORNER_L }, { 1.0 }, { -1.0 });
			local Float is halfH: arm;
			local Array of Float is xs: Array([fx - dirX * thk * 0.5, fx + dirX * thk * 0.5, fx + dirX * thk * 0.5, fx - dirX * thk * 0.5]);
			local Array of Float is ys: Array([fy - halfH, fy - halfH, fy + halfH, fy + halfH]);
			local Array of Float is cxs: Array([fx - dirX * coreThk * 0.5, fx + dirX * coreThk * 0.5, fx + dirX * coreThk * 0.5, fx - dirX * coreThk * 0.5]);
			local Array of Float is cys: Array([fy - halfH + 1.5, fy - halfH + 1.5, fy + halfH - 1.5, fy + halfH - 1.5]);
			CanvasOverlayPrimitives:fillEmbossedPoly(
				ctx: ctx, xs: xs, ys: ys, lightCol: lightCol, darkCol: darkCol, surfCol: surfCol,
				coreXs: cxs, coreYs: cys, bevel: bevel
			);
			return;
		}
		local Int is outerR: r + bevel - 1;
		local Int is sqSz: outerR * 2 + 1;
		local Int is ext: outerR;
		local Int is legLen: sqSz + ext;
		local Int is cornerR: if({ bevel >= 3 }, { 2 }, { 1 });
		local Int is innerR: if({ cornerR > 1 }, { cornerR - 1 }, { 0 });
		local Int is hx0: if({ sx > 0 }, { hx - outerR }, { hx - outerR - ext });
		local Int is hy0: hy - outerR;
		local Int is vx0: hx - outerR;
		local Int is vy0: if({ sy > 0 }, { hy - outerR }, { hy - outerR - ext });

		# Pass 1: bottom-right dark bevel across both legs.
		ctx:fillRoundRect(x: hx0, y: hy0, w: legLen, h: sqSz, radius: cornerR, color: darkCol);
		ctx:fillRoundRect(x: vx0, y: vy0, w: sqSz, h: legLen, radius: cornerR, color: darkCol);
		# Pass 2: top-left light bevel inset from bottom-right by [bevel].
		ctx:fillRoundRect(x: hx0, y: hy0, w: legLen - bevel, h: sqSz - bevel, radius: cornerR, color: lightCol);
		ctx:fillRoundRect(x: vx0, y: vy0, w: sqSz - bevel, h: legLen - bevel, radius: cornerR, color: lightCol);
		# Pass 3: seamless inner surface core inset by [bevel] on all sides.
		ctx:fillRoundRect(x: hx0 + bevel, y: hy0 + bevel, w: legLen - bevel * 2, h: sqSz - bevel * 2, radius: innerR, color: surfCol);
		ctx:fillRoundRect(x: vx0 + bevel, y: vy0 + bevel, w: sqSz - bevel * 2, h: legLen - bevel * 2, radius: innerR, color: surfCol);
	}

	local held Function is paintCurveHandle(
		DrawContext is ctx, Int is hx, Int is hy, OverlayHandleKind is kind, Int is r, Int is bevel,
		Int is lightCol, Int is darkCol, Int is surfCol
	){
		# Quarter-circle arc for TL/TR/BL/BR; half-circle arc for T/B/L/R
		local Float is startDeg: 180.0;
		local Float is spanDeg: 90.0;
		if { kind == OverlayHandleKind:CURVE_TR } then { startDeg: 270.0; }
		else if { kind == OverlayHandleKind:CURVE_BR } then { startDeg: 0.0; }
		else if { kind == OverlayHandleKind:CURVE_BL } then { startDeg: 90.0; }
		else if { kind == OverlayHandleKind:CURVE_T } then { startDeg: 180.0; spanDeg: 180.0; }
		else if { kind == OverlayHandleKind:CURVE_R } then { startDeg: 270.0; spanDeg: 180.0; }
		else if { kind == OverlayHandleKind:CURVE_B } then { startDeg: 0.0; spanDeg: 180.0; }
		else if { kind == OverlayHandleKind:CURVE_L } then { startDeg: 90.0; spanDeg: 180.0; }

		local Float is rad: (r + bevel) as Float;
		local Float is degToRad: 0.0174532925;
		local Int is segs: 8;
		local Array of Float is xs: Array();
		local Array of Float is ys: Array();
		local Int is i: 0;
		while { i <= segs } {
			local Float is a: (startDeg + (spanDeg * (i as Float)) / (segs as Float)) * degToRad;
			xs:add(item: (hx as Float) + Math:cos(value: a) * rad);
			ys:add(item: (hy as Float) + Math:sin(value: a) * rad);
			i: i + 1;
		}
		local Float is outerW: (bevel + 2) as Float;
		local Float is coreW: if({ outerW * 0.4 >= 1.5 }, { outerW * 0.4 }, { 1.5 });
		ctx:drawPolylineF(xs: xs, ys: ys, color: darkCol, thickness: outerW, closed: false, offX: 1.0, offY: 1.0);
		ctx:drawPolylineF(xs: xs, ys: ys, color: lightCol, thickness: outerW, closed: false, offX: -1.0, offY: -1.0);
		ctx:drawPolylineF(xs: xs, ys: ys, color: surfCol, thickness: coreW, closed: false);
	}

	local held Function is paintTriangleHandle(
		DrawContext is ctx, Int is hx, Int is hy, OverlayHandleKind is kind, Int is r, Int is bevel,
		Int is lightCol, Int is darkCol, Int is surfCol
	){
		local Float is angleDeg: 225.0;
		if { kind == OverlayHandleKind:TRIANGLE_TR } then { angleDeg: 315.0; }
		else if { kind == OverlayHandleKind:TRIANGLE_BR } then { angleDeg: 45.0; }
		else if { kind == OverlayHandleKind:TRIANGLE_BL } then { angleDeg: 135.0; }
		else if { kind == OverlayHandleKind:TRIANGLE_T } then { angleDeg: 270.0; }
		else if { kind == OverlayHandleKind:TRIANGLE_R } then { angleDeg: 0.0; }
		else if { kind == OverlayHandleKind:TRIANGLE_B } then { angleDeg: 90.0; }
		else if { kind == OverlayHandleKind:TRIANGLE_L } then { angleDeg: 180.0; }

		local Float is rad: angleDeg * 0.0174532925;
		local Float is outer: (r + bevel + 1) as Float;
		local Int is coreI: if({ r - 1 >= 1 }, { r - 1 }, { 1 });
		local Float is core: coreI as Float;
		local Float is a1: rad + 2.35619449;
		local Float is a2: rad - 2.35619449;
		local Float is fx: hx as Float;
		local Float is fy: hy as Float;
		CanvasOverlayPrimitives:fillEmbossedPoly(
			ctx: ctx,
			xs: Array([fx + Math:cos(value: rad) * outer, fx + Math:cos(value: a1) * outer, fx + Math:cos(value: a2) * outer]),
			ys: Array([fy + Math:sin(value: rad) * outer, fy + Math:sin(value: a1) * outer, fy + Math:sin(value: a2) * outer]),
			lightCol: lightCol, darkCol: darkCol, surfCol: surfCol,
			coreXs: Array([fx + Math:cos(value: rad) * core, fx + Math:cos(value: a1) * core, fx + Math:cos(value: a2) * core]),
			coreYs: Array([fy + Math:sin(value: rad) * core, fy + Math:sin(value: a1) * core, fy + Math:sin(value: a2) * core]),
			bevel: bevel
		);
	}

	## Draws 8 embossed resize handles around document ([x], [y], [w], [h]) at [zoom].
	held Function is paintSelectionHandles(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Theme is theme: (),
		Float is scale: 1.0,
		Int is radius: 4
	){
		if { w <= 0 || h <= 0 } then { return; }
		local Int is x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x, zoom: zoom);
		local Int is y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y, zoom: zoom);
		local Int is sw: CanvasOverlayPrimitives:docToScreenDim(d: w, zoom: zoom);
		local Int is sh: CanvasOverlayPrimitives:docToScreenDim(d: h, zoom: zoom);
		local Int is x2: x0 + sw;
		local Int is y2: y0 + sh;
		local Int is xm: x0 + sw / 2;
		local Int is ym: y0 + sh / 2;
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x0, hy: y0, kind: OverlayHandleKind:CORNER_TL, theme: theme, scale: scale, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: xm, hy: y0, kind: OverlayHandleKind:SQUARE, theme: theme, scale: scale, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x2, hy: y0, kind: OverlayHandleKind:CORNER_TR, theme: theme, scale: scale, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x2, hy: ym, kind: OverlayHandleKind:SQUARE, theme: theme, scale: scale, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x2, hy: y2, kind: OverlayHandleKind:CORNER_BR, theme: theme, scale: scale, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: xm, hy: y2, kind: OverlayHandleKind:SQUARE, theme: theme, scale: scale, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x0, hy: y2, kind: OverlayHandleKind:CORNER_BL, theme: theme, scale: scale, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x0, hy: ym, kind: OverlayHandleKind:SQUARE, theme: theme, scale: scale, radius: radius);
	}

	## Draws a screen-space embossed selection boundary and 8 resize handles for document ([x], [y], [w], [h]) at [zoom].
	held Function is paintSelectionBox(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Theme is theme: (),
		Float is scale: 1.0,
		Int is handleRadius: 4
	){
		if { w <= 0 || h <= 0 } then { return; }
		CanvasOverlayPrimitives:paintBoundaryRect(
			ctx: ctx, ox: ox, oy: oy, x: x, y: y, w: w, h: h, zoom: zoom,
			theme: theme, scale: scale, fillColor: 0
		);
		CanvasOverlayPrimitives:paintSelectionHandles(
			ctx: ctx, ox: ox, oy: oy, x: x, y: y, w: w, h: h, zoom: zoom,
			theme: theme, scale: scale, radius: handleRadius
		);
	}

	## Draws a screen-space embossed polyline from document ([xs], [ys]) at [zoom], optionally closing the loop.
	held Function is paintPolyline(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Array of Int is xs,
		Array of Int is ys,
		Float is zoom: 1.0,
		Theme is theme: (),
		Float is scale: 1.0,
		Boolean is closed: false
	){
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 2 } then { return; }
		local Int is i: 0;
		while { i + 1 < n } {
			CanvasOverlayPrimitives:paintEmbossedLine(
				ctx: ctx,
				x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: xs:get(index: i), zoom: zoom),
				y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ys:get(index: i), zoom: zoom),
				x1: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: xs:get(index: i + 1), zoom: zoom),
				y1: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ys:get(index: i + 1), zoom: zoom),
				theme: theme, scale: scale
			);
			i: i + 1;
		}
		if { closed && n >= 3 } then {
			CanvasOverlayPrimitives:paintEmbossedLine(
				ctx: ctx,
				x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: xs:get(index: n - 1), zoom: zoom),
				y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ys:get(index: n - 1), zoom: zoom),
				x1: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: xs:get(index: 0), zoom: zoom),
				y1: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ys:get(index: 0), zoom: zoom),
				theme: theme, scale: scale
			);
		}
	}

	## Draws an embossed Bezier control arm line between document points ([x0], [y0]) and ([x1], [y1]) at [zoom].
	held Function is paintControlArm(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x0, Int is y0, Int is x1, Int is y1,
		Float is zoom: 1.0,
		Theme is theme: (),
		Float is scale: 1.0
	){
		CanvasOverlayPrimitives:paintEmbossedLine(
			ctx: ctx,
			x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x0, zoom: zoom),
			y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y0, zoom: zoom),
			x1: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x1, zoom: zoom),
			y1: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y1, zoom: zoom),
			theme: theme, scale: scale
		);
	}

	## Draws an embossed circular Bezier control handle at document ([x], [y]) at [zoom].
	held Function is paintControlHandle(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y,
		Float is zoom: 1.0,
		OverlayHandleKind is kind: OverlayHandleKind:CIRCLE,
		Theme is theme: (),
		Float is scale: 1.0,
		Int is radius: 4,
		Boolean is accent: true
	){
		local Int is sx: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x, zoom: zoom);
		local Int is sy: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y, zoom: zoom);
		CanvasOverlayPrimitives:paintHandle(
			ctx: ctx, hx: sx, hy: sy, kind: kind, theme: theme, scale: scale, radius: radius, accent: accent
		);
	}
}
