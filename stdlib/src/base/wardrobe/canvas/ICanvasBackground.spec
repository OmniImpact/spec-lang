#! Package base:wardrobe:canvas
#! Contract for rendering the canvas document background surface.

## Renders the background surface of a [CanvasView] document.
Interface is ICanvasBackground{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext]
	];

	## Paints the document background at ([ox], [oy]) with size ([width], [height]).
	Function is paint(DrawContext is ctx, Int is ox, Int is oy, Int is width, Int is height);
}
