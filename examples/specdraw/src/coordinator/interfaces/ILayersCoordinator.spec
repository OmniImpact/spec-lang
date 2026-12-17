#! Package specdraw:coordinator:interfaces
#! Capability contract for the SpecDraw Layers tree panel.

## Interface driving [LayersView] to display layers and shapes as a selectable tree.
Interface is ILayersCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', IntEmitter],
		['specdraw', 'model', LayerTreeItem]
	];

	## Revision emitter incremented whenever layers, shapes, or selection change.
	Function of IntEmitter is layersRevision();

	## Builds the current layer and shape [LayerTreeItem] hierarchy for the active document.
	Function of Array of LayerTreeItem is layerTreeRoots();

	## Returns the tree node ID (`"shape:<id>"`, `"layer:<id>"`, or `""`) currently selected.
	Function of String is selectedTreeNodeId();

	## Selects a layer, group, or shape node identified by [id].
	Function is selectTreeNode(String is id);

	## Updates the expanded/collapsed state of tree node [id].
	Function is toggleTreeNodeExpanded(String is id, Boolean is expanded);

	## Toggles visibility on the layer, group, or shape identified by [id].
	Function is toggleNodeVisibility(String is id);

	## Reorders or reparents [srcId] relative to [dstId] ([zone]: `-1` before, `0` into group, `1` after).
	Function is reorderTreeNode(String is srcId, String is dstId, Int is zone);

	## Adds a new drawing layer.
	Function is addLayer();

	## Adds a new layer group.
	Function is addLayerGroup();

	## Duplicates the selected layer, group, or shape.
	Function is duplicateSelectedLayerItem();

	## Moves the selected layer, group, or shape up in z-order.
	Function is moveSelectedLayerItemUp();

	## Moves the selected layer, group, or shape down in z-order.
	Function is moveSelectedLayerItemDown();

	## Toggles visibility on the currently selected layer, group, or shape.
	Function is toggleSelectedVisibility();

	## Deletes the currently selected layer, group, or shape.
	Function is deleteSelectedLayerItem();
}
