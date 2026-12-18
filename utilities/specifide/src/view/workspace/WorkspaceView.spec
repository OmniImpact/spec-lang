#! Package specifide:view:workspace
#! Data-driven IDE workspace frame with menus, action bar, 10 dockable zones, and bottom status bar.

## Pure [SuitView] rendering the dockable IDE workspace frame driven by [ToolPanelDescriptor]s.
Class of SuitView is WorkspaceView{
	replace [String] is namespace: ['specifide', 'view', 'workspace'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node]],
		['base', 'scrap', [Bar, MenuBar, MenuEntry, MenuEntryKind, TabToolbar, TabToolbarContainer, TabToolbarGroup]],
		['base', 'stitch', [SuitView, TabContainer]],
		['specifide', 'coordinator', 'interfaces', [IIdeCoordinator, IWorkspaceLayoutCoordinator]],
		['specifide', 'util', RecentTableMapper],
		['specifide', 'view', 'tools', [ProjectExplorerView, ProjectPropsView]],
		['specifide', 'view', 'workspace', [DockLayoutBuilder, ToolPanelDescriptor]]
	];

	IIdeCoordinator is coord;
	local SignalBag is bag: ();
	local MenuBar is topBar: ();
	local MenuEntry is openRecentMenu: ();
	local TabToolbarGroup is tbGroup: ();
	local Array of ToolPanelDescriptor is toolPanels: Array();

	## Initializes [WorkspaceView] with hoisted [coord] and registers built-in tool panels.
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
		local IWorkspaceLayoutCoordinator is layout: coord:workspaceLayout();
		toolPanels: Array([
			ToolPanelDescriptor(
				id: 'project_explorer',
				title: 'Project Explorer',
				defaultContainerId: 'inner_left_top',
				view: ProjectExplorerView(explorerCoord: coord:projectExplorer()),
				visibleEmitter: layout:toolVisible(toolId: 'project_explorer', defaultVisible: true)
			),
			ToolPanelDescriptor(
				id: 'project_properties',
				title: 'Project Properties',
				defaultContainerId: 'inner_right_top',
				view: ProjectPropsView(propsCoord: coord:projectProps()),
				visibleEmitter: layout:toolVisible(toolId: 'project_properties', defaultVisible: true)
			)
		]);
	}

	## Returns the workspace [MenuBar] for host registration.
	Function of MenuBar is getMenuBar(){
		return topBar;
	}

	replace Function is onDestroy(){
		bag:clear();
		times toolPanels:length() { (Int is i)
			toolPanels:get(index: i):view:onDestroy();
		}
	}

	local Function of Array of MenuEntry is buildToolsMenuItems(){
		local IWorkspaceLayoutCoordinator is layout: coord:workspaceLayout();
		local Array of MenuEntry is items: Array();
		times toolPanels:length() { (Int is i)
			local ToolPanelDescriptor is desc: toolPanels:get(index: i);
			local String is toolId: desc:id;
			desc:menuItem: MenuEntry(
				label: desc:title,
				kind: MenuEntryKind:TOGGLE,
				checked: desc:visibleEmitter:current(),
				onSelect: local Function(){
					layout:toggleTool(toolId: toolId);
				}
			);
			items:add(item: desc:menuItem);
		}
		return items;
	}

	local Function of Node is buildDocks(){
		local IWorkspaceLayoutCoordinator is layout: coord:workspaceLayout();
		tbGroup: TabToolbarGroup(onLayoutChange: layout:saveToolbarLayout);
		local Array of TabToolbarContainer is docks: Array([
			TabToolbarContainer(containerId: 'outer_left'),
			TabToolbarContainer(containerId: 'inner_left_top'),
			TabToolbarContainer(containerId: 'inner_left_bottom'),
			TabToolbarContainer(containerId: 'center_bottom_left'),
			TabToolbarContainer(containerId: 'center_bottom_right'),
			TabToolbarContainer(containerId: 'inner_right_top'),
			TabToolbarContainer(containerId: 'inner_right_bottom'),
			TabToolbarContainer(containerId: 'outer_right'),
			TabToolbarContainer(containerId: 'inner_bottom'),
			TabToolbarContainer(containerId: 'outer_bottom')
		]);
		times docks:length() { (Int is i)
			tbGroup:registerContainer(container: docks:get(index: i));
		}
		times toolPanels:length() { (Int is i)
			local ToolPanelDescriptor is desc: toolPanels:get(index: i);
			desc:toolbar: TabToolbar(
				id: desc:id,
				title: desc:title,
				content: desc:view:onCreate(),
				defaultContainerId: desc:defaultContainerId
			);
			tbGroup:registerToolbar(toolbar: desc:toolbar);
		}
		tbGroup:applyLayoutJson(jsonStr: layout:toolbarLayout());
		times toolPanels:length() { (Int is i)
			local ToolPanelDescriptor is desc: toolPanels:get(index: i);
			bag:track(
				slot: "toolVis_{{desc:id}}",
				emitter: desc:visibleEmitter,
				collector: desc:visibleEmitter:collect(onEmit: local Function(Boolean is visible){
					DockLayoutBuilder:applyToolVisibility(tbGroup: tbGroup, topBar: topBar, desc: desc, visible: visible);
				})
			);
		}

		local Node is tabArea: TabContainer(
			titlesEmitter: coord:editorTabTitles(),
			selectedIndex: coord:activeEditorTabIndex(),
			closable: true,
			onTabChange: coord:selectEditorTab,
			onCloseTab: coord:closeEditorTab,
			pages: Array()
		) as Node;
		return DockLayoutBuilder(bag: bag):build(docks: docks, tabArea: tabArea);
	}

	replace Function of Node is onCreate(){
		openRecentMenu: MenuEntry(label: 'Open Recent', children: Array());
		topBar: MenuBar(
			useOsMenuBar: true,
			drawChrome: true,
			menus: Array([
				MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
					MenuEntry(label: 'Open...', shortcut: 'Ctrl+O', onSelect: coord:requestOpenProject),
					openRecentMenu,
					MenuEntry(label: 'Close Project', shortcut: 'Ctrl+W', onSelect: coord:closeProject),
					MenuEntry(kind: MenuEntryKind:SEPARATOR),
					MenuEntry(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: coord:requestQuit)
				])),
				MenuEntry(label: 'Tools', shortcut: 'Alt+T', children: buildToolsMenuItems()),
				MenuEntry(label: 'Help', shortcut: 'Alt+H', children: Array([
					MenuEntry(label: 'About Specified', onSelect: coord:openAbout)
				]))
			])
		);

		bag:track(
			slot: 'recentMenu',
			emitter: coord:recentProjects(),
			collector: coord:recentProjects():collect(onEmit: local Function([String] is next){
				openRecentMenu:children: RecentTableMapper:buildOpenRecentMenuItems(paths: next, coord: coord);
				topBar:invalidate();
			})
		);

		local Bar is actionBar: (drawTopBorder: false, drawBottomBorder: true);
		local Bar is bottomBar: (drawTopBorder: true, drawBottomBorder: false);
		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, false, true, false]),
			children: Array([
				topBar as Node,
				actionBar as Node,
				buildDocks(),
				bottomBar as Node
			])
		) as Node;
	}
}
