#! Package base:chart
#! Contract for composable, toggleable, reactive layers inside a [Chart].

## Single visual layer (grid, graph, annotation, legend) drawn onto a [Chart].
Interface is IChartLayer{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', ChartViewport],
		['base', 'fabric', DrawContext],
		['base', 'suit', Theme]
	];

	## Returns the layer identifier (used for lookup/toggling).
	Function of String is layerName();

	## Returns `true` when this layer should be painted.
	Function of Boolean is isVisible();

	## Shows or hides this layer.
	Function is setVisible(Boolean is next);

	## Registers the owning [Chart]'s invalidation callback for reactive emitter updates.
	Function is bindDirty(Function() is onDirty);

	## Disconnects any reactive subscriptions held by this layer.
	Function is dispose();

	## Paints this layer onto [ctx] using [vp] geometry and [theme] colors.
	Function is draw(DrawContext is ctx, ChartViewport is vp, Theme is theme);

	## Returns optional tooltip text for hover position [relX] relative to the plot, or `''`.
	Function of String is hoverText(Int is relX, ChartViewport is vp);

	## Advances any layer-local animation to [nowMs], returning `true` while still animating.
	Function of Boolean is stepAnimation(Int is nowMs);
}
