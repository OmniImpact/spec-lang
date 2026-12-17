#! Package specifide:view
#! IDE workspace frame with File/Help menu bar, 10 dockable [TabToolbarContainer] zones, central Tab Area, and empty bottom status bar.

## Pure [SuitView] rendering the dockable IDE workspace frame.
Class of SuitView is WorkspaceView{
	replace [String] is namespace: ['specifide', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, GridFlexH, GridFlexPanel, GridFlexV, Node]],
		['base', 'scrap', [Bar, MenuBar, MenuEntry, MenuEntryKind, TabToolbarContainer, TabToolbarGroup]],
		['base', 'stitch', [SuitView, TabContainer]],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'util', RecentTableMapper]
	];

	IIdeCoordinator is coord;
	local SignalBag is bag: ();
	local MenuBar is topBar: ();
	local MenuEntry is openRecentMenu: ();

	## Initializes [WorkspaceView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
	}

	## Returns the workspace [MenuBar] for host registration.
	Function of MenuBar is getMenuBar(){
		return topBar;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	local Function of Node is dockSplitV(TabToolbarContainer is topDock, TabToolbarContainer is botDock){
		return GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					minSizePt: 90.0,
					flex: true,
					visible: topDock:visibleSignal,
					child: topDock
				),
				GridFlexPanel(
					minSizePt: 90.0,
					flex: true,
					visible: botDock:visibleSignal,
					child: botDock
				)
			])
		) as Node;
	}

	local Function of Node is dockSplitH(TabToolbarContainer is leftDock, TabToolbarContainer is rightDock){
		return GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					minSizePt: 120.0,
					flex: true,
					visible: leftDock:visibleSignal,
					child: leftDock
				),
				GridFlexPanel(
					minSizePt: 120.0,
					flex: true,
					visible: rightDock:visibleSignal,
					child: rightDock
				)
			])
		) as Node;
	}

	local Function of Node is buildWorkspaceDocks(){
		local TabToolbarGroup is tbGroup: (
			onLayoutChange: coord:saveToolbarLayout
		);

		local TabToolbarContainer is outerLeftDock: (containerId: 'outer_left');
		local TabToolbarContainer is innerLeftTopDock: (containerId: 'inner_left_top');
		local TabToolbarContainer is innerLeftBotDock: (containerId: 'inner_left_bottom');
		local TabToolbarContainer is centerBotLeftDock: (containerId: 'center_bottom_left');
		local TabToolbarContainer is centerBotRightDock: (containerId: 'center_bottom_right');
		local TabToolbarContainer is innerRightTopDock: (containerId: 'inner_right_top');
		local TabToolbarContainer is innerRightBotDock: (containerId: 'inner_right_bottom');
		local TabToolbarContainer is outerRightDock: (containerId: 'outer_right');
		local TabToolbarContainer is innerBottomDock: (containerId: 'inner_bottom');
		local TabToolbarContainer is outerBottomDock: (containerId: 'outer_bottom');

		local Array of TabToolbarContainer is allDocks: Array([
			outerLeftDock,
			innerLeftTopDock,
			innerLeftBotDock,
			centerBotLeftDock,
			centerBotRightDock,
			innerRightTopDock,
			innerRightBotDock,
			outerRightDock,
			innerBottomDock,
			outerBottomDock
		]);
		times allDocks:length() { (Int is i)
			tbGroup:registerContainer(container: allDocks:get(index: i));
		}
		tbGroup:applyLayoutJson(jsonStr: coord:toolbarLayout());

		local Node is tabArea: TabContainer(
			titlesEmitter: coord:editorTabTitles(),
			selectedIndex: coord:activeEditorTabIndex(),
			closable: true,
			onTabChange: coord:selectEditorTab,
			onCloseTab: coord:closeEditorTab,
			pages: Array()
		) as Node;

		local Node is centerBottomSplit: dockSplitH(leftDock: centerBotLeftDock, rightDock: centerBotRightDock);

		local Node is centerColumn: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					minSizePt: 160.0,
					flex: true,
					child: tabArea
				),
				GridFlexPanel(
					sizePt: 150.0,
					minSizePt: 80.0,
					maxSizePt: 360.0,
					flex: false,
					child: centerBottomSplit
				)
			])
		) as Node;

		local Node is innerLeftRegion: dockSplitV(topDock: innerLeftTopDock, botDock: innerLeftBotDock);
		local Node is innerRightRegion: dockSplitV(topDock: innerRightTopDock, botDock: innerRightBotDock);

		local Node is mainRow: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					sizePt: 220.0,
					minSizePt: 120.0,
					maxSizePt: 420.0,
					flex: false,
					child: innerLeftRegion
				),
				GridFlexPanel(
					minSizePt: 260.0,
					flex: true,
					child: centerColumn
				),
				GridFlexPanel(
					sizePt: 220.0,
					minSizePt: 120.0,
					maxSizePt: 420.0,
					flex: false,
					child: innerRightRegion
				)
			])
		) as Node;

		local Node is middleArea: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					minSizePt: 180.0,
					flex: true,
					child: mainRow
				),
				GridFlexPanel(
					sizePt: 140.0,
					minSizePt: 80.0,
					maxSizePt: 340.0,
					flex: false,
					visible: innerBottomDock:visibleSignal,
					child: innerBottomDock
				)
			])
		) as Node;

		local Node is upperArea: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					sizePt: 200.0,
					minSizePt: 120.0,
					maxSizePt: 380.0,
					flex: false,
					visible: outerLeftDock:visibleSignal,
					child: outerLeftDock
				),
				GridFlexPanel(
					minSizePt: 300.0,
					flex: true,
					child: middleArea
				),
				GridFlexPanel(
					sizePt: 200.0,
					minSizePt: 120.0,
					maxSizePt: 380.0,
					flex: false,
					visible: outerRightDock:visibleSignal,
					child: outerRightDock
				)
			])
		) as Node;

		return GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(
					minSizePt: 220.0,
					flex: true,
					child: upperArea
				),
				GridFlexPanel(
					sizePt: 140.0,
					minSizePt: 80.0,
					maxSizePt: 340.0,
					flex: false,
					visible: outerBottomDock:visibleSignal,
					child: outerBottomDock
				)
			])
		) as Node;
	}

	replace Function of Node is onCreate(){
		openRecentMenu: MenuEntry(
			label: 'Open Recent',
			children: Array()
		);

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

		local Bar is bottomBar: (
			drawTopBorder: true,
			drawBottomBorder: false
		);

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true, false]),
			children: Array([
				topBar as Node,
				buildWorkspaceDocks(),
				bottomBar as Node
			])
		) as Node;
	}
}
