#! Package base:suit
#! Standard positioning, measurement, and layout-invalidation contract implemented by [Node] and all Suit widgets.

Interface is ILayoutable{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Constraints, Rect, Size]]
	];

	## Measures this element under [c], returning its desired [Size].
	Function of Size is measure(Constraints is c);

	## Assigns [bounds] and arranges any descendants.
	Function is arrange(Rect is bounds);

	## Marks this element and its ancestors as needing re-measurement.
	Function is markLayoutDirty();

	## Marks layout dirty and notifies the root host invalidation callback.
	Function is invalidate();

	## Returns the last arranged [Rect] bounds in pixels.
	Function of Rect is getBounds();

	## Returns the last measured desired [Size] in pixels.
	Function of Size is getDesiredSize();

	## Sets uniform or per-side inner padding in points and invalidates layout.
	Function is setPaddingPt(Float is all: -1.0, Float is top: 0.0, Float is right: 0.0, Float is bottom: 0.0, Float is left: 0.0);

	## Sets uniform or per-side outer margin in points and invalidates layout.
	Function is setMarginPt(Float is all: -1.0, Float is top: 0.0, Float is right: 0.0, Float is bottom: 0.0, Float is left: 0.0);

	## Sets optional explicit size constraints in points (`0.0` = automatic) and invalidates layout.
	Function is setSizePt(
		Float is width: 0.0,
		Float is height: 0.0,
		Float is minWidth: 0.0,
		Float is minHeight: 0.0,
		Float is maxWidth: 0.0,
		Float is maxHeight: 0.0
	);
}
