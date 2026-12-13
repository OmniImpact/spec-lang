#! Package specdraw:view
#! Pure CIMV Layers panel displaying document layers and shapes in a [TreeView].

## Declarative Layers tree panel hoisted onto [ILayersCoordinator].
Class is LayersView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Column, Node, Padding, Row]],
		['base', 'stitch', [Label, Panel]],
		['base', 'wardrobe', [TreeNode, TreeView]],
		['specdraw', 'util', [SpecDrawIcons, SpecDrawStrings]],
		['specdraw', 'view', SvgIconButton],
		['specdraw', 'coordinator', 'interfaces', ILayersCoordinator]
	];

	## Builds the Layers tree panel bound to [coord] and tracked by [bag].
	Function of Node is build(ILayersCoordinator is coord, SignalBag is bag){
		local TreeView is tree: (
			roots: coord:layerTreeRoots(),
			eyeOnIconSvg: SpecDrawIcons:EYE_OPEN,
			eyeOffIconSvg: SpecDrawIcons:EYE_CLOSED,
			reorderable: true,
			showBorder: false,
			showBackground: false,
			onSelect: local Function(TreeNode is node){
				coord:selectTreeNode(id: node:id);
			},
			onToggle: local Function(TreeNode is node){
				coord:toggleTreeNodeExpanded(id: node:id, expanded: node:expanded);
			},
			onAction: local Function(TreeNode is node){
				coord:toggleNodeVisibility(id: node:id);
			},
			onReorder: local Function(TreeNode is src, TreeNode is dst, Int is zone){
				coord:reorderTreeNode(srcId: src:id, dstId: dst:id, zone: zone);
			}
		);
		tree:selectById(id: coord:selectedTreeNodeId());
		bag:track(slot: 'layersRev', emitter: coord:layersRevision(), collector: coord:layersRevision():collect(
			onEmit: local Function(Int is _rev){
				tree:setRoots(roots: coord:layerTreeRoots());
				tree:selectById(id: coord:selectedTreeNodeId());
			}
		));

		local Node is toolbar: Row(
			gapPt: 3.0,
			children: Array([
				SvgIconButton(svg: SpecDrawIcons:LAYER_ADD, tooltip: 'Add Layer', onClick: coord:addLayer) as Node,
				SvgIconButton(svg: SpecDrawIcons:GROUP_ADD, tooltip: 'Add Layer Group', onClick: coord:addLayerGroup) as Node,
				SvgIconButton(svg: SpecDrawIcons:DUPLICATE, tooltip: 'Duplicate', onClick: coord:duplicateSelectedLayerItem) as Node,
				SvgIconButton(svg: SpecDrawIcons:MOVE_UP, tooltip: 'Move Up', onClick: coord:moveSelectedLayerItemUp) as Node,
				SvgIconButton(svg: SpecDrawIcons:MOVE_DOWN, tooltip: 'Move Down', onClick: coord:moveSelectedLayerItemDown) as Node,
				SvgIconButton(svg: SpecDrawIcons:EYE_OPEN, tooltip: 'Toggle Visibility', onClick: coord:toggleSelectedVisibility) as Node,
				SvgIconButton(svg: SpecDrawIcons:TRASH, tooltip: 'Delete Layer / Shape', onClick: coord:deleteSelectedLayerItem) as Node
			])
		);

		return Panel(
			paddingPt: 8.0,
			child: Padding(
				all: 4.0,
				child: Column(
					gapPt: 6.0,
					flexFlags: Array([false, false, true]),
					children: Array([
						Label(text: SpecDrawStrings:PANEL_LAYERS, bold: true),
						toolbar,
						tree as Node
					])
				)
			)
		);
	}
}
