#! Package specifide:view
#! IDE workspace frame with File/Help menu bar, 10 dockable [TabToolbarContainer] zones, central Tab Area, and empty bottom status bar.

## Pure [SuitView] rendering the dockable IDE workspace frame.
Class of SuitView is WorkspaceView{
	replace [String] is namespace: ['specifide', 'view'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, SignalBag]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, GridFlexH, GridFlexPanel, GridFlexV, Node]],
		['base', 'scrap', [Bar, MenuBar, MenuEntry, MenuEntryKind, TabToolbar, TabToolbarContainer, TabToolbarGroup]],
		['base', 'stitch', [SuitView, TabContainer]],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'util', RecentTableMapper],
		['specifide', 'view', ProjectPropsView]
	];

	IIdeCoordinator is coord;
	local SignalBag is bag: ();
	local MenuBar is topBar: ();
	local MenuEntry is openRecentMenu: ();
	local MenuEntry is projPropsMenuItem: ();
	local ProjectPropsView is projPropsView;
	local TabToolbarGroup is tbGroup: ();
	local TabToolbar is projPropsToolbar: ();
	local String is lastProjPropsContainerId: 'inner_right_top';

	## Initializes [WorkspaceView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
		projPropsView: ProjectPropsView(coord: coord);
	}

	## Returns the workspace [MenuBar] for host registration.
	Function of MenuBar is getMenuBar(){
		return topBar;
	}

	replace Function is onDestroy(){
		bag:clear();
		projPropsView:onDestroy();
	}

	local Function is applyProjectPropsVisibility(Boolean is visible){
		projPropsMenuItem:checked: visible;
		topBar:invalidate();
		local Int is foundIdx: -1;
		local Int is ci: 0;
		while { ci < tbGroup:containers:length() } {
			local TabToolbarContainer is c: tbGroup:containers:get(index: ci);
			local Int is ti: 0;
			while { ti < c:toolbars:length() } {
				if { c:toolbars:get(index: ti):id == 'project_properties' } then {
					foundIdx: ci;
				}
				ti: ti + 1;
			}
			ci: ci + 1;
		}
		if { !visible } then {
			if { foundIdx >= 0 } then {
				local TabToolbarContainer is cur: tbGroup:containers:get(index: foundIdx);
				lastProjPropsContainerId: cur:containerId;
				cur:detachToolbarById(id: 'project_properties');
			}
			return;
		}
		if { foundIdx >= 0 } then { return; }
		local Int is dstIdx: tbGroup:findContainerIndex(containerId: lastProjPropsContainerId);
		if { dstIdx < 0 } then {
			dstIdx: tbGroup:findContainerIndex(containerId: 'inner_right_top');
		}
		if { dstIdx >= 0 } then {
			tbGroup:containers:get(index: dstIdx):attachToolbar(toolbar: projPropsToolbar, index: -1, selectIt: true);
		}
	}

	local Function of Float is dragSlotEmPt(TabToolbarContainer is dock){
		local Float is em: dock:activeTheme:sizes:baseTextPt;
		return if({ em > 0.0 }, { em }, { 13.0 });
	}

	local Function is applyPanelSlotSize(
		GridFlexPanel is panel,
		Boolean is thin,
		Float is emPt,
		Float is origSize,
		Float is origMin,
		Boolean is origFlex,
		TabToolbarContainer is owner
	){
		if { thin } then {
			panel:flex: false;
			panel:sizePt: emPt;
			panel:minSizePt: emPt;
		} else {
			panel:flex: origFlex;
			panel:sizePt: origSize;
			panel:minSizePt: origMin;
		}
		owner:markLayoutDirty();
	}

	local Function is bindDockSlotSizing(TabToolbarContainer is dock, GridFlexPanel is panel){
		local Float is origSize: panel:sizePt;
		local Float is origMin: panel:minSizePt;
		local Boolean is origFlex: panel:flex;
		bag:track(
			slot: "{{dock:containerId}}SlotSize",
			emitter: dock:emptyDragSlotSignal,
			collector: dock:emptyDragSlotSignal:collect(onEmit: local Function(Boolean is thin){
				applyPanelSlotSize(
					panel: panel,
					thin: thin,
					emPt: dragSlotEmPt(dock: dock),
					origSize: origSize,
					origMin: origMin,
					origFlex: origFlex,
					owner: dock
				);
			})
		);
	}

	local Function of Boolean is pairIsDragOnly(TabToolbarContainer is a, TabToolbarContainer is b){
		local Boolean is aDrag: a:emptyDragSlotSignal:current();
		local Boolean is bDrag: b:emptyDragSlotSignal:current();
		local Boolean is aReal: a:visibleSignal:current() && !aDrag;
		local Boolean is bReal: b:visibleSignal:current() && !bDrag;
		return (aDrag || bDrag) && !aReal && !bReal;
	}

	local Function is bindPairSlotSizing(
		TabToolbarContainer is first,
		TabToolbarContainer is second,
		GridFlexPanel is panel
	){
		local Float is origSize: panel:sizePt;
		local Float is origMin: panel:minSizePt;
		local Boolean is origFlex: panel:flex;
		local Function is update: local Function(Boolean is _v){
			applyPanelSlotSize(
				panel: panel,
				thin: pairIsDragOnly(a: first, b: second),
				emPt: dragSlotEmPt(dock: first),
				origSize: origSize,
				origMin: origMin,
				origFlex: origFlex,
				owner: first
			);
		};
		bag:track(
			slot: "{{first:containerId}}PairSizeA",
			emitter: first:emptyDragSlotSignal,
			collector: first:emptyDragSlotSignal:collect(onEmit: update)
		);
		bag:track(
			slot: "{{second:containerId}}PairSizeB",
			emitter: second:emptyDragSlotSignal,
			collector: second:emptyDragSlotSignal:collect(onEmit: update)
		);
	}

	local Function of Node is dockSplitV(TabToolbarContainer is topDock, TabToolbarContainer is botDock){
		local GridFlexPanel is topPanel: (
			minSizePt: 90.0,
			flex: true,
			visible: topDock:visibleSignal,
			child: topDock
		);
		local GridFlexPanel is botPanel: (
			minSizePt: 90.0,
			flex: true,
			visible: botDock:visibleSignal,
			child: botDock
		);
		return GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([topPanel, botPanel])
		) as Node;
	}

	local Function of Node is dockSplitH(TabToolbarContainer is leftDock, TabToolbarContainer is rightDock){
		local GridFlexPanel is leftPanel: (
			minSizePt: 120.0,
			flex: true,
			visible: leftDock:visibleSignal,
			child: leftDock
		);
		local GridFlexPanel is rightPanel: (
			minSizePt: 120.0,
			flex: true,
			visible: rightDock:visibleSignal,
			child: rightDock
		);
		return GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([leftPanel, rightPanel])
		) as Node;
	}

	local Function of BoolEmitter is combineDockVisibility(
		TabToolbarContainer is first,
		TabToolbarContainer is second
	){
		local BoolEmitter is combined: (initial: first:visibleSignal:current() || second:visibleSignal:current());
		bag:track(
			slot: "{{first:containerId}}Vis",
			emitter: first:visibleSignal,
			collector: first:visibleSignal:collect(onEmit: local Function(Boolean is _v){
				combined:emit(value: first:visibleSignal:current() || second:visibleSignal:current());
			})
		);
		bag:track(
			slot: "{{second:containerId}}Vis",
			emitter: second:visibleSignal,
			collector: second:visibleSignal:collect(onEmit: local Function(Boolean is _v){
				combined:emit(value: first:visibleSignal:current() || second:visibleSignal:current());
			})
		);
		return combined;
	}

	local Function is initDockGroup(Array of TabToolbarContainer is allDocks){
		tbGroup: TabToolbarGroup(
			onLayoutChange: coord:saveToolbarLayout
		);
		times allDocks:length() { (Int is i)
			tbGroup:registerContainer(container: allDocks:get(index: i));
		}
		projPropsToolbar: TabToolbar(
			id: 'project_properties',
			title: 'Project Properties',
			content: projPropsView:onCreate(),
			defaultContainerId: 'inner_right_top'
		);
		tbGroup:registerToolbar(toolbar: projPropsToolbar);
		tbGroup:applyLayoutJson(jsonStr: coord:toolbarLayout());
		applyProjectPropsVisibility(visible: coord:projectPropsVisible():current());
	}

	local Function of Node is buildWorkspaceDocks(){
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

		initDockGroup(allDocks: Array([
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
		]));

		local BoolEmitter is centerBotVisible: combineDockVisibility(first: centerBotLeftDock, second: centerBotRightDock);
		local BoolEmitter is innerLeftVisible: combineDockVisibility(first: innerLeftTopDock, second: innerLeftBotDock);
		local BoolEmitter is innerRightVisible: combineDockVisibility(first: innerRightTopDock, second: innerRightBotDock);

		local Node is tabArea: TabContainer(
			titlesEmitter: coord:editorTabTitles(),
			selectedIndex: coord:activeEditorTabIndex(),
			closable: true,
			onTabChange: coord:selectEditorTab,
			onCloseTab: coord:closeEditorTab,
			pages: Array()
		) as Node;

		local GridFlexPanel is centerBotPanel: (
			sizePt: 150.0,
			minSizePt: 80.0,
			maxSizePt: 360.0,
			flex: false,
			visible: centerBotVisible,
			child: dockSplitH(leftDock: centerBotLeftDock, rightDock: centerBotRightDock)
		);
		bindPairSlotSizing(first: centerBotLeftDock, second: centerBotRightDock, panel: centerBotPanel);

		local Node is centerColumn: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 160.0, flex: true, child: tabArea),
				centerBotPanel
			])
		) as Node;

		local GridFlexPanel is innerLeftPanel: (
			sizePt: 220.0,
			minSizePt: 120.0,
			maxSizePt: 420.0,
			flex: false,
			visible: innerLeftVisible,
			child: dockSplitV(topDock: innerLeftTopDock, botDock: innerLeftBotDock)
		);
		bindPairSlotSizing(first: innerLeftTopDock, second: innerLeftBotDock, panel: innerLeftPanel);

		local GridFlexPanel is innerRightPanel: (
			sizePt: 260.0,
			minSizePt: 160.0,
			maxSizePt: 460.0,
			flex: false,
			visible: innerRightVisible,
			child: dockSplitV(topDock: innerRightTopDock, botDock: innerRightBotDock)
		);
		bindPairSlotSizing(first: innerRightTopDock, second: innerRightBotDock, panel: innerRightPanel);

		local Node is mainRow: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				innerLeftPanel,
				GridFlexPanel(minSizePt: 260.0, flex: true, child: centerColumn),
				innerRightPanel
			])
		) as Node;

		local GridFlexPanel is innerBottomPanel: (
			sizePt: 140.0,
			minSizePt: 80.0,
			maxSizePt: 340.0,
			flex: false,
			visible: innerBottomDock:visibleSignal,
			child: innerBottomDock
		);
		bindDockSlotSizing(dock: innerBottomDock, panel: innerBottomPanel);

		local Node is middleArea: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 180.0, flex: true, child: mainRow),
				innerBottomPanel
			])
		) as Node;

		local GridFlexPanel is outerLeftPanel: (
			sizePt: 200.0,
			minSizePt: 120.0,
			maxSizePt: 380.0,
			flex: false,
			visible: outerLeftDock:visibleSignal,
			child: outerLeftDock
		);
		bindDockSlotSizing(dock: outerLeftDock, panel: outerLeftPanel);

		local GridFlexPanel is outerRightPanel: (
			sizePt: 200.0,
			minSizePt: 120.0,
			maxSizePt: 380.0,
			flex: false,
			visible: outerRightDock:visibleSignal,
			child: outerRightDock
		);
		bindDockSlotSizing(dock: outerRightDock, panel: outerRightPanel);

		local Node is upperArea: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				outerLeftPanel,
				GridFlexPanel(minSizePt: 300.0, flex: true, child: middleArea),
				outerRightPanel
			])
		) as Node;

		local GridFlexPanel is outerBottomPanel: (
			sizePt: 140.0,
			minSizePt: 80.0,
			maxSizePt: 340.0,
			flex: false,
			visible: outerBottomDock:visibleSignal,
			child: outerBottomDock
		);
		bindDockSlotSizing(dock: outerBottomDock, panel: outerBottomPanel);

		return GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 220.0, flex: true, child: upperArea),
				outerBottomPanel
			])
		) as Node;
	}

	replace Function of Node is onCreate(){
		openRecentMenu: MenuEntry(
			label: 'Open Recent',
			children: Array()
		);

		projPropsMenuItem: MenuEntry(
			label: 'Project Properties',
			kind: MenuEntryKind:TOGGLE,
			checked: coord:projectPropsVisible():current(),
			onSelect: coord:toggleProjectProps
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
				MenuEntry(label: 'Tools', shortcut: 'Alt+T', children: Array([
					projPropsMenuItem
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

		bag:track(
			slot: 'projPropsVis',
			emitter: coord:projectPropsVisible(),
			collector: coord:projectPropsVisible():collect(onEmit: local Function(Boolean is visible){
				applyProjectPropsVisibility(visible: visible);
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
