#! Package base:wardrobe:canvas
#! Contract for a drawable layer inside [CanvasView].

## A renderable layer within a [CanvasView] document.
Interface is ICanvasLayer{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext]
	];

	## Returns `true` when this layer should be painted.
	Function of Boolean is isVisible();

	## Paints this layer's contents in document space rooted at ([ox], [oy]).
	Function is paint(DrawContext is ctx, Int is ox, Int is oy, Int is width, Int is height);
}
