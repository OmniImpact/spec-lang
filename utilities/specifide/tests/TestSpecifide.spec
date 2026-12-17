#! specunit: suite
#! Headless CIMV, port, and UI tests for `specifide`.

Class of SpecUnitTest is TestSpecifide{
	replace [String] is namespace: ['specifide', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'fabric', ThemePreset],
		['base', 'signal', BoolEmitter],
		['base', 'struct', Array],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'sys', [as Dir(), as File(), as Process(), as Uri()]],
		['base', 'wardrobe', 'file', FileDialog],
		['specifide', 'model', [IdeScreen, IdeState, PlannedFile, ProjectKind, ProjectTemplate, WizardConfig]],
		['specifide', 'coordinator', IdeCoordinator],
		['specifide', 'coordinator', 'interfaces', [InMemoryProjectInspector, InMemoryProjectScaffolderPort, InMemoryRecentStore, NoOpIdeHost]],
		['specifide', 'util', [IdeConstants, IdeHostAdapter, IdeIcons, ProjectInspectorAdapter, ProjectTemplateGenerator]],
		['specifide', 'view', IdeRootView]
	];

	replace [Str] is testGroup: ['utilities', 'specifide'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testIdeStateRecentAndNavigation(){
		local IdeState is st: ();
		Assert:isTrue(st:screen == IdeScreen:WELCOME);
		Assert:areEqualInt(0, st:recentProjects:length());

		st:openProject(dirPath: '/tmp/proj_alpha/');
		Assert:isTrue(st:screen == IdeScreen:WORKSPACE);
		Assert:areEqualString('/tmp/proj_alpha', st:activeProjectDir);
		Assert:areEqualString('proj_alpha', st:activeProjectName);
		Assert:areEqualInt(1, st:recentProjects:length());

		st:openProject(dirPath: '/tmp/proj_beta');
		st:openProject(dirPath: '/tmp/proj_alpha');
		Assert:areEqualInt(2, st:recentProjects:length());
		Assert:areEqualString('/tmp/proj_alpha', st:recentProjects:get(index: 0));
		Assert:areEqualString('/tmp/proj_beta', st:recentProjects:get(index: 1));

		Assert:isTrue(st:removeRecent(dirPath: '/tmp/proj_alpha'));
		Assert:isFalse(st:removeRecent(dirPath: '/tmp/proj_missing'));
		Assert:areEqualInt(1, st:recentProjects:length());
		Assert:areEqualString('/tmp/proj_beta', st:recentProjects:get(index: 0));

		st:closeProject();
		Assert:isTrue(st:screen == IdeScreen:WELCOME);
		Assert:areEqualString('', st:activeProjectDir);
	}

	Function is testProjectInspectorAndFileDialogHooks(){
		local String is baseTmp: "{{Uri:systemTempDir()}}/specifide_test_{{Process:getPid()}}";
		local String is projDir: "{{baseTmp}}/my_spec_proj";
		local String is emptyDir: "{{baseTmp}}/empty_dir";
		local String is conflictDir: "{{baseTmp}}/conflict_dir";
		local String is conflictSrc: "{{conflictDir}}/src";
		Dir:makeDirAll(path: projDir);
		Dir:makeDirAll(path: emptyDir);
		Dir:makeDirAll(path: conflictSrc);

		File:fileWriteResult(
			path: "{{projDir}}/custom_app.json",
			content: "{\"name\":\"custom_app\",\"source\":\"src/Main.spec\"}\n"
		):isOk();
		File:fileWriteResult(
			path: "{{conflictDir}}/conflict_dir.json",
			content: "{\"notAValidManifest\":true}\n"
		):isOk();

		local ProjectInspectorAdapter is inspector: ();
		Assert:isTrue(inspector:inspectDirectory(dirPath: projDir) == ProjectKind:SPEC_PROJECT);
		Assert:areEqualString('', inspector:validateDirectory(dirPath: projDir));

		Assert:isTrue(inspector:inspectDirectory(dirPath: emptyDir) == ProjectKind:INITIALIZABLE_DIR);
		Assert:areEqualString('', inspector:validateDirectory(dirPath: emptyDir));

		Assert:isTrue(inspector:inspectDirectory(dirPath: conflictDir) == ProjectKind:CONFLICTING_DIR);
		Assert:isTrue(inspector:validateDirectory(dirPath: conflictDir) != '');

		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			inspector: inspector,
			host: NoOpIdeHost()
		);
		Assert:areEqualString(IdeIcons:shared:specProjectFolderSvg, coord:folderIconSvg(dirPath: projDir));
		Assert:areEqualString('', coord:folderIconSvg(dirPath: emptyDir));

		local FileDialog is dlg: (
			title: 'Pick Project',
			open: BoolEmitter(initial: true),
			directoryMode: BoolEmitter(initial: true),
			initialDir: baseTmp,
			folderIconResolver: coord:folderIconSvg,
			directoryValidator: coord:validateProjectDir
		);
		Assert:areEqualString('', dlg:directoryValidator(projDir));
		Assert:isTrue(dlg:directoryValidator(conflictDir) != '');

		File:fileRemove(path: "{{projDir}}/custom_app.json");
		File:fileRemove(path: "{{conflictDir}}/conflict_dir.json");
		Dir:removeDir(path: projDir);
		Dir:removeDir(path: emptyDir);
		Dir:removeDir(path: conflictSrc);
		Dir:removeDir(path: conflictDir);
		Dir:removeDir(path: baseTmp);
	}

	Function is testCoordinatorAndHeadlessNavStack(){
		local InMemoryRecentStore is store: ();
		store:saveRecent(paths: Array(['/tmp/old_proj']));
		local InMemoryProjectInspector is inspector: ();
		inspector:setEntry(dirPath: '/tmp/alpha_proj', kind: ProjectKind:SPEC_PROJECT);
		inspector:setEntry(dirPath: '/tmp/bad_proj', kind: ProjectKind:CONFLICTING_DIR, errorMessage: 'Conflict detected');
		local NoOpIdeHost is host: ();

		local IdeCoordinator is coord: (
			recentStore: store,
			inspector: inspector,
			host: host
		);
		Assert:areEqualString('welcome', coord:activeRoute():current());
		Assert:isTrue(coord:hasRecentProjects():current());
		Assert:isFalse(coord:noRecentProjects():current());

		# Conflicting directory is rejected
		coord:openProjectDir(dirPath: '/tmp/bad_proj');
		Assert:areEqualString('welcome', coord:activeRoute():current());
		Assert:areEqualString('Conflict detected', coord:statusText():current());

		# Valid directory opens workspace and persists MRU
		coord:openProjectDir(dirPath: '/tmp/alpha_proj');
		Assert:areEqualString('workspace', coord:activeRoute():current());
		Assert:areEqualString("{{IdeConstants:APP_TITLE}} — alpha_proj", coord:projectTitle():current());
		Assert:areEqualInt(2, coord:recentProjects():current():length());

		# Remove recent entry
		coord:removeRecentAt(idx: 1);
		Assert:areEqualInt(1, coord:recentProjects():current():length());
		Assert:areEqualInt(1, store:loadRecent():length());

		# About & Quit
		coord:openAbout();
		Assert:isTrue(coord:aboutOpen():current());
		coord:closeAbout();
		Assert:isFalse(coord:aboutOpen():current());

		# Close project returns to Welcome screen
		coord:closeProject();
		Assert:areEqualString('welcome', coord:activeRoute():current());

		# Headless SuitApp render check across both screens
		local SuitApp is app: (
			title: IdeConstants:APP_TITLE,
			width: 900,
			height: 600
		);
		app:setTheme(theme: Theme:forPreset(preset: ThemePreset:DARK));
		app:setRootView(view: IdeRootView(coord: coord));
		coord:openProjectDir(dirPath: '/tmp/alpha_proj');
		app:runHeadless(durationMs: 60);
		coord:closeProject();
		coord:requestQuit();
		Assert:isTrue(host:exitRequested);
		coord:destroy();
	}

	Function is testProjectSetupWizardAndTemplates(){
		local InMemoryRecentStore is store: ();
		local InMemoryProjectInspector is inspector: ();
		inspector:setEntry(dirPath: '/tmp/new_proj', kind: ProjectKind:INITIALIZABLE_DIR);
		local InMemoryProjectScaffolderPort is scaffolderPort: ();
		local NoOpIdeHost is host: ();

		local IdeCoordinator is coord: (
			recentStore: store,
			inspector: inspector,
			scaffolder: scaffolderPort,
			host: host
		);

		# New Project button enters wizard on empty Directory step and requires valid dir
		coord:requestNewProject();
		Assert:areEqualString('wizard', coord:activeRoute():current());
		Assert:areEqualString('directory', coord:wizardStepRoute():current());
		coord:wizardContinue();
		Assert:areEqualString('directory', coord:wizardStepRoute():current());
		Assert:isTrue(coord:wizardError():current() != '');

		# Selecting an initializable directory enters the 5-step wizard
		coord:setWizardTargetDir(dirPath: '/tmp/new_proj');
		Assert:areEqualString('Continue', coord:wizardNextLabel():current());
		Assert:isTrue(coord:wizardDirTreeNodes():length() == 1);

		# Step 1 -> Step 2 (Properties)
		coord:wizardContinue();
		Assert:areEqualString('properties', coord:wizardStepRoute():current());
		coord:setWizardProjectName(value: '');
		coord:wizardContinue();
		Assert:areEqualString('properties', coord:wizardStepRoute():current());
		Assert:isTrue(coord:wizardError():current() != '');
		coord:setWizardProjectName(value: 'my_app');
		coord:setWizardVersion(value: '0.2.0');
		coord:setWizardScalingIndex(idx: 1);

		# Step 2 -> Step 3 (Configuration)
		coord:wizardContinue();
		Assert:areEqualString('configuration', coord:wizardStepRoute():current());
		coord:setWizardStbImage(enabled: true);
		coord:setWizardFfmpeg(enabled: true);
		coord:setWizardUseSpecSource(enabled: true);
		coord:setWizardSpecSourcePath(value: '/home/dev/spec-lang');

		# Step 3 -> Step 4 (Template Selection)
		coord:wizardContinue();
		Assert:areEqualString('template', coord:wizardStepRoute():current());
		Assert:areEqualInt(12, ProjectTemplateGenerator:allTemplates():length());
		coord:setWizardTemplateIndex(idx: 0);
		Assert:areEqualInt(0, coord:wizardTemplateIndex():current());

		# Step 4 -> Step 5 (Confirmation)
		coord:wizardContinue();
		Assert:areEqualString('confirmation', coord:wizardStepRoute():current());
		Assert:areEqualString('Create', coord:wizardNextLabel():current());
		Assert:isTrue(coord:wizardConfirmTreeNodes():length() == 1);
		Assert:isTrue(coord:wizardSummaryText():current():contains(needle: 'stb_image'));
		Assert:isTrue(coord:wizardSummaryText():current():contains(needle: '/home/dev/spec-lang'));

		# Verify all 12 templates generate valid PlannedFile lists & manifest JSON
		local WizardConfig is cfg: ();
		cfg:resetForDirectory(
			dirPath: '/tmp/new_proj',
			defaultName: 'my_app',
			entries: Array(),
			detectedStdlib: '/usr/local/share/spec/stdlib/src',
			detectedLint: 'speclint',
			detectedUnit: 'specunit',
			detectedBuild: 'specbuild'
		);
		cfg:physicalPixelDimensions: true;
		cfg:enableStbImage: true;
		cfg:useSpecSourceRepo: true;
		cfg:specSourcePath: '/home/dev/spec-lang';
		local Array of ProjectTemplate is allTmpl: ProjectTemplateGenerator:allTemplates();
		times allTmpl:length() { (Int is i)
			cfg:template: allTmpl:get(index: i);
			local Array of PlannedFile is gen: ProjectTemplateGenerator:generateFiles(cfg: cfg);
			Assert:isTrue(gen:length() >= 2);
		}

		# Headless SuitApp render check with IdeHostAdapter UI-thread marshaling
		local SuitApp is app: (title: IdeConstants:APP_TITLE, width: 900, height: 640);
		app:setTheme(theme: Theme:forPreset(preset: ThemePreset:DARK));
		local IdeHostAdapter is uiHost: (app: app);
		local IdeCoordinator is uiCoord: (
			recentStore: InMemoryRecentStore(),
			inspector: inspector,
			scaffolder: scaffolderPort,
			host: uiHost
		);
		app:setRootView(view: IdeRootView(coord: uiCoord));
		uiCoord:onFolderDialogSelect(paths: Array(['/tmp/new_proj']));
		app:runHeadless(durationMs: 60);
		Assert:areEqualString('wizard', uiCoord:activeRoute():current());
		uiCoord:destroy();

		# Confirm & Create transitions to workspace
		coord:wizardContinue();
		Assert:isTrue(scaffolderPort:createdOk);
		Assert:areEqualString('/tmp/new_proj', scaffolderPort:lastCreatedDir);
		Assert:areEqualString('workspace', coord:activeRoute():current());
		coord:destroy();
	}
}
