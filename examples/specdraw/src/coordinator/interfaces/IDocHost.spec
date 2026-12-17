#! Package specdraw:coordinator:interfaces
#! Internal host contract shared between [SpecDrawCoordinator] and its sub-coordinators.

## Narrow document/selection host port used by [LayersCoordinator] and [PropertiesCoordinator].
Interface is IDocHost{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specdraw', 'model', DrawDoc]
	];

	## Returns `true` if a document tab is currently open.
	Function of Boolean is hasActiveDoc();

	## Returns the active [DrawDoc].
	Function of DrawDoc is currentDoc();

	## Returns the IDs of all currently selected shapes.
	Function of Array of Int is selectedShapeIds();

	## Returns the primary selected shape ID, or `-1`.
	Function of Int is primarySelectedShapeId();

	## Returns `true` when page properties are explicitly focused.
	Function of Boolean is isPagePropSelected();

	## Sets whether page properties are focused.
	Function is setPagePropSelected(Boolean is selected);

	## Selects a single shape by [id].
	Function is setSingleSelection(Int is id);

	## Clears all shape selections.
	Function is clearSelection();

	## Acquires the document render mutex.
	Function is lockDoc();

	## Releases the document render mutex.
	Function is unlockDoc();

	## Captures a JSON undo snapshot of the active document.
	Function of String is captureUndoSnapshot();

	## Pushes [snap] onto the undo stack and clears redo.
	Function is pushUndoSnapshot(String is snap);

	## Updates the status bar text.
	Function is emitStatus(String is text);

	## Notifies the root coordinator that document structure or properties changed.
	Function is syncAllEmitters();

	## Notifies the root coordinator that only canvas visuals changed.
	Function is bumpCanvasRevision();
}

## Headless no-op [IDocHost] used to break host retain cycles on teardown.
Class of IDocHost is NoOpDocHost{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	replace Function of Boolean is hasActiveDoc(){ return false; }
	replace Function of DrawDoc is currentDoc(){ return DrawDoc(); }
	replace Function of Array of Int is selectedShapeIds(){ return Array(); }
	replace Function of Int is primarySelectedShapeId(){ return -1; }
	replace Function of Boolean is isPagePropSelected(){ return false; }
	replace Function is setPagePropSelected(Boolean is _selected){}
	replace Function is setSingleSelection(Int is _id){}
	replace Function is clearSelection(){}
	replace Function is lockDoc(){}
	replace Function is unlockDoc(){}
	replace Function of String is captureUndoSnapshot(){ return ''; }
	replace Function is pushUndoSnapshot(String is _snap){}
	replace Function is emitStatus(String is _text){}
	replace Function is syncAllEmitters(){}
	replace Function is bumpCanvasRevision(){}
}
