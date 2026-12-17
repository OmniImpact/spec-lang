#! Package specdraw:view
#! Pure CIMV Layers panel displaying document layers and shapes in a [TreeView].

## Declarative Layers tree panel hoisted onto [ILayersCoordinator].
Class is LayersView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Column, Node, Padding, Row]],
		['base', 'scrap', IconButton],
		['base', 'wardrobe', [TreeNode, TreeView]],
		['specdraw', 'util', [LayerTreeUtil, SpecDrawIcons]],
		['specdraw', 'coordinator', 'interfaces', ILayersCoordinator]
	];

	## Builds the Layers tree panel bound to [coord] and tracked by [bag].
	Function of Node is build(ILayersCoordinator is coord, SignalBag is bag){
		local TreeView is tree: (
			roots: LayerTreeUtil:toTreeNodes(items: coord:layerTreeRoots()),
			eyeOnIconSvg: SpecDrawIcons:EYE_OPEN,
			eyeOffIconSvg: SpecDrawIcons:EYE_CLOSED,
			reorderable: true,
			showBorder: false,
			showBackground: false,
			onSelect: local Function(TreeNode is node){ coord:selectTreeNode(id: node:id); },
			onToggle: local Function(TreeNode is node){ coord:toggleTreeNodeExpanded(id: node:id, expanded: node:expanded); },
			onAction: local Function(TreeNode is node){ coord:toggleNodeVisibility(id: node:id); },
			onReorder: local Function(TreeNode is src, TreeNode is dst, Int is zone){
				coord:reorderTreeNode(srcId: src:id, dstId: dst:id, zone: zone);
			}
		);
		tree:selectById(id: coord:selectedTreeNodeId());
		bag:track(slot: 'layersRev', emitter: coord:layersRevision(), collector: coord:layersRevision():collect(
			onEmit: local Function(Int is _rev){
				tree:setRoots(roots: LayerTreeUtil:toTreeNodes(items: coord:layerTreeRoots()));
				tree:selectById(id: coord:selectedTreeNodeId());
			}
		));

		local Node is toolbar: Row(
			gapPt: 3.0,
			children: Array([
				IconButton(svg: SpecDrawIcons:LAYER_ADD, tooltip: 'Add Layer', onClick: coord:addLayer) as Node,
				IconButton(svg: SpecDrawIcons:GROUP_ADD, tooltip: 'Add Layer Group', onClick: coord:addLayerGroup) as Node,
				IconButton(svg: SpecDrawIcons:DUPLICATE, tooltip: 'Duplicate', onClick: coord:duplicateSelectedLayerItem) as Node,
				IconButton(svg: SpecDrawIcons:MOVE_UP, tooltip: 'Move Up', onClick: coord:moveSelectedLayerItemUp) as Node,
				IconButton(svg: SpecDrawIcons:MOVE_DOWN, tooltip: 'Move Down', onClick: coord:moveSelectedLayerItemDown) as Node,
				IconButton(svg: SpecDrawIcons:EYE_OPEN, tooltip: 'Toggle Visibility', onClick: coord:toggleSelectedVisibility) as Node,
				IconButton(svg: SpecDrawIcons:TRASH, tooltip: 'Delete Layer / Shape', onClick: coord:deleteSelectedLayerItem) as Node
			])
		);

		return Padding(
			all: 8.0,
			child: Column(
				gapPt: 6.0,
				flexFlags: Array([false, true]),
				children: Array([
					toolbar,
					tree as Node
				])
			)
		);
	}
}
