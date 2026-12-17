#! Package specmedia:util
#! Maps pure domain [CodecTreeItem] descriptors to UI [TreeNode] widgets.

## Stateless mapper from [CodecTreeItem] domain descriptors to [TreeNode] trees.
Class is MediaTreeMapper{
	replace [String] is namespace: ['specmedia', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode],
		['specmedia', 'model', CodecTreeItem]
	];

	## Converts a single [CodecTreeItem] and its children to a [TreeNode].
	held Function of TreeNode is toTreeNode(CodecTreeItem is item){
		return TreeNode(
			id: item:id,
			label: item:label,
			expanded: item:expanded,
			children: MediaTreeMapper:toTreeNodes(items: item:children)
		);
	}

	## Converts an [Array] of [CodecTreeItem]s to an [Array] of [TreeNode]s.
	held Function of Array of TreeNode is toTreeNodes(Array of CodecTreeItem is items){
		local Array of TreeNode is nodes: Array();
		each items { (CodecTreeItem is item)
			nodes:add(item: MediaTreeMapper:toTreeNode(item: item));
		}
		return nodes;
	}
}
