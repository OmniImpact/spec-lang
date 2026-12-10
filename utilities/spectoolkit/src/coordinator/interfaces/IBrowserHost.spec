#! Package spectoolkit:coordinator:interfaces
#! Interface contract implemented by the browser view to handle imperative host callbacks from [BrowserCoordinator].

Interface is IBrowserHost{
	replace [String] is namespace: ['spectoolkit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode],
		['spectoolkit', 'model', [DocTabState, SearchHit]]
	];

	## Updates the sidebar project tree with [roots].
	Function is onTreeUpdated(Array of TreeNode is roots);

	## Updates the sidebar search result cards with [hits] and [hasQuery].
	Function is onSearchUpdated(Array of SearchHit is hits, Boolean is hasQuery);

	## Updates recent-project menus and welcome screen entries with [dirs].
	Function is onRecentUpdated(Array of String is dirs);

	## Scrolls the active single-page view to [anchor].
	Function is onScrollToAnchor(String is anchor);

	## Synchronizes the tab strip and page cache with [tabs] and [selectIdx].
	Function is onTabsChanged(Array of DocTabState is tabs, Int is selectIdx);

	## Updates the title of the tab at [tabIdx] to [title].
	Function is onTabTitleChanged(Int is tabIdx, String is title);

	## Scrolls the tab at [tabIdx] to [anchor].
	Function is onTabScrollToAnchor(Int is tabIdx, String is anchor);

	## Requests a UI redraw from the host window.
	Function is onRedraw();

	## Signals background worker threads to exit on shutdown.
	Function is onShutdown();
}
