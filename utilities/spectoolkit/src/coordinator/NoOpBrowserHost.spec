#! Package spectoolkit:coordinator
#! No-op default [IBrowserHost] implementation used before a view binds or in headless tests.

Class of IBrowserHost is NoOpBrowserHost{
	replace [String] is namespace: ['spectoolkit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode],
		['spectoolkit', 'coordinator', 'interfaces', IBrowserHost],
		['spectoolkit', 'model', [DocTabState, SearchHit]]
	];

	replace Function is onTreeUpdated(Array of TreeNode is _roots){}
	replace Function is onSearchUpdated(Array of SearchHit is _hits, Boolean is _hasQuery){}
	replace Function is onRecentUpdated(Array of String is _dirs){}
	replace Function is onScrollToAnchor(String is _anchor){}
	replace Function is onTabsChanged(Array of DocTabState is _tabs, Int is _selectIdx){}
	replace Function is onTabTitleChanged(Int is _tabIdx, String is _title){}
	replace Function is onTabScrollToAnchor(Int is _tabIdx, String is _anchor){}
	replace Function is onRedraw(){}
	replace Function is onShutdown(){}
}
