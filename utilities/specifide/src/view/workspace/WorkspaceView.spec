#! Package specifide:view:workspace
#! Data-driven IDE workspace frame with menus, Run action bar, 10 dockable zones, editor tabs, and status bar.

## Pure [SuitView] rendering the dockable IDE workspace frame driven by [ToolPanelDescriptor]s.
Class of SuitView is WorkspaceView{
	replace [String] is namespace: ['specifide', 'view', 'workspace'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node]],
		['base', 'scrap', [IconButton, MenuBar, MenuEntry, MenuEntryKind, TabToolbar, TabToolbarContainer, TabToolbarGroup]],
		['base', 'stitch', [Bar, MenuContext, SelectDropdown, SuitView]],
		['specifide', 'coordinator', 'interfaces', [
			IEditorCoordinator, IEditorHost, IIdeCoordinator, IRunCoordinator,
			ITerminalsCoordinator, IWorkspaceLayoutCoordinator, NoOpEditorHost
		]],
		['specifide', 'model', [EditorPageKind, IdeMenuActions, RunCommandKind]],
		['specifide', 'util', [EditorHostAdapter, IdeIcons, IdeMenuController, IdeStrings]],
		['specifide', 'view', 'docs', DocsPageView],
		['specifide', 'view', 'editor', EditorAreaView],
		['specifide', 'view', 'run', RunConfigPopoverView],
		['specifide', 'view', 'settings', SettingsView],
		['specifide', 'view', 'tools', [BuildView, DebugView, DocsToolView, LintView, ProjectExplorerView, ProjectPropsView, RunView, TerminalsView, TestsView]],
		['specifide', 'view', 'welcome', RecentTableMapper],
		['specifide', 'view', 'workspace', [DockLayoutBuilder, ToolPanelDescriptor]]
	];

	IIdeCoordinator is coord;
	local SignalBag is bag: ();
	local MenuBar is topBar: ();
	local MenuEntry is openRecentMenu: ();
	local TabToolbarGroup is tbGroup: ();
	local Array of ToolPanelDescriptor is toolPanels: Array();
	local EditorAreaView is editorArea;
	local TestsView is testsView;
	local TerminalsView is terminalsView;
	local MenuContext is ctxMenu: ();
	local IdeMenuController is menuCtrl: ();
	local IEditorHost is editorHost: NoOpEditorHost();

	## Initializes [WorkspaceView] with hoisted [coord] and registers built-in tool panels.
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
		testsView: TestsView(testCoord: coord:tests());
		editorArea: EditorAreaView(
			editorCoord: coord:editor(),
			lintPage: LintView(lintCoord: coord:lint()):onCreate(),
			testsPage: testsView:onCreate(),
			settingsPage: SettingsView(settingsCoord: coord:settings(), runCoord: coord:run()):onCreate(),
			docsPage: DocsPageView(docsCoord: coord:docs()):onCreate()
		);
		terminalsView: TerminalsView(termCoord: coord:terminals());
		local IWorkspaceLayoutCoordinator is layout: coord:workspaceLayout();
		toolPanels: Array([
			ToolPanelDescriptor(
				id: 'project_explorer',
				title: IdeStrings:TOOL_TITLE_PROJECT_EXPLORER,
				defaultContainerId: 'inner_left_top',
				view: ProjectExplorerView(explorerCoord: coord:projectExplorer()),
				visibleEmitter: layout:toolVisible(toolId: 'project_explorer', defaultVisible: true)
			),
			ToolPanelDescriptor(
				id: 'project_properties',
				title: IdeStrings:TOOL_TITLE_PROJECT_PROPS,
				defaultContainerId: 'inner_right_top',
				view: ProjectPropsView(propsCoord: coord:projectProps()),
				visibleEmitter: layout:toolVisible(toolId: 'project_properties', defaultVisible: true)
			),
			ToolPanelDescriptor(
				id: 'build',
				title: IdeStrings:TOOL_TITLE_BUILD,
				defaultContainerId: 'inner_bottom',
				defaultVisible: false,
				view: BuildView(buildCoord: coord:build()),
				visibleEmitter: layout:toolVisible(toolId: 'build', defaultVisible: false)
			),
			ToolPanelDescriptor(
				id: 'run',
				title: IdeStrings:TOOL_TITLE_RUN,
				defaultContainerId: 'inner_bottom',
				defaultVisible: false,
				view: RunView(runMonCoord: coord:runMonitor()),
				visibleEmitter: layout:toolVisible(toolId: 'run', defaultVisible: false)
			),
			ToolPanelDescriptor(
				id: 'debug',
				title: IdeStrings:TOOL_TITLE_DEBUG,
				defaultContainerId: 'inner_bottom',
				defaultVisible: false,
				view: DebugView(debugCoord: coord:debug()),
				visibleEmitter: layout:toolVisible(toolId: 'debug', defaultVisible: false)
			),
			ToolPanelDescriptor(
				id: 'terminals',
				title: IdeStrings:TOOL_TITLE_TERMINALS,
				defaultContainerId: 'inner_bottom',
				defaultVisible: false,
				view: terminalsView,
				visibleEmitter: layout:toolVisible(toolId: 'terminals', defaultVisible: false)
			),
			ToolPanelDescriptor(
				id: 'docs',
				title: 'Docs',
				defaultContainerId: 'inner_left_bottom',
				defaultVisible: false,
				view: DocsToolView(docsCoord: coord:docs()),
				visibleEmitter: layout:toolVisible(toolId: 'docs', defaultVisible: false)
			)
		]);
	}

	## Returns the workspace [MenuBar] for host registration.
	Function of MenuBar is getMenuBar(){
		return topBar;
	}

	## Syncs the active terminal pane viewport after PTY output arrives.
	Function is syncActiveTerminal(){
		terminalsView:syncActivePane();
	}

	replace Function is onDestroy(){
		bag:clear();
		editorHost:destroy();
		editorHost: NoOpEditorHost();
		editorArea:onDestroy();
		testsView:onDestroy();
		ctxMenu:dispose();
		times toolPanels:length() { (Int is i)
			toolPanels:get(index: i):view:onDestroy();
		}
	}

	local Function is refreshMenus(){
		local IEditorCoordinator is ed: coord:editor();
		local Boolean is hasDoc: ed:hasOpenDoc():current();
		local Boolean is dirty: ed:isActiveDirty();
		local Boolean is hasText: ed:documentText():current():length() > 0;
		local Boolean is hasUndo: editorHost:hasUndo();
		local Boolean is hasRedo: editorHost:hasRedo();
		local Boolean is hasSel: editorHost:hasSelection();
		local Boolean is hasClip: editorHost:hasClipboard();
		menuCtrl:refresh(
			hasDoc: hasDoc,
			dirty: dirty,
			hasText: hasText,
			undoHistoryOpen: ed:undoHistory():getOpen():current(),
			wrapChecked: ed:wrapEnabled():current(),
			lineNumsChecked: ed:lineNumbersEnabled():current(),
			monoChecked: ed:monospaceEnabled():current(),
			hasUndo: hasUndo,
			hasRedo: hasRedo,
			hasSel: hasSel,
			hasClip: hasClip
		);
		topBar:invalidate();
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

		bag:track(
			slot: 'toolActivate',
			emitter: layout:toolActivated(),
			collector: layout:toolActivated():collect(onEmit: local Function(String is toolId){
				DockLayoutBuilder:selectTool(tbGroup: tbGroup, toolId: toolId);
			})
		);

		local Node is tabArea: editorArea:onCreate();
		return DockLayoutBuilder(bag: bag):build(docks: docks, tabArea: tabArea);
	}

	local Function of Bar is buildActionBar(IRunCoordinator is runCoord){
		local IEditorCoordinator is ed: coord:editor();
		local Node is gearBtn: IconButton(
			svg: IdeIcons:shared:gearSvg,
			selected: runCoord:popoverOpen(),
			tooltip: IdeStrings:RUN_BAR_TOOLTIP_EDIT_CONFIGS,
			onClick: runCoord:togglePopover
		) as Node;
		local Node is gearWithPopover: RunConfigPopoverView:build(runCoord: runCoord, anchor: gearBtn) as Node;
		return Bar(
			drawTopBorder: false,
			drawBottomBorder: true,
			rightWidgets: Array([
				Row(
					gapPt: 4.0,
					crossAlign: Align:STRETCH,
					children: Array([
						SelectDropdown(
							optionsEmitter: runCoord:entryPointLabels(),
							selectedIndex: runCoord:selectedEntryIndex(),
							tooltip: IdeStrings:RUN_BAR_TOOLTIP_ENTRY_POINT,
							onSelect: runCoord:selectEntryAt
						) as Node,
						SelectDropdown(
							optionsEmitter: runCoord:configNames(),
							selectedIndex: runCoord:selectedConfigIndex(),
							tooltip: IdeStrings:RUN_BAR_TOOLTIP_CONFIG,
							onSelect: runCoord:selectConfigAt
						) as Node,
						gearWithPopover,
						IconButton(
							svg: IdeIcons:shared:runSvg,
							tooltip: IdeStrings:RUN_BAR_TOOLTIP_RUN,
							onClick: local Function(){ runCoord:triggerCommand(kind: RunCommandKind:RUN, useOverride: false); }
						) as Node,
						IconButton(
							svg: IdeIcons:shared:debugSvg,
							tooltip: IdeStrings:RUN_BAR_TOOLTIP_DEBUG,
							onClick: coord:startDebug
						) as Node,
						IconButton(
							svg: IdeIcons:shared:buildSvg,
							tooltip: IdeStrings:RUN_BAR_TOOLTIP_BUILD,
							onClick: local Function(){ runCoord:triggerCommand(kind: RunCommandKind:BUILD, useOverride: true); }
						) as Node,
						IconButton(
							svg: IdeIcons:shared:testsSvg,
							tooltip: IdeStrings:RUN_BAR_TOOLTIP_TESTS,
							onClick: local Function(){
								ed:openToolTab(kind: EditorPageKind:TESTS, title: 'Tests');
								coord:tests():runAll();
							}
						) as Node,
						IconButton(
							svg: IdeIcons:shared:lintSvg,
							tooltip: IdeStrings:RUN_BAR_TOOLTIP_LINT,
							onClick: local Function(){
								ed:openToolTab(kind: EditorPageKind:LINT, title: 'Lint');
								coord:lint():runLint();
							}
						) as Node
					])
				) as Node
			])
		);
	}

	replace Function of Node is onCreate(){
		local IEditorCoordinator is ed: coord:editor();
		local IRunCoordinator is runCoord: coord:run();
		local ITerminalsCoordinator is termCoord: coord:terminals();
		local IWorkspaceLayoutCoordinator is layout: coord:workspaceLayout();
		ctxMenu: MenuContext();
		ctxMenu:registerShared();
		openRecentMenu: MenuEntry(label: IdeStrings:MENU_OPEN_RECENT, children: Array());
		menuCtrl: IdeMenuController();
		local IdeMenuActions is menuActions: (
			onOpenProject: coord:requestOpenProject,
			onCloseProject: coord:closeProject,
			onSave: ed:requestSave,
			onSaveAs: ed:requestSaveAs,
			onSettings: coord:openSettings,
			onQuit: coord:requestQuit,
			onUndo: ed:requestUndo,
			onRedo: ed:requestRedo,
			onUndoHistory: ed:requestUndoHistory,
			onCopy: ed:requestCopy,
			onCut: ed:requestCut,
			onPaste: ed:requestPaste,
			onSelectAll: ed:requestSelectAll,
			onFind: ed:requestFind,
			onReplace: ed:requestReplace,
			onToggleWrap: ed:toggleWrap,
			onToggleLineNums: ed:toggleLineNumbers,
			onToggleMono: ed:toggleMonospace,
			onRun: local Function(){ runCoord:triggerCommand(kind: RunCommandKind:RUN, useOverride: false); },
			onDebug: coord:startDebug,
			onDebugContinue: coord:debug():continueExec,
			onDebugStepOver: coord:debug():stepOver,
			onDebugStepIn: coord:debug():stepIn,
			onDebugStepOut: coord:debug():stepOut,
			onDebugStop: coord:debug():stopSession,
			onBuild: local Function(){ runCoord:triggerCommand(kind: RunCommandKind:BUILD, useOverride: true); },
			onTest: local Function(){
				ed:openToolTab(kind: EditorPageKind:TESTS, title: 'Tests');
				coord:tests():runAll();
			},
			onLint: local Function(){
				ed:openToolTab(kind: EditorPageKind:LINT, title: 'Lint');
				coord:lint():runLint();
			},
			onClean: local Function(){ runCoord:triggerCommand(kind: RunCommandKind:CLEAN, useOverride: true); },
			onEditRunConfigs: runCoord:togglePopover,
			onNewTerminal: local Function(){
				layout:setToolVisible(toolId: 'terminals', visible: true);
				termCoord:openShellTab();
			},
			onAbout: coord:openAbout
		);
		topBar: MenuBar(
			useOsMenuBar: true,
			drawChrome: true,
			menus: menuCtrl:buildMenus(
				openRecentMenu: openRecentMenu,
				toolsItems: buildToolsMenuItems(),
				actions: menuActions
			)
		);

		bag:track(
			slot: 'recentMenu',
			emitter: coord:recentProjects(),
			collector: coord:recentProjects():collect(onEmit: local Function([String] is next){
				openRecentMenu:children: RecentTableMapper:buildOpenRecentMenuItems(paths: next, coord: coord);
				topBar:invalidate();
			})
		);

		local Node is docksNode: buildDocks();
		editorHost: EditorHostAdapter(
			editorBody: editorArea:getEditorBody(),
			ctxMenu: ctxMenu,
			onMenuChanged: refreshMenus
		);
		coord:bindEditorHost(editorHost: editorHost);

		local Bar is actionBar: buildActionBar(runCoord: runCoord);
		local Bar is bottomBar: (
			drawTopBorder: true,
			drawBottomBorder: false,
			leftText: ed:cursorStatus(),
			rightWidgets: Array([
				SelectDropdown(
					compact: true,
					optionsEmitter: ed:syntax():getOptions(),
					selectedIndex: ed:syntax():getSelectedIndex(),
					visible: ed:syntax():getVisible(),
					onSelect: ed:syntax():selectByIndex
				) as Node
			])
		);
		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, false, true, false, false]),
			children: Array([
				topBar as Node,
				actionBar as Node,
				docksNode,
				bottomBar as Node,
				ctxMenu as Node
			])
		) as Node;
	}
}
