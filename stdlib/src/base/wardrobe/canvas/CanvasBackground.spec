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
		local Int is alpha: (fillColor >> 24) & 255;
		if { alpha < 255 } then {
			paintCheckerboard(ctx: ctx, ox: ox, oy: oy, width: width, height: height);
		}
		if { alpha > 0 } then {
			ctx:fillRect(x: ox, y: oy, w: width, h: height, color: fillColor);
		}
		if { borderThickness > 0 } then {
			ctx:strokeRect(x: ox, y: oy, w: width, h: height, color: borderColor, thickness: borderThickness);
		}
	}

	local Function is paintCheckerboard(DrawContext is ctx, Int is ox, Int is oy, Int is width, Int is height){
		local Int is cell: 12;
		ctx:fillRect(x: ox, y: oy, w: width, h: height, color: 0xFFE6E6E6);
		local Int is y: 0;
		local Int is row: 0;
		while { y < height } {
			local Int is ch: if({ y + cell <= height }, { cell }, { height - y });
			local Int is x: if({ (row & 1) == 1 }, { cell }, { 0 });
			while { x < width } {
				local Int is cw: if({ x + cell <= width }, { cell }, { width - x });
				ctx:fillRect(x: ox + x, y: oy + y, w: cw, h: ch, color: 0xFFC8C8C8);
				x: x + cell * 2;
			}
			y: y + cell;
			row: row + 1;
		}
	}
}
