#! Package base:wardrobe:canvas
#! Callback-backed default [ICanvasOverlay] with selection/handle drawing helpers.

## Default [ICanvasOverlay] with paint/input callbacks and selection box helpers.
Class of ICanvasOverlay is CanvasOverlay{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'wardrobe', 'canvas', ICanvasOverlay]
	];

	Boolean is visible: true;
	Function is onPaint: local Function(DrawContext is _ctx, Int is _ox, Int is _oy, Int is _w, Int is _h){};
	Function of Boolean is onDown: local Function of Boolean (Int is _x, Int is _y){ return false; };
	Function of Boolean is onMove: local Function of Boolean (Int is _x, Int is _y){ return false; };
	Function of Boolean is onUp: local Function of Boolean (Int is _x, Int is _y){ return false; };
	Function of Boolean is onKeyInput: local Function of Boolean (Int is _k, Boolean is _p, Int is _m){ return false; };

	replace Function is paint(DrawContext is ctx, Int is ox, Int is oy, Int is width, Int is height){
		if { !visible } then { return; }
		local Function(DrawContext, Int, Int, Int, Int) is cb: onPaint;
		cb(ctx, ox, oy, width, height);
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

	## Draws a selection rectangle and 8 resize handles for ([x], [y], [w], [h]) rooted at ([ox], [oy]).
	held Function is paintSelectionBox(
		DrawContext is ctx,
		Int is ox, Int is oy,
		Int is x, Int is y, Int is w, Int is h,
		Int is accentColor: 0xFF3898FF,
		Int is handleFillColor: 0xFFFFFFFF,
		Int is handleRadius: 4
	){
		if { w <= 0 || h <= 0 } then { return; }
		local Int is x0: ox + x;
		local Int is y0: oy + y;
		local Int is x2: x0 + w;
		local Int is y2: y0 + h;
		local Int is xm: x0 + w / 2;
		local Int is ym: y0 + h / 2;
		ctx:strokeRect(x: x0, y: y0, w: w, h: h, color: accentColor, thickness: 1);
		CanvasOverlay:paintHandle(ctx: ctx, hx: x0, hy: y0, accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius);
		CanvasOverlay:paintHandle(ctx: ctx, hx: xm, hy: y0, accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius);
		CanvasOverlay:paintHandle(ctx: ctx, hx: x2, hy: y0, accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius);
		CanvasOverlay:paintHandle(ctx: ctx, hx: x2, hy: ym, accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius);
		CanvasOverlay:paintHandle(ctx: ctx, hx: x2, hy: y2, accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius);
		CanvasOverlay:paintHandle(ctx: ctx, hx: xm, hy: y2, accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius);
		CanvasOverlay:paintHandle(ctx: ctx, hx: x0, hy: y2, accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius);
		CanvasOverlay:paintHandle(ctx: ctx, hx: x0, hy: ym, accentColor: accentColor, fillColor: handleFillColor, radius: handleRadius);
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
}
