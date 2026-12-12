#! Package specdraw:coordinator:interfaces
#! Capability contract for the interactive SpecDraw canvas and overlay.

## Interface driving [DrawCanvasScrap] (background, layers, and selection/draw overlay).
Interface is ICanvasCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', IntEmitter],
		['specdraw', 'model', [DrawDoc, DrawShape]]
	];

	## Emits whenever canvas geometry, layers, or overlay state changes.
	Function of IntEmitter is canvasRevision();

	## Returns `true` if a drawing document is currently open.
	Function of Boolean is hasActiveDoc();

	## Returns the currently active [DrawDoc].
	Function of DrawDoc is currentDoc();

	## Returns the currently selected shape ID, or `-1` if none.
	Function of Int is selectedShapeId();

	## Returns `true` if a rubber-band draft shape is currently being drawn.
	Function of Boolean is hasDraftShape();

	## Returns the active rubber-band draft [DrawShape].
	Function of DrawShape is draftShape();

	## Handles pointer-down in document pixel coordinates ([docX], [docY]).
	Function is onPointerDown(Int is docX, Int is docY);

	## Handles pointer-move in document pixel coordinates ([docX], [docY]).
	Function is onPointerMove(Int is docX, Int is docY);

	## Handles pointer-up in document pixel coordinates ([docX], [docY]).
	Function is onPointerUp(Int is docX, Int is docY);

	## Deletes the currently selected shape, if any.
	Function is deleteSelected();
}
