#! Package specifide:view:tools
#! Dockable `Project Explorer` [SuitView] with icon bar, collapsible filter box, and lazy file [TreeView].

## Pure declarative CIMV [SuitView] rendering the active project's lazy file tree.
Class of SuitView is ProjectExplorerView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'scrap', [Bar, IconButton]],
		['base', 'suit', 'layout', [Align, Column, Node]],
		['base', 'stitch', [Panel, SuitView, TextInput]],
		['base', 'wardrobe', TreeView],
		['specifide', 'coordinator', 'interfaces', IProjectExplorerCoordinator],
		['specifide', 'util', [IdeIcons, IdeStrings]],
		['specifide', 'view', 'shared', ToggleIconButton]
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
			onToggle: explorerCoord:onNodeToggled,
			onActivate: explorerCoord:onFileActivated
		);

		bag:track(
			slot: 'projTreeRev',
			emitter: explorerCoord:revision(),
			collector: explorerCoord:revision():collect(onEmit: local Function(Int is _rev){
				tree:setRoots(roots: explorerCoord:rootNodes());
			})
		);

		local IconButton is hiddenBtn: ToggleIconButton:create(
			bag: bag,
			slot: 'hiddenToggle',
			state: explorerCoord:showHidden(),
			onSvg: IdeIcons:shared:hiddenFilesSvg,
			offSvg: IdeIcons:shared:hiddenFilesOffSvg,
			onTooltip: IdeStrings:EXPLORER_TOOLTIP_HIDE_HIDDEN,
			offTooltip: IdeStrings:EXPLORER_TOOLTIP_SHOW_HIDDEN,
			onClick: explorerCoord:toggleShowHidden
		);

		local Bar is actionBar: (
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				IconButton(
					svg: IdeIcons:shared:expandAllSvg,
					tooltip: IdeStrings:EXPLORER_TOOLTIP_EXPAND_ALL,
					onClick: explorerCoord:expandAll
				) as Node,
				IconButton(
					svg: IdeIcons:shared:collapseAllSvg,
					tooltip: IdeStrings:EXPLORER_TOOLTIP_COLLAPSE_ALL,
					onClick: explorerCoord:collapseAll
				) as Node,
				IconButton(
					svg: IdeIcons:shared:filterSvg,
					selected: explorerCoord:filterOpen(),
					tooltip: IdeStrings:EXPLORER_TOOLTIP_FILTER,
					onClick: explorerCoord:toggleFilter
				) as Node,
				hiddenBtn as Node
			])
		);

		local Node is filterRow: Panel(
			paddingPt: 4.0,
			visible: explorerCoord:filterOpen(),
			child: TextInput(
				placeholder: IdeStrings:EXPLORER_FILTER_PLACEHOLDER,
				text: explorerCoord:filterText(),
				clearable: true,
				onChange: explorerCoord:setFilterText
			) as Node
		) as Node;

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, false, true]),
			children: Array([
				actionBar as Node,
				filterRow,
				tree as Node
			])
		) as Node;
	}
}
