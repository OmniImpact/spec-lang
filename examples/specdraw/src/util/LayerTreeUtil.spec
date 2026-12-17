#! Package specdraw:util
#! Maps pure [LayerTreeItem] descriptors to [TreeNode] widgets at the view boundary.

## View-boundary adapter converting [LayerTreeItem] hierarchies into [TreeNode] trees.
Class is LayerTreeUtil{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode],
		['specdraw', 'model', LayerTreeItem]
	];

	## Converts a list of [LayerTreeItem] roots into [TreeNode] instances.
	held Function of Array of TreeNode is toTreeNodes(Array of LayerTreeItem is items){
		local Array of TreeNode is out: Array();
		local Int is i: 0;
		while { i < items:length() } {
			out:add(item: LayerTreeUtil:toTreeNode(item: items:get(index: i)));
			i: i + 1;
		}
		return out;
	}

	## Converts a single [LayerTreeItem] and its children into a [TreeNode].
	held Function of TreeNode is toTreeNode(LayerTreeItem is item){
		return TreeNode(
			id: item:id,
			label: item:label,
			expandable: item:expandable,
			expanded: item:expanded,
			loaded: item:loaded,
			iconSvg: item:iconSvg,
			hasToggle: item:hasToggle,
			toggled: item:toggled,
			canDropInto: item:canDropInto,
			children: LayerTreeUtil:toTreeNodes(items: item:children)
		);
	}
}
