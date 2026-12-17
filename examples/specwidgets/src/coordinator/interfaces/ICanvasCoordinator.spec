#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the center interactive widget canvas and zoom controls.

## Capability contract for the interactive canvas and zoom bar.
Interface is ICanvasCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [IntEmitter, TextEmitter]],
		['specwidgets', 'model', [WidgetDoc, WidgetNavKey]]
	];

	## Increments whenever canvas contents, selection, or zoom change.
	Function of IntEmitter is canvasRevision();

	## Monotonically increasing revision for document item/geometry changes.
	Function of Int is docRevision();

	## Formatted zoom percentage label (e.g. `100%`).
	Function of TextEmitter is zoomLabel();

	## Current zoom multiplier (`0.25 .. 4.0`).
	Function of Float is zoomFactor();

	## Current [WidgetDoc] snapshot for rendering.
	Function of WidgetDoc is currentDoc();

	## Current document width in points.
	Function of Int is canvasDocWidthPt();

	## Current document height in points.
	Function of Int is canvasDocHeightPt();

	## Currently selected item index (`-1` when Widget Properties is selected).
	Function of Int is selectedItemIndex();

	## Currently selected placement index on the selected item.
	Function of Int is selectedPlacementIndex();

	## All currently selected item indices (for multi-select on the canvas).
	Function of Array of Int is selectedItemIndices();

	## Increases canvas zoom.
	Function is zoomIn();

	## Decreases canvas zoom.
	Function is zoomOut();

	## Selects or starts dragging/resizing at widget-local coordinates ([wx], [wy]).
	Function is beginCanvasDrag(Float is wx, Float is wy, Float is handleTolPt, Boolean is shiftHeld: false);

	## Continues an active canvas move or resize drag at ([wx], [wy]).
	Function is dragCanvasTo(Float is wx, Float is wy);

	## Ends any active canvas drag.
	Function is endCanvasDrag();

	## Nudges the selected item placement by ([dirX], [dirY]) grid/pt steps.
	Function is nudgeSelected(Float is dirX, Float is dirY);

	## Handles directional navigation key events from the `CanvasView` overlay.
	Function of Boolean is onKeyInput(WidgetNavKey is key, Boolean is pressed);

	## Handles scroll wheel events from `CanvasView` (zoom modifier + wheel zoom).
	Function of Boolean is onScrollInput(Int is axis, Int is delta, Boolean is zoomModHeld);
}
