#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface driving the `Docs` dockable panel and main-area documentation tab.

## Feature coordinator interface for indexing, searching, and navigating project documentation.
Interface is IDocsCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode]
	];

	## `true` while background documentation indexing is running.
	Function of BoolEmitter is indexing();

	## Summary status text (e.g. `"128 files · 14 packages"`).
	Function of TextEmitter is statusText();

	## Increments whenever [treeRoots] are rebuilt.
	Function of IntEmitter is treeRevision();

	## Current documentation hierarchy tree roots.
	Function of Array of TreeNode is treeRoots();

	## Current search query string.
	Function of TextEmitter is searchQuery();

	## `true` when [searchQuery] is non-empty.
	Function of BoolEmitter is hasSearchQuery();

	## Search result rows (`['Kind', 'Title', 'Location']`).
	Function of ListEmitter of Array of String is searchRows();

	## Title of the currently displayed documentation page.
	Function of TextEmitter is activeDocTitle();

	## Rendered Markdown body of the active documentation page.
	Function of TextEmitter is activeDocMarkdown();

	## `true` when Back navigation is available.
	Function of BoolEmitter is canBack();

	## `true` when Forward navigation is available.
	Function of BoolEmitter is canForward();

	## Triggers a fresh background documentation index of the active project.
	Function is refreshIndex();

	## Updates the search query and refreshes [searchRows].
	Function is setSearchQuery(String is query);

	## Opens the documentation target represented by tree [node].
	Function is openTreeNode(TreeNode is node);

	## Opens the search hit at row [index].
	Function is openSearchHitAt(Int is index);

	## Navigates back in documentation history.
	Function is goBack();

	## Navigates forward in documentation history.
	Function is goForward();

	## Navigates to a link [target] clicked inside [MarkdownView].
	Function is followLink(String is target);

	## Returns `true` when [target] can be resolved within the project index.
	Function of Boolean is canResolveLink(String is target);
}
