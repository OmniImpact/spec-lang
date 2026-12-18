#! Package specifide:view:tools
#! Dockable `Project Explorer` [SuitView] with Expand All / Collapse All bar and lazy file [TreeView].

## Pure declarative CIMV [SuitView] rendering the active project's lazy file tree.
Class of SuitView is ProjectExplorerView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'scrap', [Bar, IconButton]],
		['base', 'suit', 'layout', [Align, Column, Node]],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', TreeView],
		['specifide', 'coordinator', 'interfaces', IProjectExplorerCoordinator],
		['specifide', 'util', IdeIcons]
	];

	IProjectExplorerCoordinator is explorerCoord;
	local SignalBag is bag: ();
	local TreeView is tree: ();

	## Initializes [ProjectExplorerView] with hoisted [explorerCoord].
	replace Function is init(IProjectExplorerCoordinator is explorerCoord){
		:explorerCoord: explorerCoord;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	replace Function of Node is onCreate(){
		tree: TreeView(
			roots: explorerCoord:rootNodes(),
			onToggle: explorerCoord:onNodeToggled
		);

		bag:track(
			slot: 'projTreeRev',
			emitter: explorerCoord:revision(),
			collector: explorerCoord:revision():collect(onEmit: local Function(Int is _rev){
				tree:setRoots(roots: explorerCoord:rootNodes());
			})
		);

		local Bar is actionBar: (
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				IconButton(
					svg: IdeIcons:shared:expandAllSvg,
					tooltip: 'Expand All',
					onClick: explorerCoord:expandAll
				) as Node,
				IconButton(
					svg: IdeIcons:shared:collapseAllSvg,
					tooltip: 'Collapse All',
					onClick: explorerCoord:collapseAll
				) as Node
			])
		);

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([
				actionBar as Node,
				tree as Node
			])
		) as Node;
	}
}
