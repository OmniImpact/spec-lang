#! Package specdraw:coordinator:interfaces
#! Capability contract for the SpecDraw Layers tree panel.

## Interface driving [LayersView] to display layers and shapes as a selectable tree.
Interface is ILayersCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', IntEmitter],
		['base', 'wardrobe', TreeNode]
	];

	## Revision emitter incremented whenever layers, shapes, or selection change.
	Function of IntEmitter is layersRevision();

	## Builds the current layer and shape [TreeNode] hierarchy for the active document.
	Function of Array of TreeNode is layerTreeRoots();

	## Returns the tree node ID (`"shape:<id>"`, `"layer:<id>"`, or `""`) currently selected.
	Function of String is selectedTreeNodeId();

	## Selects a layer or shape node identified by [id].
	Function is selectTreeNode(String is id);
}
