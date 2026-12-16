#! Package base:wardrobe:canvas
#! Callback-backed default [ICanvasOverlay] with selection/handle drawing helpers.

## Default [ICanvasOverlay] with paint/input callbacks and selection box helpers.
Class of ICanvasOverlay is CanvasOverlay{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'suit', Theme],
		['base', 'wardrobe', 'canvas', [CanvasOverlayPrimitives, ICanvasOverlay, OverlayHandleKind]]
	];

	Boolean is visible: true;
	Function is onPaint: local Function(DrawContext is _ctx, Int is _ox, Int is _oy, Int is _w, Int is _h, Float is _z){};
	Function of Boolean is onDown: local Function of Boolean (Int is _x, Int is _y){ return false; };
	Function of Boolean is onMove: local Function of Boolean (Int is _x, Int is _y){ return false; };
	Function of Boolean is onUp: local Function of Boolean (Int is _x, Int is _y){ return false; };
	Function of Boolean is onKeyInput: local Function of Boolean (Int is _k, Boolean is _p, Int is _m){ return false; };
	Function of Boolean is onTextInput: local Function of Boolean (Int is _cp, Int is _m){ return false; };

	replace Function is paint(DrawContext is ctx, Int is ox, Int is oy, Int is width, Int is height, Float is zoom){
		if { !visible } then { return; }
		local Function(DrawContext, Int, Int, Int, Int, Float) is cb: onPaint;
		cb(ctx, ox, oy, width, height, zoom);
	}

	replace Function of Boolean is onPointerDown(Int is docX, Int is docY){
		if { !visible } then { return false; }
		local Function of Boolean (Int, Int) is cb: onDown;
		return cb(docX, docY);
	}

	replace Function of Boolean is onPointerMove(Int is docX, Int is docY){
		if { !visible } then { return false; }
		local Function of Boolean (Int, Int) is cb: onMove;
		return cb(docX, docY);
	}

	replace Function of Boolean is onPointerUp(Int is docX, Int is docY){
		if { !visible } then { return false; }
		local Function of Boolean (Int, Int) is cb: onUp;
		return cb(docX, docY);
	}

	replace Function of Boolean is onKey(Int is key, Boolean is pressed, Int is mods){
		if { !visible } then { return false; }
		local Function of Boolean (Int, Boolean, Int) is cb: onKeyInput;
		return cb(key, pressed, mods);
	}

	replace Function of Boolean is onText(Int is codepoint, Int is mods){
		if { !visible } then { return false; }
		local Function of Boolean (Int, Int) is cb: onTextInput;
		return cb(codepoint, mods);
	}

	## Draws a themed, embossed screen-space selection rectangle and 8 resize handles for document ([x], [y], [w], [h]) at [zoom].
	held Function is paintSelectionBox(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Float is zoom: 1.0,
		Theme is theme: (),
		Float is scale: 1.0,
		Int is handleRadius: 4
	){
		CanvasOverlayPrimitives:paintSelectionBox(
			ctx: ctx, ox: ox, oy: oy, x: x, y: y, w: w, h: h, zoom: zoom,
			theme: theme, scale: scale, handleRadius: handleRadius
		);
	}

	## Draws a single themed, embossed handle centered at ([hx], [hy]).
	held Function is paintHandle(
		DrawContext is ctx,
		Int is hx, Int is hy,
		OverlayHandleKind is kind: OverlayHandleKind:SQUARE,
		Theme is theme: (),
		Float is scale: 1.0,
		Int is radius: 4,
		Boolean is accent: false
	){
		CanvasOverlayPrimitives:paintHandle(
			ctx: ctx, hx: hx, hy: hy, kind: kind, theme: theme, scale: scale, radius: radius, accent: accent
		);
	}
}
