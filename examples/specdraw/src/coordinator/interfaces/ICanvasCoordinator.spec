#! Package specdraw:coordinator:interfaces
#! Capability contract for the interactive SpecDraw canvas and overlay.

## Interface driving [DrawCanvasScrap] (background, layers, and selection/draw overlay).
Interface is ICanvasCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', IntEmitter],
		['base', 'fiber', RenderQuality],
		['base', 'media', MediaImageCache],
		['specdraw', 'model', [CanvasKey, DrawDoc, DrawShape, DrawTool]]
	];

	## Emits whenever canvas geometry, layers, or overlay state changes.
	Function of IntEmitter is canvasRevision();

	## Returns a monotonically increasing revision for document layer/shape geometry changes (excluding pan/overlay).
	Function of Int is docRevision();

	## Returns `true` if a drawing document is currently open.
	Function of Boolean is hasActiveDoc();

	## Returns the active canvas [RenderQuality].
	Function of RenderQuality is renderQuality();

	## Returns the currently active [DrawDoc].
	Function of DrawDoc is currentDoc();

	## Returns the active document width in pixels (or default when no doc is open).
	Function of Int is docWidth();

	## Returns the active document height in pixels (or default when no doc is open).
	Function of Int is docHeight();

	## Returns the active document background ARGB color (or default when no doc is open).
	Function of Int is docBackgroundColor();

	## Acquires the document render lock when [CanvasView:stablePainting] is enabled.
	Function is lockDoc();

	## Releases the document render lock acquired via [lockDoc].
	Function is unlockDoc();

	## Returns the current canvas zoom factor (`1.0` = 100%).
	Function of Float is zoomFactor();

	## Updates the available canvas viewport size in pixels.
	Function is setViewportSize(Int is width, Int is height);

	## Returns the horizontal pan offset in screen pixels.
	Function of Int is panX();

	## Returns the vertical pan offset in screen pixels.
	Function of Int is panY();

	## Handles a screen-space pan drag delta; returns `true` if panning consumed the drag.
	Function of Boolean is onPanDelta(Int is dx, Int is dy);

	## Handles Ctrl+scroll zoom input with raw axis [delta].
	Function is onCtrlScroll(Int is delta);

	## Handles scroll wheel input from the canvas view.
	Function of Boolean is onScrollInput(Int is axis, Int is delta, Boolean is ctrlHeld);

	## Handles keyboard shortcut input from the canvas overlay.
	Function of Boolean is onKeyInput(CanvasKey is key, Boolean is pressed, Boolean is ctrlHeld, Boolean is shiftHeld);

	## Handles text codepoint input from the canvas overlay.
	Function of Boolean is onTextInput(Int is codepoint, Boolean is ctrlHeld, Boolean is altHeld);

	## Returns `true` when inline text editing is active on the canvas.
	Function of Boolean is isEditingText();

	## Returns the ID of the text shape currently being edited inline, or `-1`.
	Function of Int is editingTextShapeId();

	## Returns the byte offset of the inline text caret.
	Function of Int is editingCaretPos();

	## Handles touchpad/touchscreen pinch gesture ([phase]: 0=begin, 1=update, 2=end).
	Function of Boolean is onPinch(Int is phase, Int is scalePermille, Int is dx, Int is dy);

	## Handles an OS file drop onto the canvas at document coordinates ([docX], [docY]).
	Function of Boolean is onFileDrop(String is path, Int is docX, Int is docY);

	## Returns the shared raster image cache for painting `ShapeKind:IMAGE` shapes.
	Function of MediaImageCache is imageCache();

	## Returns the currently active [DrawTool].
	Function of DrawTool is activeTool();

	## Returns the currently selected shape ID, or `-1` if none.
	Function of Int is selectedShapeId();

	## Returns `true` if [shapeId] is in the current selection.
	Function of Boolean is isShapeSelected(Int is shapeId);

	## Returns `[x, y, w, h]` of the combined selection bounds, or empty if nothing is selected.
	Function of Array of Int is selectedBounds();

	## Returns `true` when the selection overlay is in rotation-handle mode.
	Function of Boolean is isRotateMode();

	## Commits an in-progress polygon or curve node draft, if active.
	Function is finishNodeDraft();

	## Cancels an in-progress polygon or curve node draft, if active.
	Function is cancelNodeDraft();

	## Returns `true` if a rubber-band draft shape is currently being drawn.
	Function of Boolean is hasDraftShape();

	## Returns the active rubber-band draft [DrawShape].
	Function of DrawShape is draftShape();

	## Handles pointer-down in document pixel coordinates ([docX], [docY]), with optional [shift] multi-select.
	Function is onPointerDown(Int is docX, Int is docY, Boolean is shift: false);

	## Handles pointer-move in document pixel coordinates ([docX], [docY]).
	Function is onPointerMove(Int is docX, Int is docY);

	## Handles pointer-up in document pixel coordinates ([docX], [docY]).
	Function is onPointerUp(Int is docX, Int is docY);

	## Deletes the currently selected shape(s), if any.
	Function is deleteSelected();

	## Undoes the last document edit, if available.
	Function is undo();

	## Redoes the last undone document edit, if available.
	Function is redo();
}
