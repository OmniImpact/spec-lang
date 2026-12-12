#! Package specdraw:model
#! Pure geometric shape entity stored on a [DrawLayer].

## A vector primitive ([ShapeKind]) with bounding box and fill/stroke styling.
Class is DrawShape{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['specdraw', 'model', ShapeKind]
	];

	Int is id: 0;
	ShapeKind is kind: ShapeKind:RECTANGLE;
	Int is x: 0;
	Int is y: 0;
	Int is w: 0;
	Int is h: 0;
	Int is fillColor: 0xFF4C8BF5;
	Int is strokeColor: 0xFF1B3A70;
	Int is strokeWidth: 2;

	## Returns `true` if document point ([px], [py]) hits this shape's geometry.
	Function of Boolean is containsPoint(Int is px, Int is py){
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

	## Translates this shape by ([dx], [dy]).
	Function is moveBy(Int is dx, Int is dy){
		x: x + dx;
		y: y + dy;
	}
}
