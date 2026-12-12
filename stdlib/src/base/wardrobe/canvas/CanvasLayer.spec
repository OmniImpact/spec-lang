#! Package base:wardrobe:canvas
#! Callback-backed default [ICanvasLayer] implementation.

## Default [ICanvasLayer] delegating painting to an [onPaint] callback.
Class of ICanvasLayer is CanvasLayer{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'wardrobe', 'canvas', ICanvasLayer]
	];

	String is name: 'Layer';
	Boolean is visible: true;
	Function is onPaint: local Function(DrawContext is _ctx, Int is _ox, Int is _oy, Int is _w, Int is _h){};

	replace Function of Boolean is isVisible(){
		return visible;
	}

	replace Function is paint(DrawContext is ctx, Int is ox, Int is oy, Int is width, Int is height){
		if { !visible } then { return; }
		local Function(DrawContext, Int, Int, Int, Int) is cb: onPaint;
		cb(ctx, ox, oy, width, height);
	}
}
