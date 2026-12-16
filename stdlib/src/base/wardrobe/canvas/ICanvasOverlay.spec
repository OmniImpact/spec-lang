#! Package base:wardrobe:canvas
#! Contract for an interactive overlay rendered on top of canvas layers.

## Interactive overlay receiving pointer/key events and painting above [ICanvasLayer]s.
Interface is ICanvasOverlay{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext]
	];

	## Paints overlay primitives above all layers in screen space, anchored at ([ox], [oy]) with [zoom].
	Function is paint(DrawContext is ctx, Int is ox, Int is oy, Int is width, Int is height, Float is zoom);

	## Handles pointer-down in document coordinates ([docX], [docY]); returns `true` if consumed.
	Function of Boolean is onPointerDown(Int is docX, Int is docY);

	## Handles pointer-move in document coordinates ([docX], [docY]); returns `true` if consumed.
	Function of Boolean is onPointerMove(Int is docX, Int is docY);

	## Handles pointer-up in document coordinates ([docX], [docY]); returns `true` if consumed.
	Function of Boolean is onPointerUp(Int is docX, Int is docY);

	## Handles key events when the canvas has focus; returns `true` if consumed.
	Function of Boolean is onKey(Int is key, Boolean is pressed, Int is mods);

	## Handles text codepoint input when the canvas has focus; returns `true` if consumed.
	Function of Boolean is onText(Int is codepoint, Int is mods);
}
