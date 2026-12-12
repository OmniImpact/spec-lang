#! Package specdraw:view
#! Pure CIMV Layers panel displaying document layers and shapes in a [TreeView].

## Declarative Layers tree panel hoisted onto [ILayersCoordinator].
Class is LayersView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Column, Node, Padding]],
		['base', 'stitch', [Label, Panel]],
		['base', 'wardrobe', [TreeNode, TreeView]],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'coordinator', 'interfaces', ILayersCoordinator]
	];

	## Builds the Layers tree panel bound to [coord] and tracked by [bag].
	Function of Node is build(ILayersCoordinator is coord, SignalBag is bag){
		local TreeView is tree: (
			roots: coord:layerTreeRoots(),
			showBorder: false,
			showBackground: false,
			onSelect: local Function(TreeNode is node){
				coord:selectTreeNode(id: node:id);
			}
		);
		tree:selectById(id: coord:selectedTreeNodeId());
		bag:track(slot: 'layersRev', emitter: coord:layersRevision(), collector: coord:layersRevision():collect(
			onEmit: local Function(Int is _rev){
				tree:setRoots(roots: coord:layerTreeRoots());
				tree:selectById(id: coord:selectedTreeNodeId());
			}
		));

		return Panel(
			paddingPt: 8.0,
			child: Padding(
				all: 4.0,
				child: Column(
					gapPt: 6.0,
					flexFlags: Array([false, true]),
					children: Array([
						Label(text: SpecDrawStrings:PANEL_LAYERS, bold: true),
						tree as Node
					])
				)
			)
		);
	}
}
