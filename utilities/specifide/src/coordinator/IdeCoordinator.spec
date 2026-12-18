#! Package specifide:coordinator
#! Slim root CIMV coordinator for `specifide`, composing feature coordinators and shell navigation.

## Root coordinator implementing [IIdeCoordinator] over [IdeState] and injected ports.
Class of IIdeCoordinator is IdeCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'sys', SpinLock],
		['specifide', 'model', [DirBrowseMode, IdeScreen, IdeState, ProjectKind]],
		['specifide', 'coordinator', [ProjectExplorerCoordinator, ProjectPropsCoordinator, WizardCoordinator, WorkspaceLayoutCoordinator]],
		['specifide', 'coordinator', 'interfaces', [
			IAppConfigStore, IFileTreeProvider, IIdeCoordinator, IIdeHost,
			IProjectExplorerCoordinator, IProjectInspector, IProjectManifestStore,
			IProjectPropsCoordinator, IProjectScaffolderPort, IRecentStore,
			IWizardCoordinator, IWorkspaceLayoutCoordinator,
			InMemoryAppConfigStore, InMemoryFileTreeProvider, InMemoryProjectInspector,
			InMemoryProjectManifestStore, InMemoryProjectScaffolderPort, InMemoryRecentStore, NoOpIdeHost
		]],
		['specifide', 'util', [IdeConstants, IdeIcons]]
	];

	local IdeState is state: ();
	local IRecentStore is recentStore: InMemoryRecentStore();
	local IProjectInspector is inspector: InMemoryProjectInspector();
	local IIdeHost is host: NoOpIdeHost();

	local WizardCoordinator is wizardCoord;
	local ProjectPropsCoordinator is propsCoord;
	local ProjectExplorerCoordinator is explorerCoord;
	local WorkspaceLayoutCoordinator is layoutCoord;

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
	local TextEmitter is folderDialogTitleEm: (initial: 'Open or Create Spec Project Directory');
	local DirBrowseMode is dirBrowseMode: DirBrowseMode:OPEN_PROJECT;
	local SpinLock is dirBrowseLock: ();
	local StringListEmitter is editorTabTitlesEm: ();
	local IntEmitter is activeEditorTabEm: (initial: 0);

	## Initializes [IdeCoordinator] with injected outbound ports.
	replace Function is init(
		IRecentStore is recentStore: InMemoryRecentStore(),
		IAppConfigStore is configStore: InMemoryAppConfigStore(),
		IProjectInspector is inspector: InMemoryProjectInspector(),
		IProjectManifestStore is manifestStore: InMemoryProjectManifestStore(),
		IFileTreeProvider is fileTreeProvider: InMemoryFileTreeProvider(),
		IProjectScaffolderPort is scaffolder: InMemoryProjectScaffolderPort(),
		IIdeHost is host: NoOpIdeHost()
	){
		:recentStore: recentStore;
		:inspector: inspector;
		:host: host;
		layoutCoord: WorkspaceLayoutCoordinator(configStore: configStore, host: host);
		explorerCoord: ProjectExplorerCoordinator(provider: fileTreeProvider);
		propsCoord: ProjectPropsCoordinator(
			manifestStore: manifestStore,
			host: host,
			onNameSaved: local Function(String is newName){
				state:activeProjectName: newName;
				titleEm:emit(value: "{{IdeConstants:APP_TITLE}} — {{newName}}");
			}
		);
		wizardCoord: WizardCoordinator(
			inspector: inspector,
			scaffolder: scaffolder,
			host: host,
			onOpenPicker: local Function(DirBrowseMode is mode, Boolean is dirMode, String is title){
				openPicker(mode: mode, dirMode: dirMode, title: title);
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

	replace Function of IWizardCoordinator is wizard(){ return wizardCoord; }
	replace Function of IProjectPropsCoordinator is projectProps(){ return propsCoord; }
	replace Function of IProjectExplorerCoordinator is projectExplorer(){ return explorerCoord; }
	replace Function of IWorkspaceLayoutCoordinator is workspaceLayout(){ return layoutCoord; }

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

	local Function is openPicker(DirBrowseMode is mode, Boolean is dirMode, String is title){
		setDirBrowseMode(mode: mode);
		folderDialogDirModeEm:emit(value: dirMode);
		folderDialogTitleEm:emit(value: title);
		folderDialogOpenEm:emit(value: true);
		host:requestUiRedraw();
	}

	local Function is activateProject(String is dirPath){
		local String is clean: IdeState:normalizeDirPath(dirPath: dirPath);
		if { clean == '' } then { return; }
		state:openProject(dirPath: clean);
		propsCoord:loadForProject(dirPath: clean);
		explorerCoord:setActiveDir(dirPath: clean);
		recentStore:saveRecent(paths: state:recentProjects);
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is requestOpenProject(){
		openPicker(mode: DirBrowseMode:OPEN_PROJECT, dirMode: true, title: 'Open or Create Spec Project Directory');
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
					DirBrowseMode:SPECBUILD: {
						wizardCoord:setSpecbuildPath(value: picked);
						host:requestUiRedraw();
					},
					DirBrowseMode:SPEC_SOURCE: {
						wizardCoord:setUseSpecSource(enabled: true);
						wizardCoord:setSpecSourcePath(value: picked);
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

	replace Function is closeProject(){
		state:closeProject();
		propsCoord:clear();
		explorerCoord:setActiveDir(dirPath: '');
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is requestQuit(){ host:requestExit(); }
	replace Function is openAbout(){ aboutOpenEm:emit(value: true); host:requestUiRedraw(); }
	replace Function is closeAbout(){ aboutOpenEm:emit(value: false); host:requestUiRedraw(); }

	replace Function of String is folderIconSvg(String is dirPath){
		if { inspector:isSpecProject(dirPath: dirPath) } then {
			return IdeIcons:shared:specProjectFolderSvg;
		}
		return '';
	}

	replace Function of String is validateProjectDir(String is dirPath){
		local DirBrowseMode is mode: currentDirBrowseMode();
		if { mode == DirBrowseMode:CUSTOM_STDLIB || mode == DirBrowseMode:SPEC_SOURCE } then {
			return '';
		}
		return inspector:validateDirectory(dirPath: dirPath);
	}

	replace Function of StringListEmitter is editorTabTitles(){ return editorTabTitlesEm; }
	replace Function of IntEmitter is activeEditorTabIndex(){ return activeEditorTabEm; }
	replace Function is selectEditorTab(Int is idx){ activeEditorTabEm:emit(value: idx); }
	replace Function is closeEditorTab(Int is _idx){ host:requestUiRedraw(); }

	## Resets outbound host references during application teardown.
	Function is destroy(){
		host: NoOpIdeHost();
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
