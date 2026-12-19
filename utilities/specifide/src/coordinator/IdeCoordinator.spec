#! Package specifide:coordinator
#! Slim root CIMV coordinator for `specifide`, composing feature coordinators and shell navigation.

## Root coordinator implementing [IIdeCoordinator] over [IdeState] and injected ports.
Class of IIdeCoordinator is IdeCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['base', 'signal', [BoolEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [FileWatchEvent, SpinLock]],
		['specifide', 'model', [AppKind, AppSettings, BuildLaunchPlan, DirBrowseMode, EditorPageKind, IdeScreen, IdeState, LaunchMode, ProjectKind, ProjectSettings, RunCommandKind]],
		['specifide', 'coordinator', [
			BuildCoordinator, DebugCoordinator, DocsCoordinator, EditorCoordinator, LintCoordinator, ProjectExplorerCoordinator,
			ProjectPropsCoordinator, RunCoordinator, RunMonitorCoordinator, SettingsCoordinator, TerminalSessionCoordinator,
			TerminalsCoordinator, TestCoordinator, WizardCoordinator, WorkspaceLayoutCoordinator
		]],
		['specifide', 'coordinator', 'interfaces', [
			IAppConfigStore, IAppRunnerPort, IAppSettingsStore, IBuildCoordinator, IBuildServicePort, IDebugCoordinator, IDebugSessionPort,
			IDocsCoordinator, IEditorCoordinator, IEditorHost, IFileStore, IFileTreeProvider, IFileWatcherPort, IIdeCoordinator, IIdeHost, ILintCoordinator,
			IParserService, IProjectExplorerCoordinator, IProjectInspector, IProjectManifestStore,
			IProjectPropsCoordinator, IProjectScaffolderPort, IProjectSettingsStore, IPtyPort, IRecentStore,
			IRunCoordinator, IRunMonitorCoordinator, ISettingsCoordinator, ITerminalsCoordinator, ITestCoordinator, IWizardCoordinator,
			IWorkspaceLayoutCoordinator, InMemoryAppConfigStore, InMemoryAppSettingsStore, InMemoryFileStore, InMemoryFileTreeProvider,
			InMemoryParserService, InMemoryProjectInspector, InMemoryProjectManifestStore,
			InMemoryProjectScaffolderPort, InMemoryProjectSettingsStore, InMemoryRecentStore,
			NoOpAppRunnerPort, NoOpBuildServicePort, NoOpDebugSessionPort, NoOpFileWatcherPort, NoOpIdeHost, NoOpPtyPort
		]],
		['specifide', 'util', [IdeConstants, IdeIcons, IdeStrings, RunCommandBuilder]]
	];

	local IdeState is state: ();
	local IRecentStore is recentStore: InMemoryRecentStore();
	local IProjectInspector is inspector: InMemoryProjectInspector();
	local IIdeHost is host: NoOpIdeHost();
	local IParserService is parserService: InMemoryParserService();

	local WizardCoordinator is wizardCoord;
	local ProjectPropsCoordinator is propsCoord;
	local ProjectExplorerCoordinator is explorerCoord;
	local WorkspaceLayoutCoordinator is layoutCoord;
	local EditorCoordinator is editorCoord;
	local TerminalsCoordinator is terminalsCoord: ();
	local RunCoordinator is runCoord: ();
	local BuildCoordinator is buildCoord: ();
	local RunMonitorCoordinator is runMonCoord: ();
	local DebugCoordinator is debugCoord: ();
	local LintCoordinator is lintCoord: ();
	local TestCoordinator is testCoord: ();
	local SettingsCoordinator is settingsCoord: ();
	local DocsCoordinator is docsCoord: ();
	local IProjectSettingsStore is projSettingsStore: InMemoryProjectSettingsStore();
	local IFileWatcherPort is fileWatcher: NoOpFileWatcherPort();
	local Boolean is pendingDebugLaunch: false;
	local Function of IPtyPort() is ptyFactoryFn: local Function of IPtyPort(){ return NoOpPtyPort(); };
	local TerminalSessionCoordinator is theoWinSession: ();
	local Boolean is theoWinActive: false;
	local Int is theoTabId: -1;
	local Map of String is folderIconCache: Map();

	local TextEmitter is routeEm: (initial: 'welcome');
	local TextEmitter is titleEm: (initial: IdeConstants:APP_TITLE);
	local TextEmitter is projectDirEm: (initial: '');
	local StringListEmitter is recentEm: ();
	local BoolEmitter is hasRecentEm: (initial: false);
	local BoolEmitter is noRecentEm: (initial: true);
	local TextEmitter is statusEm: (initial: '');
	local BoolEmitter is aboutOpenEm: (initial: false);
	local BoolEmitter is folderDialogOpenEm: (initial: false);
	local BoolEmitter is folderDialogDirModeEm: (initial: true);
	local BoolEmitter is folderDialogSaveModeEm: (initial: false);
	local TextEmitter is folderDialogTitleEm: (initial: 'Open or Create Spec Project Directory');
	local DirBrowseMode is dirBrowseMode: DirBrowseMode:OPEN_PROJECT;
	local SpinLock is dirBrowseLock: ();

	## Initializes [IdeCoordinator] with injected outbound ports.
	replace Function is init(
		IRecentStore is recentStore: InMemoryRecentStore(),
		IAppConfigStore is configStore: InMemoryAppConfigStore(),
		IAppSettingsStore is appSettingsStore: InMemoryAppSettingsStore(),
		IProjectInspector is inspector: InMemoryProjectInspector(),
		IProjectManifestStore is manifestStore: InMemoryProjectManifestStore(),
		IFileTreeProvider is fileTreeProvider: InMemoryFileTreeProvider(),
		IFileStore is fileStore: InMemoryFileStore(),
		IFileWatcherPort is fileWatcher: NoOpFileWatcherPort(),
		IProjectSettingsStore is settingsStore: InMemoryProjectSettingsStore(),
		IParserService is parserService: InMemoryParserService(),
		Function of IPtyPort() is ptyFactory: local Function of IPtyPort(){ return NoOpPtyPort(); },
		IBuildServicePort is buildService: NoOpBuildServicePort(),
		IAppRunnerPort is appRunner: NoOpAppRunnerPort(),
		IDebugSessionPort is debugSession: NoOpDebugSessionPort(),
		Function is spawnTask: local Function(Function is _task){},
		Boolean is enableWorkers: false,
		Boolean is useHeadlessBuild: false,
		IProjectScaffolderPort is scaffolder: InMemoryProjectScaffolderPort(),
		IIdeHost is host: NoOpIdeHost()
	){
		:recentStore: recentStore;
		:inspector: inspector;
		:host: host;
		:parserService: parserService;
		ptyFactoryFn: ptyFactory;
		projSettingsStore: settingsStore;
		:fileWatcher: fileWatcher;
		settingsCoord: SettingsCoordinator(store: appSettingsStore);
		layoutCoord: WorkspaceLayoutCoordinator(configStore: configStore, host: host);
		terminalsCoord: TerminalsCoordinator(host: host, ptyFactory: ptyFactory);
		editorCoord: EditorCoordinator(
			fileStore: fileStore,
			onRequestSaveAsPicker: local Function(){
				openPicker(mode: DirBrowseMode:SAVE_AS, dirMode: false, saveMode: true, title: 'Save File As');
			},
			onAfterCloseProject: local Function(){
				finishCloseProject();
			},
			onAfterQuit: local Function(){
				:host:requestExit();
			},
			onNotifyRedraw: local Function(){
				:host:requestUiRedraw();
			}
		);
		initBuildAndRunCoords(
			parserService: parserService,
			settingsStore: settingsStore,
			buildService: buildService,
			appRunner: appRunner,
			debugSession: debugSession,
			spawnTask: spawnTask,
			enableWorkers: enableWorkers,
			useHeadlessBuild: useHeadlessBuild
		);
		explorerCoord: ProjectExplorerCoordinator(
			provider: fileTreeProvider,
			onOpenFile: local Function(String is filePath){
				editorCoord:openFile(filePath: filePath);
			}
		);
		local AppSettings is initCfg: settingsCoord:current();
		settingsCoord:setCallbacks(
			onAppearance: local Function(ThemePreset is preset, Float is basePt, Float is zoomFactor, Float is _docDelta){
				:host:applyAppearance(preset: preset, baseTextPt: basePt, uiScaleFactor: zoomFactor);
			},
			onEditorDefaults: local Function(Boolean is mono, Boolean is wrap, Boolean is lineNums, Int is limit){
				editorCoord:applyEditorDefaults(mono: mono, wrap: wrap, lineNums: lineNums, limit: limit);
			},
			onShowHidden: local Function(Boolean is showHidden){
				explorerCoord:setShowHidden(next: showHidden);
			}
		);
		host:applyAppearance(preset: initCfg:themePreset, baseTextPt: initCfg:baseTextPt, uiScaleFactor: initCfg:zoomFactor());
		editorCoord:applyEditorDefaults(mono: initCfg:defaultMonospace, wrap: initCfg:defaultWrap, lineNums: initCfg:defaultLineNumbers, limit: initCfg:undoLimit);
		explorerCoord:setShowHidden(next: initCfg:defaultShowHidden);
		docsCoord: DocsCoordinator(
			host: host,
			spawnTask: spawnTask,
			enableWorker: enableWorkers,
			onOpenDocsTab: local Function(String is _title){
				editorCoord:openToolTab(kind: EditorPageKind:DOCS, title: 'Docs');
			}
		);
		propsCoord: ProjectPropsCoordinator(
			manifestStore: manifestStore,
			host: host,
			onNameSaved: local Function(String is newName){
				state:activeProjectName: newName;
				titleEm:emit(value: "{{IdeConstants:APP_TITLE}} — {{newName}}");
				runCoord:refreshEntryPoints();
			}
		);
		wizardCoord: WizardCoordinator(
			inspector: inspector,
			scaffolder: scaffolder,
			host: host,
			onOpenPicker: local Function(DirBrowseMode is mode, Boolean is dirMode, String is title){
				openPicker(mode: mode, dirMode: dirMode, saveMode: false, title: title);
			},
			onProjectCreated: local Function(String is dirPath){
				activateProject(dirPath: dirPath);
			},
			onExitWizard: local Function(){
				closeProject();
			}
		);
		state:setRecent(paths: :recentStore:loadRecent());
		syncEmitters();
	}

	local Function is refreshDebugDecorations(){
		local String is curPath: editorCoord:currentActiveFilePath();
		editorCoord:clearGutterIcons();
		if { curPath != '' } then {
			local Array of Int is bps: debugCoord:breakpointsForFile(file: curPath);
			times bps:length() { (Int is i)
				local Int is ln0: bps:get(index: i) - 1;
				if { ln0 >= 0 } then {
					editorCoord:setGutterIcon(line: ln0, svg: IdeIcons:shared:breakpointSvg, tintColor: 4293216333);
				}
			}
		}
		if { curPath != '' && curPath == debugCoord:currentActiveFile() && debugCoord:currentActiveLine() > 0 } then {
			local Int is act0: debugCoord:currentActiveLine() - 1;
			editorCoord:setGutterIcon(line: act0, svg: IdeIcons:shared:debugArrowSvg, tintColor: 4294945280);
			editorCoord:setDebugLineHighlight(line: act0, r: 255, g: 170, b: 0, a: 55);
		} else {
			editorCoord:clearDebugLineHighlight();
		}
	}

	local Function is persistDebugState(){
		local String is projDir: state:activeProjectDir;
		if { projDir == '' } then { return; }
		local ProjectSettings is ps: projSettingsStore:load(projectDir: projDir);
		ps:breakpoints: debugCoord:exportBreakpointSpecs();
		ps:watches: debugCoord:exportWatches();
		projSettingsStore:save(projectDir: projDir, settings: ps);
	}

	local Function is initBuildAndRunCoords(
		IParserService is parserService,
		IProjectSettingsStore is settingsStore,
		IBuildServicePort is buildService,
		IAppRunnerPort is appRunner,
		IDebugSessionPort is debugSession,
		Function is spawnTask,
		Boolean is enableWorkers,
		Boolean is useHeadlessBuild
	){
		lintCoord: LintCoordinator(
			host: host,
			spawnTask: spawnTask,
			enableWorker: enableWorkers,
			onOpenLocation: local Function(String is file, Int is _line){
				editorCoord:openFile(filePath: file);
			}
		);
		testCoord: TestCoordinator(
			host: host,
			spawnTask: spawnTask,
			enableWorker: enableWorkers,
			onOpenLocation: local Function(String is file, Int is _line){
				editorCoord:openFile(filePath: file);
			}
		);
		debugCoord: DebugCoordinator(
			session: debugSession,
			host: host,
			onJumpToLocation: local Function(String is file, Int is _line){
				editorCoord:openFile(filePath: file);
				refreshDebugDecorations();
			},
			onClearHighlight: local Function(){
				editorCoord:clearDebugLineHighlight();
			},
			onBreakpointsChanged: local Function(){
				refreshDebugDecorations();
			},
			onDebugStateChanged: local Function(){
				persistDebugState();
			}
		);
		runMonCoord: RunMonitorCoordinator(
			runner: appRunner,
			host: host,
			onRestart: local Function(BuildLaunchPlan is plan){
				launchBuiltArtifact(plan: plan);
			},
			onStopExternal: local Function(){
				closeTheoWindow();
			}
		);
		buildCoord: BuildCoordinator(
			service: buildService,
			host: host,
			onOpenDiagnostic: local Function(String is file, Int is _line){
				editorCoord:openFile(filePath: file);
			},
			onBuildComplete: local Function(Boolean is ok, BuildLaunchPlan is plan){
				if { pendingDebugLaunch } then {
					pendingDebugLaunch: false;
					if { ok } then {
						layoutCoord:activateTool(toolId: 'debug');
						debugCoord:startPlan(plan: plan);
					}
					return;
				}
				if { ok && plan:launchAfterBuild } then {
					launchBuiltArtifact(plan: plan);
				}
			},
			onRequestBuild: local Function(){
				runCoord:triggerCommand(kind: RunCommandKind:BUILD, useOverride: true);
			}
		);
		runCoord: RunCoordinator(
			parserService: parserService,
			settingsStore: settingsStore,
			host: host,
			onOpenPicker: local Function(DirBrowseMode is mode, Boolean is dirMode, String is title){
				openPicker(mode: mode, dirMode: dirMode, saveMode: false, title: title);
			},
			onLaunchInTerminal: local Function(String is title, String is cmd, String is cwd){
				layoutCoord:activateTool(toolId: 'terminals');
				terminalsCoord:openCommandTab(title: title, command: cmd, cwd: cwd);
			},
			onStartBuildPlan: local Function(BuildLaunchPlan is plan){
				layoutCoord:activateTool(toolId: 'build');
				buildCoord:startPlan(plan: plan);
			},
			useBuildService: useHeadlessBuild,
			onConfirmUnsaved: local Function(RunCommandKind is kind, Boolean is useOverride){
				editorCoord:promptUnsavedForRun(kind: kind, useOverride: useOverride);
			},
			hasDirtyDocs: local Function of Boolean(){
				return editorCoord:hasAnyDirty();
			}
		);
		editorCoord:setRunCallbacks(
			onRunConfirmed: local Function(RunCommandKind is kind, Boolean is useOverride){
				runCoord:executeLaunch(kind: kind, useOverride: useOverride);
			},
			onFileSaved: local Function(String is path){
				if { path:toLower():endsWith(suffix: '.spec') } then {
					runCoord:refreshEntryPoints();
				}
			}
		);
	}

	replace Function of IWizardCoordinator is wizard(){ return wizardCoord; }
	replace Function of IProjectPropsCoordinator is projectProps(){ return propsCoord; }
	replace Function of IProjectExplorerCoordinator is projectExplorer(){ return explorerCoord; }
	replace Function of IWorkspaceLayoutCoordinator is workspaceLayout(){ return layoutCoord; }
	replace Function of IEditorCoordinator is editor(){ return editorCoord; }
	replace Function of IRunCoordinator is run(){ return runCoord; }
	replace Function of IBuildCoordinator is build(){ return buildCoord; }
	replace Function of IRunMonitorCoordinator is runMonitor(){ return runMonCoord; }
	replace Function of IDebugCoordinator is debug(){ return debugCoord; }
	replace Function of ILintCoordinator is lint(){ return lintCoord; }
	replace Function of ITestCoordinator is tests(){ return testCoord; }
	replace Function of ITerminalsCoordinator is terminals(){ return terminalsCoord; }

	replace Function is startDebug(){
		local BuildLaunchPlan is plan: runCoord:buildDebugPlan();
		if { plan:buildCommand == '' } then { return; }
		pendingDebugLaunch: true;
		debugCoord:markBuilding();
		layoutCoord:activateTool(toolId: 'build');
		buildCoord:startPlan(plan: plan);
	}

	local Function is closeTheoWindow(){
		if { theoWinActive } then {
			theoWinActive: false;
			theoWinSession:shutdown();
			host:closeTerminalWindow();
		}
		if { theoTabId >= 0 } then {
			local Int is targetId: theoTabId;
			theoTabId: -1;
			times terminalsCoord:tabCount() { (Int is i)
				if { terminalsCoord:tabIdAt(idx: i) == targetId } then {
					terminalsCoord:closeTab(idx: i);
					return;
				}
			}
		}
	}

	local Function is launchBuiltArtifact(BuildLaunchPlan is plan){
		local LaunchMode is eff: plan:effectiveLaunchMode();
		if { eff == LaunchMode:GUI } then {
			layoutCoord:activateTool(toolId: 'run');
			runMonCoord:launchGui(plan: plan);
			return;
		}
		if { eff == LaunchMode:TERMINAL_WINDOW } then {
			closeTheoWindow();
			local Function of IPtyPort() is factory: ptyFactoryFn;
			theoWinSession: TerminalSessionCoordinator(ptyPort: factory(), host: host);
			local Boolean is ok: theoWinSession:startDirect(command: plan:binaryPath, args: plan:programArgs, cwd: plan:workingDir);
			if { ok } then {
				theoWinActive: true;
				host:openTerminalWindow(title: plan:title, session: theoWinSession, onClosed: local Function(){
					theoWinActive: false;
					theoWinSession:shutdown();
				});
				layoutCoord:activateTool(toolId: 'run');
				runMonCoord:attachTheo(plan: plan, pid: theoWinSession:childPid(), modeHint: IdeStrings:RUN_MON_THEO_WINDOW_HINT);
			}
			return;
		}
		layoutCoord:activateTool(toolId: 'terminals');
		if { plan:appKind == AppKind:THEO_TUI } then {
			closeTheoWindow();
			local Int is pid: terminalsCoord:openDirectTab(title: plan:title, binaryPath: plan:binaryPath, args: plan:programArgs, cwd: plan:workingDir);
			if { terminalsCoord:tabCount() > 0 } then {
				theoTabId: terminalsCoord:tabIdAt(idx: terminalsCoord:tabCount() - 1);
			}
			layoutCoord:activateTool(toolId: 'run');
			runMonCoord:attachTheo(plan: plan, pid: pid, modeHint: IdeStrings:RUN_MON_THEO_TAB_HINT);
			return;
		}
		local Array of String is parts: Array([RunCommandBuilder:quoteArg(arg: plan:binaryPath)]);
		times plan:programArgs:length() { (Int is i)
			parts:add(item: RunCommandBuilder:quoteArg(arg: plan:programArgs:get(index: i)));
		}
		terminalsCoord:openCommandTab(title: plan:title, command: parts:join(separator: ' '), cwd: plan:workingDir);
	}

	replace Function of ISettingsCoordinator is settings(){ return settingsCoord; }

	replace Function of IDocsCoordinator is docs(){ return docsCoord; }

	replace Function is openSettings(){
		editorCoord:openToolTab(kind: EditorPageKind:SETTINGS, title: 'Settings');
	}

	## Attaches the concrete [IEditorHost] adapter to the underlying [EditorCoordinator].
	replace Function is bindEditorHost(IEditorHost is editorHost){
		editorCoord:bindHost(host: editorHost);
		editorCoord:setOnGutterClick(action: local Function(Int is line0){
			local String is file: editorCoord:currentActiveFilePath();
			if { file != '' } then {
				debugCoord:toggleBreakpoint(file: file, line: line0 + 1);
			}
		});
		refreshDebugDecorations();
	}

	## Non-blockingly drains background parser, build, run-monitor, and PTY queues on the UI thread before rendering.
	Function of Boolean is drainBackgroundWork(){
		runCoord:drainParserResults();
		buildCoord:pollEvents();
		runMonCoord:pollMonitor();
		debugCoord:pollSnapshots();
		lintCoord:pollResults();
		testCoord:pollResults();
		docsCoord:pollResults();
		drainFileWatchEvents();
		if { theoWinActive } then {
			if { theoWinSession:poll() } then {
				host:syncTerminalWindow();
			}
			if { theoWinSession:isExited() } then {
				closeTheoWindow();
			}
		}
		return terminalsCoord:pollAll();
	}

	replace Function of TextEmitter is activeRoute(){ return routeEm; }
	replace Function of TextEmitter is projectTitle(){ return titleEm; }
	replace Function of TextEmitter is activeProjectDir(){ return projectDirEm; }
	replace Function of StringListEmitter is recentProjects(){ return recentEm; }
	replace Function of BoolEmitter is hasRecentProjects(){ return hasRecentEm; }
	replace Function of BoolEmitter is noRecentProjects(){ return noRecentEm; }
	replace Function of TextEmitter is statusText(){ return statusEm; }
	replace Function of BoolEmitter is aboutOpen(){ return aboutOpenEm; }
	replace Function of BoolEmitter is folderDialogOpen(){ return folderDialogOpenEm; }
	replace Function of BoolEmitter is folderDialogDirMode(){ return folderDialogDirModeEm; }
	replace Function of BoolEmitter is folderDialogSaveMode(){ return folderDialogSaveModeEm; }
	replace Function of TextEmitter is folderDialogTitle(){ return folderDialogTitleEm; }

	local Function is setDirBrowseMode(DirBrowseMode is mode){
		dirBrowseLock:lock();
		dirBrowseMode: mode;
		dirBrowseLock:unlock();
	}

	local Function of DirBrowseMode is takeDirBrowseMode(){
		dirBrowseLock:lock();
		local DirBrowseMode is cur: dirBrowseMode;
		dirBrowseMode: DirBrowseMode:OPEN_PROJECT;
		dirBrowseLock:unlock();
		return cur;
	}

	local Function of DirBrowseMode is currentDirBrowseMode(){
		dirBrowseLock:lock();
		local DirBrowseMode is cur: dirBrowseMode;
		dirBrowseLock:unlock();
		return cur;
	}

	local Function is openPicker(DirBrowseMode is mode, Boolean is dirMode, Boolean is saveMode, String is title){
		folderIconCache:clear();
		setDirBrowseMode(mode: mode);
		folderDialogDirModeEm:emit(value: dirMode);
		folderDialogSaveModeEm:emit(value: saveMode);
		folderDialogTitleEm:emit(value: title);
		folderDialogOpenEm:emit(value: true);
		host:requestUiRedraw();
	}

	local Function is drainFileWatchEvents(){
		local Array of FileWatchEvent is evs: fileWatcher:drainEvents();
		if { evs:length() == 0 } then { return; }
		local Boolean is needTreeRefresh: false;
		local Boolean is needManifestReload: false;
		local Boolean is needEntryRescan: false;
		times evs:length() { (Int is i)
			local String is p: evs:get(index: i):path;
			needTreeRefresh: true;
			editorCoord:notifyExternalFileChange(filePath: p);
			if { p:endsWith(suffix: '.json') } then {
				needManifestReload: true;
				needEntryRescan: true;
			} else if { p:endsWith(suffix: '.spec') } then {
				needEntryRescan: true;
			}
		}
		if { needTreeRefresh } then { explorerCoord:refresh(); }
		if { needManifestReload && state:activeProjectDir != '' } then {
			propsCoord:reloadIfClean(dirPath: state:activeProjectDir);
		}
		if { needEntryRescan && state:activeProjectDir != '' } then {
			runCoord:refreshEntryPoints();
		}
	}

	local Function is activateProject(String is dirPath){
		local String is clean: IdeState:normalizeDirPath(dirPath: dirPath);
		if { clean == '' } then { return; }
		state:openProject(dirPath: clean);
		propsCoord:loadForProject(dirPath: clean);
		explorerCoord:setActiveDir(dirPath: clean);
		terminalsCoord:setDefaultCwd(dirPath: clean);
		runCoord:setActiveProject(dirPath: clean);
		lintCoord:setProjectDir(dirPath: clean);
		testCoord:setProjectDir(dirPath: clean);
		docsCoord:setProjectDir(dirPath: clean);
		fileWatcher:start(rootDir: clean);
		local ProjectSettings is ps: projSettingsStore:load(projectDir: clean);
		debugCoord:loadPersistedState(bpSpecs: ps:breakpoints, savedWatches: ps:watches);
		recentStore:saveRecent(paths: state:recentProjects);
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is requestOpenProject(){
		openPicker(mode: DirBrowseMode:OPEN_PROJECT, dirMode: true, saveMode: false, title: 'Open or Create Spec Project Directory');
	}

	replace Function is requestNewProject(){
		setDirBrowseMode(mode: DirBrowseMode:OPEN_PROJECT);
		wizardCoord:prepareForDirectory(dirPath: '');
		state:enterWizard();
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is onFolderDialogSelect(Array of String is paths){
		local DirBrowseMode is mode: takeDirBrowseMode();
		host:postUi(action: local Function(){
			folderDialogOpenEm:emit(value: false);
			if { paths:length() > 0 } then {
				local String is picked: paths:get(index: 0);
				match mode when [
					DirBrowseMode:WIZARD_DIR: { wizardCoord:setTargetDir(dirPath: picked); },
					DirBrowseMode:CUSTOM_STDLIB: {
						wizardCoord:setUseDefaultStdlib(useDefault: false);
						wizardCoord:setCustomStdlibPath(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:SPECLINT: {
						wizardCoord:setSpeclintPath(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:SPECUNIT: {
						wizardCoord:setSpecunitPath(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:COMPILER: {
						wizardCoord:setCompilerPath(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:SPEC_SOURCE: {
						wizardCoord:setUseSpecSource(enabled: true);
						wizardCoord:setSpecSourcePath(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:SAVE_AS: {
						editorCoord:completeSaveAs(targetPath: picked);
					},
					DirBrowseMode:RUN_WORKDIR: {
						runCoord:setEditWorkingDir(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:RUN_COMPILER: {
						runCoord:setEditCustomCompiler(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:RUN_LINTER: {
						runCoord:setEditCustomLinter(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:OPEN_PROJECT: { openProjectDir(dirPath: picked); }
				]
			}
		});
	}

	replace Function is onFolderDialogCancel(){
		setDirBrowseMode(mode: DirBrowseMode:OPEN_PROJECT);
		host:postUi(action: local Function(){
			folderDialogOpenEm:emit(value: false);
		});
	}

	replace Function is openProjectDir(String is dirPath){
		local String is clean: IdeState:normalizeDirPath(dirPath: dirPath);
		if { clean == '' } then { return; }
		local ProjectKind is kind: inspector:inspectDirectory(dirPath: clean);
		if { kind == ProjectKind:SPEC_PROJECT } then {
			activateProject(dirPath: clean);
			return;
		}
		if { kind == ProjectKind:INITIALIZABLE_DIR } then {
			wizardCoord:prepareForDirectory(dirPath: clean);
			state:enterWizard();
			syncEmitters();
			host:requestUiRedraw();
			return;
		}
		local String is err: inspector:validateDirectory(dirPath: clean);
		statusEm:emit(value: err);
		host:requestUiRedraw();
	}

	replace Function is openRecentAt(Int is idx){
		if { idx < 0 || idx >= state:recentProjects:length() } then { return; }
		openProjectDir(dirPath: state:recentProjects:get(index: idx));
	}

	replace Function is removeRecentProject(String is dirPath){
		if { state:removeRecent(dirPath: dirPath) } then {
			recentStore:saveRecent(paths: state:recentProjects);
			syncEmitters();
			host:requestUiRedraw();
		}
	}

	replace Function is removeRecentAt(Int is idx){
		if { idx < 0 || idx >= state:recentProjects:length() } then { return; }
		removeRecentProject(dirPath: state:recentProjects:get(index: idx));
	}

	local Function is finishCloseProject(){
		fileWatcher:stop();
		state:closeProject();
		propsCoord:clear();
		explorerCoord:setActiveDir(dirPath: '');
		buildCoord:cancelBuild();
		runMonCoord:stopApp();
		closeTheoWindow();
		terminalsCoord:closeAllTabs();
		terminalsCoord:setDefaultCwd(dirPath: '');
		runCoord:setActiveProject(dirPath: '');
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is closeProject(){
		editorCoord:requestCloseProject();
	}

	replace Function is requestQuit(){
		editorCoord:requestQuit();
	}

	replace Function is openAbout(){ aboutOpenEm:emit(value: true); host:requestUiRedraw(); }
	replace Function is closeAbout(){ aboutOpenEm:emit(value: false); host:requestUiRedraw(); }

	replace Function of String is folderIconSvg(String is dirPath){
		if { folderIconCache:has(key: dirPath) } then {
			return folderIconCache:get(key: dirPath, default: '');
		}
		local String is svg: if({ inspector:isSpecProject(dirPath: dirPath) }, {
			IdeIcons:shared:specProjectFolderSvg
		}, {
			''
		});
		folderIconCache:set(key: dirPath, value: svg);
		return svg;
	}

	replace Function of String is validateProjectDir(String is dirPath){
		local DirBrowseMode is mode: currentDirBrowseMode();
		if { mode == DirBrowseMode:CUSTOM_STDLIB
			|| mode == DirBrowseMode:SPEC_SOURCE
			|| mode == DirBrowseMode:SAVE_AS
			|| mode == DirBrowseMode:RUN_WORKDIR
			|| mode == DirBrowseMode:RUN_COMPILER
			|| mode == DirBrowseMode:RUN_LINTER } then {
			return '';
		}
		return inspector:validateDirectory(dirPath: dirPath);
	}

	## Resets outbound host references and stops background services during teardown.
	Function is destroy(){
		fileWatcher:stop();
		parserService:stop();
		buildCoord:destroy();
		runMonCoord:destroy();
		debugCoord:destroy();
		lintCoord:destroy();
		testCoord:destroy();
		docsCoord:destroy();
		settingsCoord:destroy();
		closeTheoWindow();
		terminalsCoord:destroy();
		runCoord:destroy();
		host: NoOpIdeHost();
		editorCoord:destroy();
		explorerCoord:destroy();
		layoutCoord:destroy();
		propsCoord:destroy();
		wizardCoord:destroy();
	}

	local Function is syncEmitters(){
		local String is routeName: 'welcome';
		match state:screen when [
			IdeScreen:WELCOME: { routeName: 'welcome'; },
			IdeScreen:WIZARD: { routeName: 'wizard'; },
			IdeScreen:WORKSPACE: { routeName: 'workspace'; }
		]
		routeEm:emit(value: routeName);
		local String is title: if({ state:activeProjectName != '' }, {
			"{{IdeConstants:APP_TITLE}} — {{state:activeProjectName}}"
		}, {
			IdeConstants:APP_TITLE
		});
		titleEm:emit(value: title);
		projectDirEm:emit(value: state:activeProjectDir);
		local [String] is recList: [];
		times state:recentProjects:length() { (Int is i)
			recList:push(item: state:recentProjects:get(index: i));
		}
		recentEm:emit(value: recList);
		local Boolean is hasRec: state:recentProjects:length() > 0;
		hasRecentEm:emit(value: hasRec);
		noRecentEm:emit(value: !hasRec);
		statusEm:emit(value: '');
	}
}
