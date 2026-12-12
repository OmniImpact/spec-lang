#! Package base:wardrobe:canvas
#! Screen-space overlay drawing primitives (boundaries, handles, and selection boxes) for [ICanvasOverlay].

## Reusable screen-space overlay geometry primitives mapped from document coordinates.
Class is CanvasOverlayPrimitives{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', DrawContext]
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

	## Draws a screen-space rectangular boundary for document ([x], [y], [w], [h]) at [zoom].
	held Function is paintBoundaryRect(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Int is color: 0xFF3898FF,
		Int is thickness: 1,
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
		if { thickness > 0 } then {
			ctx:strokeRect(x: x0, y: y0, w: sw, h: sh, color: color, thickness: thickness);
		}
	}

	## Draws a screen-space elliptical boundary for document ([x], [y], [w], [h]) at [zoom].
	held Function is paintBoundaryEllipse(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Int is color: 0xFF3898FF,
		Float is thickness: 1.0,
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
		if { thickness > 0.0 } then {
			ctx:strokeEllipse(cx: x0 + rx, cy: y0 + ry, rx: rx, ry: ry, color: color, thickness: thickness);
		}
	}

	## Draws a single square resize handle centered at ([hx], [hy]).
	held Function is paintHandle(
		DrawContext is ctx,
		Int is hx, Int is hy,
		Int is accentColor: 0xFF3898FF,
		Int is fillColor: 0xFFFFFFFF,
		Int is radius: 4
	){
		local Int is size: radius * 2 + 1;
		ctx:fillRect(x: hx - radius, y: hy - radius, w: size, h: size, color: fillColor);
		ctx:strokeRect(x: hx - radius, y: hy - radius, w: size, h: size, color: accentColor, thickness: 1);
	}

	## Draws 8 resize handles around document ([x], [y], [w], [h]) at [zoom].
	held Function is paintSelectionHandles(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Int is accentColor: 0xFF3898FF,
		Int is fillColor: 0xFFFFFFFF,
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
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x0, hy: y0, accentColor: accentColor, fillColor: fillColor, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: xm, hy: y0, accentColor: accentColor, fillColor: fillColor, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x2, hy: y0, accentColor: accentColor, fillColor: fillColor, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x2, hy: ym, accentColor: accentColor, fillColor: fillColor, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x2, hy: y2, accentColor: accentColor, fillColor: fillColor, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: xm, hy: y2, accentColor: accentColor, fillColor: fillColor, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x0, hy: y2, accentColor: accentColor, fillColor: fillColor, radius: radius);
		CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x0, hy: ym, accentColor: accentColor, fillColor: fillColor, radius: radius);
	}

	## Draws a screen-space selection boundary and 8 resize handles for document ([x], [y], [w], [h]) at [zoom].
	held Function is paintSelectionBox(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Int is accentColor: 0xFF3898FF,
		Int is handleFillColor: 0xFFFFFFFF,
		Int is handleRadius: 4,
		Int is borderThickness: 1
	){
		if { w <= 0 || h <= 0 } then { return; }
		CanvasOverlayPrimitives:paintBoundaryRect(
			ctx: ctx, ox: ox, oy: oy, x: x, y: y, w: w, h: h, zoom: zoom,
			color: accentColor, thickness: borderThickness, fillColor: 0
		);
		CanvasOverlayPrimitives:paintSelectionHandles(
			ctx: ctx, ox: ox, oy: oy, x: x, y: y, w: w, h: h, zoom: zoom,
			accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius
		);
	}

	## Draws a screen-space polyline from document ([xs], [ys]) at [zoom], optionally closing the loop.
	held Function is paintPolyline(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Array of Int is xs,
		Array of Int is ys,
		Float is zoom: 1.0,
		Int is color: 0xFF3898FF,
		Float is thickness: 1.0,
		Boolean is closed: false
	){
		local Int is n: if({ xs:length() < ys:length() }, { xs:length() }, { ys:length() });
		if { n < 2 } then { return; }
		local Int is i: 0;
		while { i + 1 < n } {
			ctx:drawLine(
				x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: xs:get(index: i), zoom: zoom),
				y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ys:get(index: i), zoom: zoom),
				x1: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: xs:get(index: i + 1), zoom: zoom),
				y1: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ys:get(index: i + 1), zoom: zoom),
				color: color, thickness: thickness
			);
			i: i + 1;
		}
		if { closed && n >= 3 } then {
			ctx:drawLine(
				x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: xs:get(index: n - 1), zoom: zoom),
				y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ys:get(index: n - 1), zoom: zoom),
				x1: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: xs:get(index: 0), zoom: zoom),
				y1: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ys:get(index: 0), zoom: zoom),
				color: color, thickness: thickness
			);
		}
	}

	## Draws a screen-space Bezier control arm line between document points ([x0], [y0]) and ([x1], [y1]) at [zoom].
	held Function is paintControlArm(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x0, Int is y0, Int is x1, Int is y1,
		Float is zoom: 1.0,
		Int is color: 0xFF94A3B8
	){
		ctx:drawLine(
			x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x0, zoom: zoom),
			y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y0, zoom: zoom),
			x1: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x1, zoom: zoom),
			y1: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y1, zoom: zoom),
			color: color, thickness: 1.0
		);
	}

	## Draws a circular screen-space Bezier control handle at document ([x], [y]) at [zoom].
	held Function is paintControlHandle(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y,
		Float is zoom: 1.0,
		Int is accentColor: 0xFF3898FF,
		Int is fillColor: 0xFFFFFFFF,
		Int is radius: 4
	){
		local Int is sx: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: x, zoom: zoom);
		local Int is sy: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: y, zoom: zoom);
		ctx:fillCircle(cx: sx, cy: sy, r: radius, color: fillColor);
		ctx:strokeCircle(cx: sx, cy: sy, r: radius, color: accentColor);
	}
}
