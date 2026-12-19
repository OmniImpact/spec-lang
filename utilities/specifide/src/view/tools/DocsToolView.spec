#! Package specifide:view:tools
#! Dockable `Docs` tool panel with search box, compact hit table, and project docs tree.

## Pure declarative CIMV [SuitView] browsing and searching project documentation.
Class of SuitView is DocsToolView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'scrap', [Bar, IconButton]],
		['base', 'stitch', [Label, SuitView, TextInput]],
		['base', 'suit', 'layout', [Align, Column, Node, Row]],
		['base', 'wardrobe', [TableView, TreeNode, TreeView]],
		['specifide', 'coordinator', 'interfaces', IDocsCoordinator],
		['specifide', 'util', IdeIcons]
	];

	IDocsCoordinator is docsCoord;
	local SignalBag is bag: ();
	local TreeView is docTree: ();

	## Initializes [DocsToolView] with hoisted [docsCoord].
	replace Function is init(IDocsCoordinator is docsCoord){
		:docsCoord: docsCoord;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	replace Function of Node is onCreate(){
		local Node is searchBar: Bar(
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				Row(
					gapPt: 4.0,
					crossAlign: Align:CENTER,
					flexFlags: Array([true, false]),
					children: Array([
						TextInput(
							text: docsCoord:searchQuery(),
							placeholder: 'Search docs...',
							clearable: true,
							onChange: docsCoord:setSearchQuery
						) as Node,
						IconButton(
							svg: IdeIcons:shared:refreshSvg,
							tooltip: 'Re-index documentation',
							onClick: docsCoord:refreshIndex
						) as Node
					])
				) as Node
			])
		) as Node;

		local Node is resultsPane: Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			visible: docsCoord:hasSearchQuery(),
			children: Array([
				TableView(
					columns: Array(['Kind', 'Title', 'Location']),
					colWidthsPt: Array([56.0, 120.0, 100.0]),
					rowsEmitter: docsCoord:searchRows(),
					sortable: false,
					flexCol: 1,
					emptyText: 'No matching documentation entries.',
					minWidthPt: 160.0,
					onSelect: docsCoord:openSearchHitAt
				) as Node
			])
		) as Node;

		docTree: TreeView(
			roots: docsCoord:treeRoots(),
			showBorder: false,
			showBackground: false,
			onSelect: local Function(TreeNode is node){
				docsCoord:openTreeNode(node: node);
			}
		);
		bag:track(
			slot: 'docTreeRev',
			emitter: docsCoord:treeRevision(),
			collector: docsCoord:treeRevision():collect(onEmit: local Function(Int is _rev){
				docTree:setRoots(roots: docsCoord:treeRoots());
				docTree:invalidate();
			})
		);

		local Node is statusFooter: Bar(
			drawTopBorder: true,
			drawBottomBorder: false,
			leftWidgets: Array([
				Label(text: docsCoord:statusText(), muted: true) as Node
			])
		) as Node;

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, false, true, false]),
			children: Array([
				searchBar,
				resultsPane,
				docTree as Node,
				statusFooter
			])
		) as Node;
	}
}
