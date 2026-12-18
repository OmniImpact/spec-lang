#! Package specifide:coordinator
#! Main CIMV coordinator for `specifide` managing navigation, recent projects, and project validation.

## Coordinator implementing [IIdeCoordinator] over [IdeState] and injected ports.
Class of IIdeCoordinator is IdeCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode],
		['specifide', 'model', [IdeScreen, IdeState, ProjectKind, ProjectProps, ProjectTemplate, WizardConfig, WizardStep]],
		['specifide', 'coordinator', 'interfaces', [
			IIdeCoordinator, IIdeHost, IProjectInspector, IProjectScaffolderPort, IRecentStore,
			InMemoryProjectInspector, InMemoryProjectScaffolderPort, InMemoryRecentStore, NoOpIdeHost
		]],
		['specifide', 'util', [IdeConstants, ProjectTemplateGenerator, WizardTreeMapper]]
	];

	local IdeState is state: ();
	local WizardConfig is wizardCfg: ();
	local ProjectProps is activeProps: ();
	local ProjectProps is savedProps: ();
	local IRecentStore is recentStore: InMemoryRecentStore();
	local IProjectInspector is inspector: InMemoryProjectInspector();
	local IProjectScaffolderPort is scaffolder: InMemoryProjectScaffolderPort();
	local IIdeHost is host: NoOpIdeHost();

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
	local Int is dirBrowseMode: 0;

	local TextEmitter is wizStepRouteEm: (initial: 'directory');
	local TextEmitter is wizStepTitleEm: (initial: '1. Select Project Directory');
	local TextEmitter is wizNextLabelEm: (initial: 'Continue');
	local TextEmitter is wizErrorEm: (initial: '');
	local TextEmitter is wizTargetDirEm: (initial: '');
	local TextEmitter is wizNameEm: (initial: '');
	local TextEmitter is wizVersionEm: (initial: '0.1.0');
	local TextEmitter is wizDescEm: (initial: '');
	local TextEmitter is wizCategoryEm: (initial: 'Utility');
	local IntEmitter is wizScalingEm: (initial: 0);
	local TextEmitter is wizDefStdlibLabelEm: (initial: 'Default Standard Library (Not found)');
	local BoolEmitter is wizHasDefStdlibEm: (initial: false);
	local BoolEmitter is wizUseDefStdlibEm: (initial: false);
	local BoolEmitter is wizUseCustomStdlibEm: (initial: true);
	local TextEmitter is wizCustomStdlibEm: (initial: '');
	local BoolEmitter is wizStbEm: (initial: false);
	local BoolEmitter is wizMiniaudioEm: (initial: false);
	local BoolEmitter is wizFfmpegEm: (initial: false);
	local TextEmitter is wizLintEm: (initial: '');
	local TextEmitter is wizUnitEm: (initial: '');
	local TextEmitter is wizBuildEm: (initial: '');
	local BoolEmitter is wizUseSourceEm: (initial: false);
	local TextEmitter is wizSourcePathEm: (initial: '');
	local IntEmitter is wizTmplIdxEm: (initial: 1);
	local TextEmitter is wizTmplDescEm: (initial: '');
	local TextEmitter is wizSummaryEm: (initial: '');
	local StringListEmitter is editorTabTitlesEm: ();
	local IntEmitter is activeEditorTabEm: (initial: 0);
	local String is toolbarLayoutJson: '';
	local BoolEmitter is projPropsVisibleEm: (initial: true);
	local TextEmitter is projPropsManifestFileEm: (initial: '');
	local TextEmitter is projPropsNameEm: (initial: '');
	local TextEmitter is projPropsVersionEm: (initial: '0.1.0');
	local TextEmitter is projPropsDescEm: (initial: '');
	local TextEmitter is projPropsCategoryEm: (initial: '');
	local IntEmitter is projPropsScalingEm: (initial: 0);
	local TextEmitter is projPropsStatusEm: (initial: '');
	local BoolEmitter is projPropsDirtyEm: (initial: false);
	local BoolEmitter is projPropsNameDirtyEm: (initial: false);
	local BoolEmitter is projPropsVersionDirtyEm: (initial: false);
	local BoolEmitter is projPropsDescDirtyEm: (initial: false);
	local BoolEmitter is projPropsCategoryDirtyEm: (initial: false);
	local BoolEmitter is projPropsScalingDirtyEm: (initial: false);

	## Initializes [IdeCoordinator] with [recentStore], [inspector], [scaffolder], and [host].
	replace Function is init(
		IRecentStore is recentStore: InMemoryRecentStore(),
		IProjectInspector is inspector: InMemoryProjectInspector(),
		IProjectScaffolderPort is scaffolder: InMemoryProjectScaffolderPort(),
		IIdeHost is host: NoOpIdeHost()
	){
		:recentStore: recentStore;
		:inspector: inspector;
		:scaffolder: scaffolder;
		:host: host;
		state:setRecent(paths: :recentStore:loadRecent());
		toolbarLayoutJson: :recentStore:loadToolbarLayout();
		projPropsVisibleEm:emit(value: :recentStore:loadProjectPropsVisible());
		syncEmitters();
		syncWizardEmitters();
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
	replace Function of TextEmitter is folderDialogTitle(){ return folderDialogTitleEm; }

	local Function is openPicker(Int is mode, Boolean is dirMode, String is title){
		dirBrowseMode: mode;
		folderDialogDirModeEm:emit(value: dirMode);
		folderDialogTitleEm:emit(value: title);
		folderDialogOpenEm:emit(value: true);
		host:requestUiRedraw();
	}

	replace Function is requestOpenProject(){
		openPicker(mode: 0, dirMode: true, title: 'Open or Create Spec Project Directory');
	}

	replace Function is requestNewProject(){
		dirBrowseMode: 0;
		scaffolder:prepareWizardConfig(cfg: wizardCfg, dirPath: '');
		state:enterWizard();
		syncEmitters();
		syncWizardEmitters();
		host:requestUiRedraw();
	}

	replace Function is browseWizardDir(){
		openPicker(mode: 1, dirMode: true, title: 'Select Project Directory');
	}

	replace Function is browseCustomStdlib(){
		openPicker(mode: 2, dirMode: true, title: 'Select Standard Library Directory');
	}

	replace Function is browseSpeclint(){
		openPicker(mode: 3, dirMode: false, title: 'Select speclint Binary');
	}

	replace Function is browseSpecunit(){
		openPicker(mode: 4, dirMode: false, title: 'Select specunit Binary');
	}

	replace Function is browseSpecbuild(){
		openPicker(mode: 5, dirMode: false, title: 'Select specbuild Binary');
	}

	replace Function is browseSpecSource(){
		openPicker(mode: 6, dirMode: true, title: 'Select Spec Source Repository Directory');
	}

	replace Function is setWizardTargetDir(String is dirPath){
		local String is clean: IdeState:normalizeDirPath(dirPath: dirPath);
		if { clean == '' } then {
			scaffolder:prepareWizardConfig(cfg: wizardCfg, dirPath: '');
		} else {
			scaffolder:prepareWizardConfig(cfg: wizardCfg, dirPath: clean);
		}
		syncWizardEmitters();
		host:requestUiRedraw();
	}

	replace Function is onFolderDialogSelect(Array of String is paths){
		local Int is mode: dirBrowseMode;
		dirBrowseMode: 0;
		host:postUi(action: local Function(){
			folderDialogOpenEm:emit(value: false);
			if { paths:length() > 0 } then {
				local String is picked: paths:get(index: 0);
				match [
					{ mode == 1 }: { setWizardTargetDir(dirPath: picked); },
					{ mode == 2 }: {
						setWizardUseDefaultStdlib(useDefault: false);
						setWizardCustomStdlibPath(value: picked);
						wizCustomStdlibEm:emit(value: picked);
						host:requestUiRedraw();
					},
					{ mode == 3 }: {
						setWizardSpeclintPath(value: picked);
						wizLintEm:emit(value: picked);
						host:requestUiRedraw();
					},
					{ mode == 4 }: {
						setWizardSpecunitPath(value: picked);
						wizUnitEm:emit(value: picked);
						host:requestUiRedraw();
					},
					{ mode == 5 }: {
						setWizardSpecbuildPath(value: picked);
						wizBuildEm:emit(value: picked);
						host:requestUiRedraw();
					},
					{ mode == 6 }: {
						setWizardUseSpecSource(enabled: true);
						setWizardSpecSourcePath(value: picked);
						wizSourcePathEm:emit(value: picked);
						host:requestUiRedraw();
					},
					else: { openProjectDir(dirPath: picked); }
				]
			}
		});
	}

	replace Function is onFolderDialogCancel(){
		dirBrowseMode: 0;
		host:postUi(action: local Function(){
			folderDialogOpenEm:emit(value: false);
		});
	}

	replace Function is openProjectDir(String is dirPath){
		local String is clean: IdeState:normalizeDirPath(dirPath: dirPath);
		if { clean == '' } then { return; }
		local ProjectKind is kind: inspector:inspectDirectory(dirPath: clean);
		if { kind == ProjectKind:SPEC_PROJECT } then {
			state:openProject(dirPath: clean);
			loadActiveProjectProps();
			recentStore:saveRecent(paths: state:recentProjects);
			syncEmitters();
			host:requestUiRedraw();
			return;
		}
		if { kind == ProjectKind:INITIALIZABLE_DIR } then {
			scaffolder:prepareWizardConfig(cfg: wizardCfg, dirPath: clean);
			state:enterWizard();
			syncEmitters();
			syncWizardEmitters();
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
		activeProps:reset();
		savedProps:reset();
		syncProjectPropsEmitters();
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is requestQuit(){
		host:requestExit();
	}

	replace Function is openAbout(){
		aboutOpenEm:emit(value: true);
		host:requestUiRedraw();
	}

	replace Function is closeAbout(){
		aboutOpenEm:emit(value: false);
		host:requestUiRedraw();
	}

	replace Function of String is folderIconSvg(String is dirPath){
		if { inspector:isSpecProject(dirPath: dirPath) } then {
			return IdeIcons:shared:specProjectFolderSvg;
		}
		return '';
	}

	replace Function of String is validateProjectDir(String is dirPath){
		if { dirBrowseMode == 2 || dirBrowseMode == 6 } then { return ''; }
		return inspector:validateDirectory(dirPath: dirPath);
	}

	replace Function of TextEmitter is wizardStepRoute(){ return wizStepRouteEm; }
	replace Function of TextEmitter is wizardStepTitle(){ return wizStepTitleEm; }
	replace Function of TextEmitter is wizardNextLabel(){ return wizNextLabelEm; }
	replace Function of TextEmitter is wizardError(){ return wizErrorEm; }
	replace Function of TextEmitter is wizardTargetDir(){ return wizTargetDirEm; }
	replace Function of TextEmitter is wizardProjectName(){ return wizNameEm; }
	replace Function of TextEmitter is wizardVersion(){ return wizVersionEm; }
	replace Function of TextEmitter is wizardDescription(){ return wizDescEm; }
	replace Function of TextEmitter is wizardCategory(){ return wizCategoryEm; }
	replace Function of IntEmitter is wizardScalingIndex(){ return wizScalingEm; }
	replace Function of TextEmitter is wizardDefaultStdlibLabel(){ return wizDefStdlibLabelEm; }
	replace Function of BoolEmitter is wizardHasDefaultStdlib(){ return wizHasDefStdlibEm; }
	replace Function of BoolEmitter is wizardUseDefaultStdlib(){ return wizUseDefStdlibEm; }
	replace Function of BoolEmitter is wizardUseCustomStdlib(){ return wizUseCustomStdlibEm; }
	replace Function of TextEmitter is wizardCustomStdlibPath(){ return wizCustomStdlibEm; }
	replace Function of BoolEmitter is wizardStbImage(){ return wizStbEm; }
	replace Function of BoolEmitter is wizardMiniaudio(){ return wizMiniaudioEm; }
	replace Function of BoolEmitter is wizardFfmpeg(){ return wizFfmpegEm; }
	replace Function of TextEmitter is wizardSpeclintPath(){ return wizLintEm; }
	replace Function of TextEmitter is wizardSpecunitPath(){ return wizUnitEm; }
	replace Function of TextEmitter is wizardSpecbuildPath(){ return wizBuildEm; }
	replace Function of BoolEmitter is wizardUseSpecSource(){ return wizUseSourceEm; }
	replace Function of TextEmitter is wizardSpecSourcePath(){ return wizSourcePathEm; }
	replace Function of IntEmitter is wizardTemplateIndex(){ return wizTmplIdxEm; }
	replace Function of TextEmitter is wizardTemplateDesc(){ return wizTmplDescEm; }
	replace Function of TextEmitter is wizardSummaryText(){ return wizSummaryEm; }

	replace Function of Array of TreeNode is wizardDirTreeNodes(){
		return WizardTreeMapper:buildTree(
			rootLabel: IdeState:dirDisplayName(dirPath: wizardCfg:targetDir),
			paths: wizardCfg:existingEntries,
			emptyLabel: '(Empty directory)'
		);
	}

	replace Function of Array of TreeNode is wizardConfirmTreeNodes(){
		return WizardTreeMapper:buildTree(
			rootLabel: wizardCfg:projectName:trim(),
			paths: scaffolder:plannedRelativePaths(cfg: wizardCfg),
			emptyLabel: '(No files)'
		);
	}

	replace Function of Array of Array of String is wizardTemplateRows(){
		local Array of ProjectTemplate is templates: ProjectTemplateGenerator:allTemplates();
		local Array of Array of String is rows: Array();
		times templates:length() { (Int is i)
			rows:add(item: Array([ProjectTemplateGenerator:templateTitle(tmpl: templates:get(index: i))]));
		}
		return rows;
	}

	replace Function of StringListEmitter is editorTabTitles(){ return editorTabTitlesEm; }
	replace Function of IntEmitter is activeEditorTabIndex(){ return activeEditorTabEm; }
	replace Function is selectEditorTab(Int is idx){ activeEditorTabEm:emit(value: idx); }
	replace Function is closeEditorTab(Int is _idx){ host:requestUiRedraw(); }
	replace Function of String is toolbarLayout(){ return toolbarLayoutJson; }
	replace Function is saveToolbarLayout(String is json){
		toolbarLayoutJson: json;
		recentStore:saveToolbarLayout(json: json);
	}

	replace Function is wizardBack(){
		if { wizardCfg:goBack() } then {
			syncWizardEmitters();
			host:requestUiRedraw();
			return;
		}
		state:closeProject();
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is wizardContinue(){
		if { wizardCfg:step == WizardStep:DIRECTORY } then {
			local String is dirClean: IdeState:normalizeDirPath(dirPath: wizardCfg:targetDir);
			if { dirClean == '' } then {
				wizardCfg:errorMessage: 'Select or enter a target directory.';
				wizErrorEm:emit(value: wizardCfg:errorMessage);
				host:requestUiRedraw();
				return;
			}
			local ProjectKind is kind: inspector:inspectDirectory(dirPath: dirClean);
			if { kind == ProjectKind:SPEC_PROJECT } then {
				wizardCfg:errorMessage: 'Selected directory already contains a Spec project.';
				wizErrorEm:emit(value: wizardCfg:errorMessage);
				host:requestUiRedraw();
				return;
			}
			if { kind != ProjectKind:INITIALIZABLE_DIR } then {
				local String is dirErr: inspector:validateDirectory(dirPath: dirClean);
				wizardCfg:errorMessage: if({ dirErr != '' }, { dirErr }, { 'Selected directory cannot be initialized.' });
				wizErrorEm:emit(value: wizardCfg:errorMessage);
				host:requestUiRedraw();
				return;
			}
		}
		if { wizardCfg:step == WizardStep:CONFIRMATION } then {
			local String is err: scaffolder:createProject(cfg: wizardCfg);
			if { err != '' } then {
				wizardCfg:errorMessage: err;
				wizErrorEm:emit(value: err);
				host:requestUiRedraw();
				return;
			}
			state:openProject(dirPath: wizardCfg:targetDir);
			loadActiveProjectProps();
			recentStore:saveRecent(paths: state:recentProjects);
			syncEmitters();
			host:requestUiRedraw();
			return;
		}
		wizardCfg:advance();
		syncWizardEmitters();
		host:requestUiRedraw();
	}

	replace Function is wizardCancel(){
		state:closeProject();
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is setWizardProjectName(String is value){ wizardCfg:projectName: value; }
	replace Function is setWizardVersion(String is value){ wizardCfg:version: value; }
	replace Function is setWizardDescription(String is value){ wizardCfg:description: value; }
	replace Function is setWizardCategory(String is value){ wizardCfg:category: value; }

	replace Function is setWizardScalingIndex(Int is idx){
		local Boolean is phys: idx == 1;
		if { phys == wizardCfg:physicalPixelDimensions && idx == wizScalingEm:current() } then { return; }
		wizardCfg:physicalPixelDimensions: phys;
		wizScalingEm:emit(value: idx);
	}

	replace Function is setWizardUseDefaultStdlib(Boolean is useDefault){
		if { useDefault && !wizardCfg:hasDefaultStdlib } then { return; }
		if { useDefault == wizardCfg:useDefaultStdlib } then { return; }
		wizardCfg:useDefaultStdlib: useDefault;
		wizUseDefStdlibEm:emit(value: wizardCfg:useDefaultStdlib);
		wizUseCustomStdlibEm:emit(value: !wizardCfg:useDefaultStdlib);
	}

	replace Function is setWizardCustomStdlibPath(String is value){ wizardCfg:customStdlibPath: value; }

	replace Function is setWizardStbImage(Boolean is enabled){
		if { enabled == wizardCfg:enableStbImage } then { return; }
		wizardCfg:enableStbImage: enabled;
		wizStbEm:emit(value: enabled);
	}

	replace Function is setWizardMiniaudio(Boolean is enabled){
		if { enabled == wizardCfg:enableMiniaudio } then { return; }
		wizardCfg:enableMiniaudio: enabled;
		wizMiniaudioEm:emit(value: enabled);
	}

	replace Function is setWizardFfmpeg(Boolean is enabled){
		if { enabled == wizardCfg:enableFfmpeg } then { return; }
		wizardCfg:enableFfmpeg: enabled;
		wizFfmpegEm:emit(value: enabled);
	}

	replace Function is setWizardSpeclintPath(String is value){ wizardCfg:speclintPath: value; }
	replace Function is setWizardSpecunitPath(String is value){ wizardCfg:specunitPath: value; }
	replace Function is setWizardSpecbuildPath(String is value){ wizardCfg:specbuildPath: value; }

	replace Function is setWizardUseSpecSource(Boolean is enabled){
		if { enabled == wizardCfg:useSpecSourceRepo } then { return; }
		wizardCfg:useSpecSourceRepo: enabled;
		wizUseSourceEm:emit(value: enabled);
	}

	replace Function is setWizardSpecSourcePath(String is value){ wizardCfg:specSourcePath: value; }

	replace Function is setWizardTemplateIndex(Int is idx){
		if { idx == wizTmplIdxEm:current() } then { return; }
		local Array of ProjectTemplate is all: ProjectTemplateGenerator:allTemplates();
		if { idx >= 0 && idx < all:length() } then {
			wizardCfg:template: all:get(index: idx);
			wizTmplIdxEm:emit(value: idx);
			wizTmplDescEm:emit(value: ProjectTemplateGenerator:templateDescription(tmpl: wizardCfg:template));
		}
	}

	replace Function of BoolEmitter is projectPropsVisible(){ return projPropsVisibleEm; }
	replace Function of TextEmitter is projPropsManifestFile(){ return projPropsManifestFileEm; }
	replace Function of TextEmitter is projPropsName(){ return projPropsNameEm; }
	replace Function of TextEmitter is projPropsVersion(){ return projPropsVersionEm; }
	replace Function of TextEmitter is projPropsDescription(){ return projPropsDescEm; }
	replace Function of TextEmitter is projPropsCategory(){ return projPropsCategoryEm; }
	replace Function of IntEmitter is projPropsScalingIndex(){ return projPropsScalingEm; }
	replace Function of TextEmitter is projPropsStatus(){ return projPropsStatusEm; }
	replace Function of BoolEmitter is projPropsDirty(){ return projPropsDirtyEm; }
	replace Function of BoolEmitter is projPropsNameDirty(){ return projPropsNameDirtyEm; }
	replace Function of BoolEmitter is projPropsVersionDirty(){ return projPropsVersionDirtyEm; }
	replace Function of BoolEmitter is projPropsDescriptionDirty(){ return projPropsDescDirtyEm; }
	replace Function of BoolEmitter is projPropsCategoryDirty(){ return projPropsCategoryDirtyEm; }
	replace Function of BoolEmitter is projPropsScalingDirty(){ return projPropsScalingDirtyEm; }

	replace Function is toggleProjectProps(){
		setProjectPropsVisible(visible: !projPropsVisibleEm:current());
	}

	replace Function is setProjectPropsVisible(Boolean is visible){
		if { visible == projPropsVisibleEm:current() } then { return; }
		projPropsVisibleEm:emit(value: visible);
		recentStore:saveProjectPropsVisible(visible: visible);
		host:requestUiRedraw();
	}

	replace Function is setProjPropsName(String is value){
		activeProps:projectName: value;
		syncProjectPropsDirty();
	}
	replace Function is setProjPropsVersion(String is value){
		activeProps:version: value;
		syncProjectPropsDirty();
	}
	replace Function is setProjPropsDescription(String is value){
		activeProps:description: value;
		syncProjectPropsDirty();
	}
	replace Function is setProjPropsCategory(String is value){
		activeProps:category: value;
		syncProjectPropsDirty();
	}

	replace Function is setProjPropsScalingIndex(Int is idx){
		local Boolean is phys: idx == 1;
		if { phys == activeProps:physicalPixelDimensions && idx == projPropsScalingEm:current() } then { return; }
		activeProps:physicalPixelDimensions: phys;
		projPropsScalingEm:emit(value: idx);
		syncProjectPropsDirty();
	}

	replace Function is saveProjectProps(){
		local String is err: inspector:saveProjectProps(props: activeProps);
		if { err != '' } then {
			projPropsStatusEm:emit(value: err);
			host:requestUiRedraw();
			return;
		}
		activeProps:projectName: activeProps:projectName:trim();
		activeProps:version: activeProps:version:trim();
		activeProps:description: activeProps:description:trim();
		activeProps:category: activeProps:category:trim();
		savedProps:copyFrom(other: activeProps);
		if { activeProps:projectName != '' } then {
			state:activeProjectName: activeProps:projectName;
			titleEm:emit(value: "{{IdeConstants:APP_TITLE}} — {{activeProps:projectName}}");
		}
		projPropsStatusEm:emit(value: '');
		syncProjectPropsDirty();
		host:requestUiRedraw();
	}

	local Function is loadActiveProjectProps(){
		activeProps: inspector:loadProjectProps(dirPath: state:activeProjectDir);
		savedProps:copyFrom(other: activeProps);
		syncProjectPropsEmitters();
	}

	local Function is syncProjectPropsDirty(){
		local Boolean is dName: activeProps:projectName != savedProps:projectName;
		local Boolean is dVer: activeProps:version != savedProps:version;
		local Boolean is dDesc: activeProps:description != savedProps:description;
		local Boolean is dCat: activeProps:category != savedProps:category;
		local Boolean is dScale: activeProps:physicalPixelDimensions != savedProps:physicalPixelDimensions;
		projPropsNameDirtyEm:emit(value: dName);
		projPropsVersionDirtyEm:emit(value: dVer);
		projPropsDescDirtyEm:emit(value: dDesc);
		projPropsCategoryDirtyEm:emit(value: dCat);
		projPropsScalingDirtyEm:emit(value: dScale);
		projPropsDirtyEm:emit(value: dName || dVer || dDesc || dCat || dScale);
	}

	local Function is syncProjectPropsEmitters(){
		projPropsManifestFileEm:emit(value: activeProps:manifestFileName());
		projPropsNameEm:emit(value: activeProps:projectName);
		projPropsVersionEm:emit(value: activeProps:version);
		projPropsDescEm:emit(value: activeProps:description);
		projPropsCategoryEm:emit(value: activeProps:category);
		projPropsScalingEm:emit(value: if({ activeProps:physicalPixelDimensions }, { 1 }, { 0 }));
		projPropsStatusEm:emit(value: activeProps:errorMessage);
		syncProjectPropsDirty();
	}

	## Resets outbound host reference during application teardown.
	Function is destroy(){
		host: NoOpIdeHost();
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

	local Function is syncWizardEmitters(){
		wizStepRouteEm:emit(value: wizardCfg:stepRoute());
		local String is stepTitle: '1. Select Project Directory';
		match wizardCfg:step when [
			WizardStep:DIRECTORY: { stepTitle: '1. Project Directory'; },
			WizardStep:PROPERTIES: { stepTitle: '2. Project Properties'; },
			WizardStep:CONFIGURATION: { stepTitle: '3. Project Configuration'; },
			WizardStep:TEMPLATE: { stepTitle: '4. Template Selection'; },
			WizardStep:CONFIRMATION: { stepTitle: '5. Confirm New Project'; }
		]
		wizStepTitleEm:emit(value: stepTitle);
		wizNextLabelEm:emit(value: if({ wizardCfg:step == WizardStep:CONFIRMATION }, { 'Create' }, { 'Continue' }));
		wizErrorEm:emit(value: wizardCfg:errorMessage);
		wizTargetDirEm:emit(value: wizardCfg:targetDir);
		wizNameEm:emit(value: wizardCfg:projectName);
		wizVersionEm:emit(value: wizardCfg:version);
		wizDescEm:emit(value: wizardCfg:description);
		wizCategoryEm:emit(value: wizardCfg:category);
		wizScalingEm:emit(value: if({ wizardCfg:physicalPixelDimensions }, { 1 }, { 0 }));
		local String is defLbl: if({ wizardCfg:hasDefaultStdlib }, {
			"Default Standard Library (Installed at {{wizardCfg:defaultStdlibPath}})"
		}, {
			'Default Standard Library (Not installed)'
		});
		wizDefStdlibLabelEm:emit(value: defLbl);
		wizHasDefStdlibEm:emit(value: wizardCfg:hasDefaultStdlib);
		wizUseDefStdlibEm:emit(value: wizardCfg:useDefaultStdlib);
		wizUseCustomStdlibEm:emit(value: !wizardCfg:useDefaultStdlib);
		wizCustomStdlibEm:emit(value: wizardCfg:customStdlibPath);
		wizStbEm:emit(value: wizardCfg:enableStbImage);
		wizMiniaudioEm:emit(value: wizardCfg:enableMiniaudio);
		wizFfmpegEm:emit(value: wizardCfg:enableFfmpeg);
		wizLintEm:emit(value: wizardCfg:speclintPath);
		wizUnitEm:emit(value: wizardCfg:specunitPath);
		wizBuildEm:emit(value: wizardCfg:specbuildPath);
		wizUseSourceEm:emit(value: wizardCfg:useSpecSourceRepo);
		wizSourcePathEm:emit(value: wizardCfg:specSourcePath);

		local Array of ProjectTemplate is all: ProjectTemplateGenerator:allTemplates();
		local Int is tmplIdx: 1;
		times all:length() { (Int is i)
			if { all:get(index: i) == wizardCfg:template } then { tmplIdx: i; }
		}
		wizTmplIdxEm:emit(value: tmplIdx);
		wizTmplDescEm:emit(value: ProjectTemplateGenerator:templateDescription(tmpl: wizardCfg:template));
		wizSummaryEm:emit(value: buildWizardSummary());
	}

	local Function of String is buildWizardSummary(){
		local String is scaleStr: if({ wizardCfg:physicalPixelDimensions }, { 'Physical Pixels (physicalPixelDimensions: true)' }, { 'Logical Points (default)' });
		local String is stdStr: if({ wizardCfg:useDefaultStdlib }, { "Default ({{wizardCfg:defaultStdlibPath}})" }, { "Custom ({{wizardCfg:customStdlibPath}})" });
		local Array of String is libs: Array();
		if { wizardCfg:enableStbImage } then { libs:add(item: 'stb_image'); }
		if { wizardCfg:enableMiniaudio } then { libs:add(item: 'miniaudio'); }
		if { wizardCfg:enableFfmpeg } then { libs:add(item: 'ffmpeg'); }
		local String is libsStr: if({ libs:length() > 0 }, { libs:join(separator: ', ') }, { 'None' });
		local String is srcRepoStr: if({ wizardCfg:useSpecSourceRepo }, { wizardCfg:specSourcePath }, { 'Disabled' });
		local String is tmplStr: ProjectTemplateGenerator:templateTitle(tmpl: wizardCfg:template);
		return "Directory: {{wizardCfg:targetDir}}\nName: {{wizardCfg:projectName}}  |  Version: {{wizardCfg:version}}\nCategory: {{wizardCfg:category}}  |  Scaling: {{scaleStr}}\nTemplate: {{tmplStr}}\nStandard Library: {{stdStr}}\nMultimedia Libs: {{libsStr}}\nTools: speclint={{wizardCfg:speclintPath}}, specunit={{wizardCfg:specunitPath}}, specbuild={{wizardCfg:specbuildPath}}\nSpec Source Repo: {{srcRepoStr}}";
	}
}
