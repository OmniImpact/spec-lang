#! Package base:wardrobe:canvas
#! Default solid-fill [ICanvasBackground] with optional border.

## Solid background surface renderer for [CanvasView].
Class of ICanvasBackground is CanvasBackground{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'wardrobe', 'canvas', ICanvasBackground]
	];

	Int is fillColor: 0xFFFFFFFF;
	Int is borderColor: 0xFF3E3E46;
	Int is borderThickness: 1;

	replace Function is paint(DrawContext is ctx, Int is ox, Int is oy, Int is width, Int is height){
		if { width <= 0 || height <= 0 } then { return; }
		ctx:fillRect(x: ox, y: oy, w: width, h: height, color: fillColor);
		if { borderThickness > 0 } then {
			ctx:strokeRect(x: ox, y: oy, w: width, h: height, color: borderColor, thickness: borderThickness);
		}
	}
}
