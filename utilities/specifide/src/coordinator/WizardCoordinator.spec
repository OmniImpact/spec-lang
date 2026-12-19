#! Package specifide:coordinator
#! Feature coordinator for the 5-step new-project setup wizard.

## Implements [IWizardCoordinator] over [WizardConfig], [IProjectInspector], and [IProjectScaffolderPort].
Class of IWizardCoordinator is WizardCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode],
		['specifide', 'model', [DirBrowseMode, IdeState, ProjectKind, ProjectTemplate, WizardConfig, WizardStep]],
		['specifide', 'coordinator', 'interfaces', [
			IIdeHost, IProjectInspector, IProjectScaffolderPort, IWizardCoordinator,
			InMemoryProjectInspector, InMemoryProjectScaffolderPort, NoOpIdeHost
		]],
		['specifide', 'util', [ProjectTemplateGenerator, WizardTreeMapper]]
	];

	local WizardConfig is cfg: ();
	local IProjectInspector is inspector: InMemoryProjectInspector();
	local IProjectScaffolderPort is scaffolder: InMemoryProjectScaffolderPort();
	local IIdeHost is host: NoOpIdeHost();
	local Function(DirBrowseMode, Boolean, String) is onOpenPicker: local Function(DirBrowseMode is _mode, Boolean is _dirMode, String is _title){};
	local Function(String) is onProjectCreated: local Function(String is _dirPath){};
	local Function() is onExitWizard: local Function(){};

	local TextEmitter is stepRouteEm: (initial: 'directory');
	local TextEmitter is stepTitleEm: (initial: '1. Project Directory');
	local TextEmitter is nextLabelEm: (initial: 'Continue');
	local TextEmitter is errorEm: (initial: '');
	local TextEmitter is targetDirEm: (initial: '');
	local TextEmitter is nameEm: (initial: '');
	local TextEmitter is versionEm: (initial: '0.1.0');
	local TextEmitter is descEm: (initial: '');
	local TextEmitter is categoryEm: (initial: 'Utility');
	local IntEmitter is scalingEm: (initial: 0);
	local TextEmitter is defStdlibLabelEm: (initial: 'Default Standard Library (Not installed)');
	local BoolEmitter is hasDefStdlibEm: (initial: false);
	local BoolEmitter is useDefStdlibEm: (initial: false);
	local BoolEmitter is useCustomStdlibEm: (initial: true);
	local TextEmitter is customStdlibEm: (initial: '');
	local BoolEmitter is stbEm: (initial: false);
	local BoolEmitter is miniaudioEm: (initial: false);
	local BoolEmitter is ffmpegEm: (initial: false);
	local TextEmitter is lintEm: (initial: '');
	local TextEmitter is unitEm: (initial: '');
	local TextEmitter is compilerEm: (initial: '');
	local BoolEmitter is useSourceEm: (initial: false);
	local TextEmitter is sourcePathEm: (initial: '');
	local IntEmitter is tmplIdxEm: (initial: 1);
	local TextEmitter is tmplDescEm: (initial: '');
	local TextEmitter is summaryEm: (initial: '');

	## Initializes [WizardCoordinator] with ports and parent-shell callbacks.
	replace Function is init(
		IProjectInspector is inspector: InMemoryProjectInspector(),
		IProjectScaffolderPort is scaffolder: InMemoryProjectScaffolderPort(),
		IIdeHost is host: NoOpIdeHost(),
		Function(DirBrowseMode, Boolean, String) is onOpenPicker: local Function(DirBrowseMode is _mode, Boolean is _dirMode, String is _title){},
		Function(String) is onProjectCreated: local Function(String is _dirPath){},
		Function() is onExitWizard: local Function(){}
	){
		:inspector: inspector;
		:scaffolder: scaffolder;
		:host: host;
		:onOpenPicker: onOpenPicker;
		:onProjectCreated: onProjectCreated;
		:onExitWizard: onExitWizard;
		syncEmitters();
	}

	## Replaces outbound host and parent-shell callback references during teardown.
	Function is destroy(){
		host: NoOpIdeHost();
		onOpenPicker: local Function(DirBrowseMode is _mode, Boolean is _dirMode, String is _title){};
		onProjectCreated: local Function(String is _dirPath){};
		onExitWizard: local Function(){};
	}

	## Prepares wizard state for [dirPath] (or blank directory picker).
	Function is prepareForDirectory(String is dirPath){
		scaffolder:prepareWizardConfig(cfg: cfg, dirPath: dirPath);
		syncEmitters();
	}

	replace Function of TextEmitter is stepRoute(){ return stepRouteEm; }
	replace Function of TextEmitter is stepTitle(){ return stepTitleEm; }
	replace Function of TextEmitter is nextLabel(){ return nextLabelEm; }
	replace Function of TextEmitter is error(){ return errorEm; }
	replace Function of TextEmitter is targetDir(){ return targetDirEm; }
	replace Function of TextEmitter is projectName(){ return nameEm; }
	replace Function of TextEmitter is version(){ return versionEm; }
	replace Function of TextEmitter is description(){ return descEm; }
	replace Function of TextEmitter is category(){ return categoryEm; }
	replace Function of IntEmitter is scalingIndex(){ return scalingEm; }
	replace Function of TextEmitter is defaultStdlibLabel(){ return defStdlibLabelEm; }
	replace Function of BoolEmitter is hasDefaultStdlib(){ return hasDefStdlibEm; }
	replace Function of BoolEmitter is useDefaultStdlib(){ return useDefStdlibEm; }
	replace Function of BoolEmitter is useCustomStdlib(){ return useCustomStdlibEm; }
	replace Function of TextEmitter is customStdlibPath(){ return customStdlibEm; }
	replace Function of BoolEmitter is stbImage(){ return stbEm; }
	replace Function of BoolEmitter is miniaudio(){ return miniaudioEm; }
	replace Function of BoolEmitter is ffmpeg(){ return ffmpegEm; }
	replace Function of TextEmitter is speclintPath(){ return lintEm; }
	replace Function of TextEmitter is specunitPath(){ return unitEm; }
	replace Function of TextEmitter is compilerPath(){ return compilerEm; }
	replace Function of BoolEmitter is useSpecSource(){ return useSourceEm; }
	replace Function of TextEmitter is specSourcePath(){ return sourcePathEm; }
	replace Function of IntEmitter is templateIndex(){ return tmplIdxEm; }
	replace Function of TextEmitter is templateDesc(){ return tmplDescEm; }
	replace Function of TextEmitter is summaryText(){ return summaryEm; }

	replace Function of Array of TreeNode is dirTreeNodes(){
		return WizardTreeMapper:buildTree(
			rootLabel: IdeState:dirDisplayName(dirPath: cfg:targetDir),
			paths: cfg:existingEntries,
			emptyLabel: '(Empty directory)'
		);
	}

	replace Function of Array of TreeNode is confirmTreeNodes(){
		return WizardTreeMapper:buildTree(
			rootLabel: cfg:projectName:trim(),
			paths: scaffolder:plannedRelativePaths(cfg: cfg),
			emptyLabel: '(No files)'
		);
	}

	replace Function of Array of Array of String is templateRows(){
		local Array of ProjectTemplate is templates: ProjectTemplateGenerator:allTemplates();
		local Array of Array of String is rows: Array();
		times templates:length() { (Int is i)
			rows:add(item: Array([ProjectTemplateGenerator:templateTitle(tmpl: templates:get(index: i))]));
		}
		return rows;
	}

	replace Function is browseDir(){ onOpenPicker(DirBrowseMode:WIZARD_DIR, true, 'Select Project Directory'); }
	replace Function is browseCustomStdlib(){ onOpenPicker(DirBrowseMode:CUSTOM_STDLIB, true, 'Select Standard Library Directory'); }
	replace Function is browseSpeclint(){ onOpenPicker(DirBrowseMode:SPECLINT, false, 'Select speclint Binary'); }
	replace Function is browseSpecunit(){ onOpenPicker(DirBrowseMode:SPECUNIT, false, 'Select specunit Binary'); }
	replace Function is browseCompiler(){ onOpenPicker(DirBrowseMode:COMPILER, false, 'Select spec Compiler Binary'); }
	replace Function is browseSpecSource(){ onOpenPicker(DirBrowseMode:SPEC_SOURCE, true, 'Select Spec Source Repository Directory'); }

	replace Function is setTargetDir(String is dirPath){
		scaffolder:prepareWizardConfig(cfg: cfg, dirPath: IdeState:normalizeDirPath(dirPath: dirPath));
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is back(){
		if { cfg:goBack() } then {
			syncEmitters();
			host:requestUiRedraw();
			return;
		}
		onExitWizard();
	}

	replace Function is next(){
		if { cfg:step == WizardStep:DIRECTORY } then {
			local String is dirClean: IdeState:normalizeDirPath(dirPath: cfg:targetDir);
			if { dirClean == '' } then {
				cfg:errorMessage: 'Select or enter a target directory.';
				errorEm:emit(value: cfg:errorMessage);
				host:requestUiRedraw();
				return;
			}
			local ProjectKind is kind: inspector:inspectDirectory(dirPath: dirClean);
			if { kind == ProjectKind:SPEC_PROJECT } then {
				cfg:errorMessage: 'Selected directory already contains a Spec project.';
				errorEm:emit(value: cfg:errorMessage);
				host:requestUiRedraw();
				return;
			}
			if { kind != ProjectKind:INITIALIZABLE_DIR } then {
				local String is dirErr: inspector:validateDirectory(dirPath: dirClean);
				cfg:errorMessage: if({ dirErr != '' }, { dirErr }, { 'Selected directory cannot be initialized.' });
				errorEm:emit(value: cfg:errorMessage);
				host:requestUiRedraw();
				return;
			}
		}
		if { cfg:step == WizardStep:CONFIRMATION } then {
			local String is err: scaffolder:createProject(cfg: cfg);
			if { err != '' } then {
				cfg:errorMessage: err;
				errorEm:emit(value: err);
				host:requestUiRedraw();
				return;
			}
			onProjectCreated(cfg:targetDir);
			return;
		}
		cfg:advance();
		syncEmitters();
		host:requestUiRedraw();
	}

	replace Function is cancel(){ onExitWizard(); }

	replace Function is setProjectName(String is value){ cfg:projectName: value; }
	replace Function is setVersion(String is value){ cfg:version: value; }
	replace Function is setDescription(String is value){ cfg:description: value; }
	replace Function is setCategory(String is value){ cfg:category: value; }

	replace Function is setScalingIndex(Int is idx){
		local Boolean is phys: idx == 1;
		if { phys == cfg:physicalPixelDimensions && idx == scalingEm:current() } then { return; }
		cfg:physicalPixelDimensions: phys;
		scalingEm:emit(value: idx);
	}

	replace Function is setUseDefaultStdlib(Boolean is useDefault){
		if { useDefault && !cfg:hasDefaultStdlib } then { return; }
		if { useDefault == cfg:useDefaultStdlib } then { return; }
		cfg:useDefaultStdlib: useDefault;
		useDefStdlibEm:emit(value: cfg:useDefaultStdlib);
		useCustomStdlibEm:emit(value: !cfg:useDefaultStdlib);
	}

	replace Function is setCustomStdlibPath(String is value){ cfg:customStdlibPath: value; customStdlibEm:emit(value: value); }

	replace Function is setStbImage(Boolean is enabled){
		if { enabled == cfg:enableStbImage } then { return; }
		cfg:enableStbImage: enabled;
		stbEm:emit(value: enabled);
	}

	replace Function is setMiniaudio(Boolean is enabled){
		if { enabled == cfg:enableMiniaudio } then { return; }
		cfg:enableMiniaudio: enabled;
		miniaudioEm:emit(value: enabled);
	}

	replace Function is setFfmpeg(Boolean is enabled){
		if { enabled == cfg:enableFfmpeg } then { return; }
		cfg:enableFfmpeg: enabled;
		ffmpegEm:emit(value: enabled);
	}

	replace Function is setSpeclintPath(String is value){ cfg:speclintPath: value; lintEm:emit(value: value); }
	replace Function is setSpecunitPath(String is value){ cfg:specunitPath: value; unitEm:emit(value: value); }
	replace Function is setCompilerPath(String is value){ cfg:compilerPath: value; compilerEm:emit(value: value); }

	replace Function is setUseSpecSource(Boolean is enabled){
		if { enabled == cfg:useSpecSourceRepo } then { return; }
		cfg:useSpecSourceRepo: enabled;
		useSourceEm:emit(value: enabled);
	}

	replace Function is setSpecSourcePath(String is value){ cfg:specSourcePath: value; sourcePathEm:emit(value: value); }

	replace Function is setTemplateIndex(Int is idx){
		if { idx == tmplIdxEm:current() } then { return; }
		local Array of ProjectTemplate is all: ProjectTemplateGenerator:allTemplates();
		if { idx >= 0 && idx < all:length() } then {
			cfg:template: all:get(index: idx);
			tmplIdxEm:emit(value: idx);
			tmplDescEm:emit(value: ProjectTemplateGenerator:templateDescription(tmpl: cfg:template));
		}
	}

	local Function is syncEmitters(){
		stepRouteEm:emit(value: cfg:stepRoute());
		local String is title: '1. Project Directory';
		match cfg:step when [
			WizardStep:DIRECTORY: { title: '1. Project Directory'; },
			WizardStep:PROPERTIES: { title: '2. Project Properties'; },
			WizardStep:CONFIGURATION: { title: '3. Project Configuration'; },
			WizardStep:TEMPLATE: { title: '4. Template Selection'; },
			WizardStep:CONFIRMATION: { title: '5. Confirm New Project'; }
		]
		stepTitleEm:emit(value: title);
		nextLabelEm:emit(value: if({ cfg:step == WizardStep:CONFIRMATION }, { 'Create' }, { 'Continue' }));
		errorEm:emit(value: cfg:errorMessage);
		targetDirEm:emit(value: cfg:targetDir);
		nameEm:emit(value: cfg:projectName);
		versionEm:emit(value: cfg:version);
		descEm:emit(value: cfg:description);
		categoryEm:emit(value: cfg:category);
		scalingEm:emit(value: if({ cfg:physicalPixelDimensions }, { 1 }, { 0 }));
		local String is defLbl: if({ cfg:hasDefaultStdlib }, {
			"Default Standard Library (Installed at {{cfg:defaultStdlibPath}})"
		}, {
			'Default Standard Library (Not installed)'
		});
		defStdlibLabelEm:emit(value: defLbl);
		hasDefStdlibEm:emit(value: cfg:hasDefaultStdlib);
		useDefStdlibEm:emit(value: cfg:useDefaultStdlib);
		useCustomStdlibEm:emit(value: !cfg:useDefaultStdlib);
		customStdlibEm:emit(value: cfg:customStdlibPath);
		stbEm:emit(value: cfg:enableStbImage);
		miniaudioEm:emit(value: cfg:enableMiniaudio);
		ffmpegEm:emit(value: cfg:enableFfmpeg);
		lintEm:emit(value: cfg:speclintPath);
		unitEm:emit(value: cfg:specunitPath);
		compilerEm:emit(value: cfg:compilerPath);
		useSourceEm:emit(value: cfg:useSpecSourceRepo);
		sourcePathEm:emit(value: cfg:specSourcePath);

		local Array of ProjectTemplate is all: ProjectTemplateGenerator:allTemplates();
		local Int is tmplIdx: 1;
		times all:length() { (Int is i)
			if { all:get(index: i) == cfg:template } then { tmplIdx: i; }
		}
		tmplIdxEm:emit(value: tmplIdx);
		tmplDescEm:emit(value: ProjectTemplateGenerator:templateDescription(tmpl: cfg:template));
		summaryEm:emit(value: buildSummary());
	}

	local Function of String is buildSummary(){
		local String is scaleStr: if({ cfg:physicalPixelDimensions }, { 'Physical Pixels (physicalPixelDimensions: true)' }, { 'Logical Points (default)' });
		local String is stdStr: if({ cfg:useDefaultStdlib }, { "Default ({{cfg:defaultStdlibPath}})" }, { "Custom ({{cfg:customStdlibPath}})" });
		local Array of String is libs: Array();
		if { cfg:enableStbImage } then { libs:add(item: 'stb_image'); }
		if { cfg:enableMiniaudio } then { libs:add(item: 'miniaudio'); }
		if { cfg:enableFfmpeg } then { libs:add(item: 'ffmpeg'); }
		local String is libsStr: if({ libs:length() > 0 }, { libs:join(separator: ', ') }, { 'None' });
		local String is srcRepoStr: if({ cfg:useSpecSourceRepo }, { cfg:specSourcePath }, { 'Disabled' });
		local String is tmplStr: ProjectTemplateGenerator:templateTitle(tmpl: cfg:template);
		local String is lintStr: if({ cfg:speclintPath:trim() != '' }, { cfg:speclintPath }, { '(auto)' });
		local String is unitStr: if({ cfg:specunitPath:trim() != '' }, { cfg:specunitPath }, { '(auto)' });
		local String is compStr: if({ cfg:compilerPath:trim() != '' }, { cfg:compilerPath }, { '(auto)' });
		return "Directory: {{cfg:targetDir}}\nName: {{cfg:projectName}}  |  Version: {{cfg:version}}\nCategory: {{cfg:category}}  |  Scaling: {{scaleStr}}\nTemplate: {{tmplStr}}\nStandard Library: {{stdStr}}\nMultimedia Libs: {{libsStr}}\nTools: speclint={{lintStr}}, specunit={{unitStr}}, compiler={{compStr}}\nSpec Source Repo: {{srcRepoStr}}";
	}
}
