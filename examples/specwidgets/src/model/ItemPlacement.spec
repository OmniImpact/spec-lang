#! Package specwidgets:model
#! Single (x, y) placement instance for a [WidgetItem].

## Represents one canvas placement coordinate in points for a [WidgetItem].
Class is ItemPlacement{
	replace [String] is namespace: ['specwidgets', 'model'];

	Float is x: 0.0;
	Float is y: 0.0;
	Boolean is hasEnd: false;
	Float is endX: 160.0;
	Float is endY: 150.0;

	## Returns an independent copy of this placement.
	Function of ItemPlacement is clone(){
		return ItemPlacement(x: x, y: y, hasEnd: hasEnd, endX: endX, endY: endY);
	}
}
