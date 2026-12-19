#! specunit: suite
#! Headless core (model, sub-coordinators, ports, adapters, wizard, templates) tests for `specifide`.

Class of SpecUnitTest is TestSpecifideCore{
	replace [String] is namespace: ['specifide', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Process(), as Uri()]],
		['base', 'wardrobe', TreeNode],
		['specifide', 'model', [AppKind, BuildEvent, BuildLaunchPlan, EntryPointInfo, IdeScreen, IdeState, LaunchMode, PlannedFile, ProjectKind, ProjectProps, ProjectSettings, ProjectTemplate, RunCommandKind, RunConfig, RunLtoMode, WizardConfig]],
		['specifide', 'coordinator', IdeCoordinator],
		['specifide', 'coordinator', 'interfaces', [
			IBuildCoordinator, IEditorCoordinator, IProjectExplorerCoordinator, IProjectPropsCoordinator, IPtyPort,
			IRunCoordinator, ITerminalsCoordinator, IWizardCoordinator,
			IWorkspaceLayoutCoordinator, InMemoryAppConfigStore, InMemoryFileStore, InMemoryParserService,
			InMemoryProjectInspector, InMemoryProjectScaffolderPort, InMemoryProjectSettingsStore,
			InMemoryRecentStore, NoOpAppRunnerPort, NoOpBuildServicePort, NoOpIdeHost, NoOpPtyPort
		]],
		['specifide', 'util', [EntryPointClassifier, FileTreeProviderAdapter, IdeConstants, IdeIcons, IdePaths, ProjectInspectorAdapter, ProjectManifestStoreAdapter, ProjectSettingsStoreAdapter, ProjectTemplateGenerator, RunCommandBuilder]]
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

	Function is testProjectInspectorHooks(){
		local String is baseTmp: "{{Uri:systemTempDir()}}/specifide_core_test_{{Process:getPid()}}";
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
		coord:destroy();

		File:fileRemove(path: "{{projDir}}/custom_app.json");
		File:fileRemove(path: "{{conflictDir}}/conflict_dir.json");
		Dir:removeDir(path: projDir);
		Dir:removeDir(path: emptyDir);
		Dir:removeDir(path: conflictSrc);
		Dir:removeDir(path: conflictDir);
		Dir:removeDir(path: baseTmp);
	}

	Function is testCoordinatorNavigationAndRecent(){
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

		coord:openProjectDir(dirPath: '/tmp/bad_proj');
		Assert:areEqualString('welcome', coord:activeRoute():current());
		Assert:areEqualString('Conflict detected', coord:statusText():current());

		coord:openProjectDir(dirPath: '/tmp/alpha_proj');
		Assert:areEqualString('workspace', coord:activeRoute():current());
		Assert:areEqualString("{{IdeConstants:APP_TITLE}} — alpha_proj", coord:projectTitle():current());
		Assert:areEqualInt(2, coord:recentProjects():current():length());

		coord:removeRecentAt(idx: 1);
		Assert:areEqualInt(1, coord:recentProjects():current():length());
		Assert:areEqualInt(1, store:loadRecent():length());

		coord:openAbout();
		Assert:isTrue(coord:aboutOpen():current());
		coord:closeAbout();
		Assert:isFalse(coord:aboutOpen():current());

		coord:closeProject();
		Assert:areEqualString('welcome', coord:activeRoute():current());
		coord:requestQuit();
		Assert:isTrue(host:exitRequested);
		coord:destroy();
	}

	Function is testProjectSetupWizardAndTemplates(){
		local InMemoryProjectInspector is inspector: ();
		inspector:setEntry(dirPath: '/tmp/new_proj', kind: ProjectKind:INITIALIZABLE_DIR);
		local InMemoryProjectScaffolderPort is scaffolderPort: ();

		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			inspector: inspector,
			scaffolder: scaffolderPort,
			host: NoOpIdeHost()
		);
		local IWizardCoordinator is wiz: coord:wizard();

		coord:requestNewProject();
		Assert:areEqualString('wizard', coord:activeRoute():current());
		Assert:areEqualString('directory', wiz:stepRoute():current());
		wiz:next();
		Assert:areEqualString('directory', wiz:stepRoute():current());
		Assert:isTrue(wiz:error():current() != '');

		wiz:setTargetDir(dirPath: '/tmp/new_proj');
		Assert:areEqualString('Continue', wiz:nextLabel():current());
		Assert:isTrue(wiz:dirTreeNodes():length() == 1);

		wiz:next();
		Assert:areEqualString('properties', wiz:stepRoute():current());
		wiz:setProjectName(value: '');
		wiz:next();
		Assert:areEqualString('properties', wiz:stepRoute():current());
		Assert:isTrue(wiz:error():current() != '');
		wiz:setProjectName(value: 'my_app');
		wiz:setVersion(value: '0.2.0');
		wiz:setScalingIndex(idx: 1);

		wiz:next();
		Assert:areEqualString('configuration', wiz:stepRoute():current());
		wiz:setStbImage(enabled: true);
		wiz:setFfmpeg(enabled: true);
		wiz:setUseSpecSource(enabled: true);
		wiz:setSpecSourcePath(value: '/home/dev/spec-lang');

		wiz:next();
		Assert:areEqualString('template', wiz:stepRoute():current());
		Assert:areEqualInt(12, ProjectTemplateGenerator:allTemplates():length());
		wiz:setTemplateIndex(idx: 0);
		Assert:areEqualInt(0, wiz:templateIndex():current());

		wiz:next();
		Assert:areEqualString('confirmation', wiz:stepRoute():current());
		Assert:areEqualString('Create', wiz:nextLabel():current());
		Assert:isTrue(wiz:confirmTreeNodes():length() == 1);
		Assert:isTrue(wiz:summaryText():current():contains(needle: 'stb_image'));
		Assert:isTrue(wiz:summaryText():current():contains(needle: '/home/dev/spec-lang'));

		local WizardConfig is cfg: ();
		cfg:resetForDirectory(
			dirPath: '/tmp/new_proj',
			defaultName: 'my_app',
			entries: Array(),
			detectedStdlib: '/usr/local/share/spec/stdlib/src',
			detectedLint: '',
			detectedUnit: '',
			detectedCompiler: ''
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
			local String is manifestText: gen:get(index: 0):content;
			Assert:isFalse(manifestText:contains(needle: '"compiler"'));
			if { cfg:template == ProjectTemplate:EMPTY } then {
				Assert:isFalse(manifestText:contains(needle: '"tests"'));
			}
			times gen:length() { (Int is j)
				local PlannedFile is pf: gen:get(index: j);
				if { pf:relPath:endsWith(suffix: 'Frame.spec') } then {
					Assert:isTrue(pf:content:contains(needle: 'is ui()'));
					Assert:isFalse(pf:content:contains(needle: 'is build()'));
					Assert:isTrue(pf:content:contains(needle: 'onKey('));
				}
			}
		}

		cfg:projectName: "Dan's App";
		cfg:template: ProjectTemplate:CIMV_BASE;
		local Array of PlannedFile is escFiles: ProjectTemplateGenerator:generateFiles(cfg: cfg);
		local Boolean is foundEsc: false;
		times escFiles:length() { (Int is i)
			if { escFiles:get(index: i):content:contains(needle: "Dan\\'s App") } then {
				foundEsc: true;
			}
		}
		Assert:isTrue(foundEsc);

		wiz:next();
		Assert:isTrue(scaffolderPort:createdOk);
		Assert:areEqualString('/tmp/new_proj', scaffolderPort:lastCreatedDir);
		Assert:areEqualString('workspace', coord:activeRoute():current());
		coord:destroy();
	}

	Function is testProjectPropsPanelAndLayoutPersistence(){
		local String is baseTmp: "{{Uri:systemTempDir()}}/specifide_props_test_{{Process:getPid()}}";
		local String is manifestPath: "{{baseTmp}}/demo_app.json";
		Dir:makeDirAll(path: baseTmp);
		File:fileWriteResult(
			path: manifestPath,
			content: "{\"name\":\"demo_app\",\"version\":\"0.1.0\",\"description\":\"Initial\",\"category\":\"Utility\",\"source\":\"src/Demo.spec\",\"output\":\"bin/demo_app\"}\n"
		):isOk();

		local InMemoryAppConfigStore is cfgStore: ();
		local ProjectManifestStoreAdapter is manifestStore: ();
		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			configStore: cfgStore,
			inspector: ProjectInspectorAdapter(),
			manifestStore: manifestStore,
			host: NoOpIdeHost()
		);
		local IWorkspaceLayoutCoordinator is layout: coord:workspaceLayout();
		local IProjectPropsCoordinator is props: coord:projectProps();

		Assert:isTrue(layout:toolVisible(toolId: 'project_properties', defaultVisible: true):current());
		layout:toggleTool(toolId: 'project_properties');
		Assert:isFalse(layout:toolVisible(toolId: 'project_properties', defaultVisible: true):current());
		Assert:isFalse(cfgStore:loadToolVisible(toolId: 'project_properties', defaultVisible: true));
		layout:toggleTool(toolId: 'project_properties');
		Assert:isTrue(cfgStore:loadToolVisible(toolId: 'project_properties', defaultVisible: true));
		layout:saveToolbarLayout(json: '{"containers":{"outer_right":{"tabs":["project_properties"],"selected":"project_properties"}}}');
		Assert:isTrue(cfgStore:loadToolbarLayout():contains(needle: 'outer_right'));

		coord:openProjectDir(dirPath: baseTmp);
		Assert:areEqualString('demo_app.json', props:manifestFile():current());
		Assert:areEqualString('demo_app', props:name():current());
		Assert:areEqualString('0.1.0', props:version():current());
		Assert:areEqualString('Initial', props:description():current());
		Assert:areEqualString('Utility', props:category():current());
		Assert:areEqualInt(0, props:scalingIndex():current());
		Assert:isFalse(props:dirty():current());

		props:setName(value: 'demo_renamed');
		Assert:isTrue(props:dirty():current());
		Assert:isTrue(props:nameDirty():current());
		Assert:isFalse(props:versionDirty():current());
		props:setVersion(value: '1.2.0');
		props:setDescription(value: 'Updated desc');
		props:setCategory(value: 'Development');
		props:setScalingIndex(idx: 1);
		props:save();
		Assert:areEqualString('', props:status():current());
		Assert:isFalse(props:dirty():current());
		Assert:areEqualString("{{IdeConstants:APP_TITLE}} — demo_renamed", coord:projectTitle():current());

		local ProjectProps is reloaded: manifestStore:loadProjectProps(dirPath: baseTmp);
		Assert:isTrue(reloaded:ok);
		Assert:areEqualString('demo_renamed', reloaded:projectName);
		Assert:areEqualString('1.2.0', reloaded:version);
		Assert:areEqualString('Updated desc', reloaded:description);
		Assert:areEqualString('Development', reloaded:category);
		Assert:isTrue(reloaded:physicalPixelDimensions);

		local String is rawAfter: File:fileReadResult(path: manifestPath):unwrapOr(default: '');
		Assert:isTrue(rawAfter:contains(needle: 'src/Demo.spec'));
		Assert:isTrue(rawAfter:contains(needle: 'bin/demo_app'));

		coord:closeProject();
		Assert:areEqualString('', props:manifestFile():current());
		Assert:areEqualString('', props:name():current());

		File:fileRemove(path: manifestPath);
		Dir:removeDir(path: baseTmp);
		coord:destroy();
	}

	Function is testLazyProjectExplorerTree(){
		local String is baseTmp: "{{Uri:systemTempDir()}}/specifide_explorer_test_{{Process:getPid()}}";
		local String is srcDir: "{{baseTmp}}/src";
		local String is gitDir: "{{baseTmp}}/.git";
		Dir:makeDirAll(path: srcDir);
		Dir:makeDirAll(path: gitDir);
		File:fileWriteResult(path: "{{baseTmp}}/README.md", content: "# hi\n"):isOk();
		File:fileWriteResult(path: "{{srcDir}}/Main.spec", content: "\n"):isOk();
		File:fileWriteResult(path: "{{baseTmp}}/app.json", content: "{\"name\":\"app\",\"source\":\"src/Main.spec\"}\n"):isOk();

		local InMemoryAppConfigStore is cfgStore: ();
		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			configStore: cfgStore,
			inspector: ProjectInspectorAdapter(),
			fileTreeProvider: FileTreeProviderAdapter(),
			host: NoOpIdeHost()
		);
		local IProjectExplorerCoordinator is explorer: coord:projectExplorer();
		local IWorkspaceLayoutCoordinator is layout: coord:workspaceLayout();

		Assert:isTrue(layout:toolVisible(toolId: 'project_explorer', defaultVisible: true):current());
		layout:toggleTool(toolId: 'project_explorer');
		Assert:isFalse(cfgStore:loadToolVisible(toolId: 'project_explorer', defaultVisible: true));
		layout:toggleTool(toolId: 'project_explorer');
		Assert:isTrue(cfgStore:loadToolVisible(toolId: 'project_explorer', defaultVisible: true));

		coord:openProjectDir(dirPath: baseTmp);
		local Array of TreeNode is roots: explorer:rootNodes();
		Assert:areEqualInt(1, roots:length());
		local TreeNode is root: roots:get(index: 0);
		Assert:isTrue(root:expanded);
		# .git skipped; dirs first ('src'), then files ('app.json', 'README.md')
		Assert:areEqualInt(3, root:children:length());
		local TreeNode is srcNode: root:children:get(index: 0);
		Assert:areEqualString('src', srcNode:label);
		Assert:isFalse(srcNode:expanded);
		# Lazy: subdir is NOT loaded until expanded
		Assert:isFalse(srcNode:loaded);
		Assert:areEqualInt(0, srcNode:children:length());

		srcNode:expanded: true;
		explorer:onNodeToggled(node: srcNode);
		Assert:isTrue(srcNode:loaded);
		Assert:areEqualInt(1, srcNode:children:length());
		Assert:areEqualString('Main.spec', srcNode:children:get(index: 0):label);

		explorer:collapseAll();
		Assert:isFalse(root:expanded);
		explorer:expandAll();
		Assert:isTrue(root:expanded);
		Assert:isTrue(srcNode:expanded);

		coord:closeProject();
		Assert:areEqualInt(0, explorer:rootNodes():length());

		File:fileRemove(path: "{{srcDir}}/Main.spec");
		File:fileRemove(path: "{{baseTmp}}/README.md");
		File:fileRemove(path: "{{baseTmp}}/app.json");
		Dir:removeDir(path: srcDir);
		Dir:removeDir(path: gitDir);
		Dir:removeDir(path: baseTmp);
		coord:destroy();
	}

	Function is testProjectExplorerFilterAndHiddenToggle(){
		local String is baseTmp: "{{Uri:systemTempDir()}}/specifide_filter_test_{{Process:getPid()}}";
		local String is srcDir: "{{baseTmp}}/src";
		local String is subDir: "{{srcDir}}/nested";
		local String is gitDir: "{{baseTmp}}/.git";
		Dir:makeDirAll(path: subDir);
		Dir:makeDirAll(path: gitDir);
		File:fileWriteResult(path: "{{baseTmp}}/.env", content: "A=1\n"):isOk();
		File:fileWriteResult(path: "{{baseTmp}}/app.json", content: "{\"name\":\"app\",\"source\":\"src/nested/Deep.spec\"}\n"):isOk();
		File:fileWriteResult(path: "{{subDir}}/Deep.spec", content: "# deep\n"):isOk();
		File:fileWriteResult(path: "{{srcDir}}/Other.spec", content: "# other\n"):isOk();

		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			inspector: ProjectInspectorAdapter(),
			fileTreeProvider: FileTreeProviderAdapter(),
			host: NoOpIdeHost()
		);
		local IProjectExplorerCoordinator is explorer: coord:projectExplorer();
		coord:openProjectDir(dirPath: baseTmp);

		# Hidden dotfile (.env) excluded by default; .git always excluded
		Assert:isFalse(explorer:showHidden():current());
		Assert:areEqualInt(2, explorer:rootNodes():get(index: 0):children:length());

		# Toggle hidden files on -> .env appears, .git still hidden
		explorer:toggleShowHidden();
		Assert:isTrue(explorer:showHidden():current());
		Assert:areEqualInt(3, explorer:rootNodes():get(index: 0):children:length());

		# Whole-project filter matches nested/Deep.spec even when src was never expanded
		explorer:toggleFilter();
		Assert:isTrue(explorer:filterOpen():current());
		explorer:setFilterText(query: 'deep');
		local TreeNode is fRoot: explorer:rootNodes():get(index: 0);
		Assert:areEqualInt(1, fRoot:children:length());
		local TreeNode is fSrc: fRoot:children:get(index: 0);
		Assert:areEqualString('src', fSrc:label);
		Assert:isTrue(fSrc:expanded);
		local TreeNode is fNested: fSrc:children:get(index: 0);
		Assert:areEqualString('nested', fNested:label);
		Assert:areEqualString('Deep.spec', fNested:children:get(index: 0):label);

		# Closing filter clears query and restores full tree
		explorer:toggleFilter();
		Assert:isFalse(explorer:filterOpen():current());
		Assert:areEqualString('', explorer:filterText():current());
		Assert:areEqualInt(3, explorer:rootNodes():get(index: 0):children:length());

		Assert:isTrue(IdeIcons:shared:expandAllSvg:contains(needle: '#FFFFFF'));
		Assert:isTrue(IdeIcons:shared:collapseAllSvg:contains(needle: '#FFFFFF'));
		Assert:isTrue(IdeIcons:shared:filterSvg:contains(needle: '#FFFFFF'));
		Assert:isTrue(IdeIcons:shared:hiddenFilesSvg:contains(needle: '#FFFFFF'));

		coord:closeProject();
		coord:destroy();
		File:fileRemove(path: "{{subDir}}/Deep.spec");
		File:fileRemove(path: "{{srcDir}}/Other.spec");
		File:fileRemove(path: "{{baseTmp}}/.env");
		File:fileRemove(path: "{{baseTmp}}/app.json");
		Dir:removeDir(path: subDir);
		Dir:removeDir(path: srcDir);
		Dir:removeDir(path: gitDir);
		Dir:removeDir(path: baseTmp);
	}

	Function is testEditorTabsDirtyAndUnsavedDialogs(){
		local InMemoryFileStore is store: ();
		store:put(path: '/tmp/proj/Main.spec', content: 'line("hi");');
		store:put(path: '/tmp/proj/notes.md', content: '# Notes');
		local InMemoryProjectInspector is inspector: ();
		inspector:setEntry(dirPath: '/tmp/proj', kind: ProjectKind:SPEC_PROJECT);
		local NoOpIdeHost is host: ();

		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			inspector: inspector,
			fileStore: store,
			host: host
		);
		local IEditorCoordinator is ed: coord:editor();
		local IProjectExplorerCoordinator is explorer: coord:projectExplorer();
		coord:openProjectDir(dirPath: '/tmp/proj');

		# Double-clicking a file opens a tab; double-clicking again reuses it
		explorer:onFileActivated(node: TreeNode(id: '/tmp/proj/Main.spec', label: 'Main.spec', expandable: false));
		Assert:isTrue(ed:hasOpenDoc():current());
		Assert:areEqualInt(1, ed:tabTitles():current():length());
		Assert:areEqualString('Main.spec', ed:tabTitles():current():get(index: 0));
		Assert:areEqualString('line("hi");', ed:documentText():current());

		explorer:onFileActivated(node: TreeNode(id: '/tmp/proj/Main.spec', label: 'Main.spec', expandable: false));
		Assert:areEqualInt(1, ed:tabTitles():current():length());

		# Open second file and verify syntax options
		explorer:onFileActivated(node: TreeNode(id: '/tmp/proj/notes.md', label: 'notes.md', expandable: false));
		Assert:areEqualInt(2, ed:tabTitles():current():length());
		Assert:isTrue(ed:syntax():getVisible():current());

		# Mark dirty and test Cancel / Save / Discard on close tab, close project, and quit
		ed:onDocumentEdited(nextText: '# Updated');
		Assert:isTrue(ed:isActiveDirty());
		Assert:areEqualString('notes.md •', ed:tabTitles():current():get(index: 1));

		ed:requestCloseTab(idx: 1);
		Assert:isTrue(ed:unsavedDialogOpen():current());
		ed:cancelUnsavedDialog();
		Assert:isFalse(ed:unsavedDialogOpen():current());
		Assert:areEqualInt(2, ed:tabTitles():current():length());

		ed:requestCloseTab(idx: 1);
		ed:confirmSaveAndContinue();
		Assert:isFalse(ed:unsavedDialogOpen():current());
		Assert:areEqualInt(1, ed:tabTitles():current():length());
		Assert:areEqualString('# Updated', store:readText(path: '/tmp/proj/notes.md'));

		# Dirty tab blocks closeProject until confirmed
		ed:onDocumentEdited(nextText: 'line("dirty");');
		coord:closeProject();
		Assert:isTrue(ed:unsavedDialogOpen():current());
		Assert:areEqualString('workspace', coord:activeRoute():current());
		ed:confirmDiscardAndContinue();
		Assert:areEqualString('welcome', coord:activeRoute():current());
		Assert:isFalse(ed:hasOpenDoc():current());

		# Re-open, dirty, quit prompts and Discard exits
		coord:openProjectDir(dirPath: '/tmp/proj');
		ed:openFile(filePath: '/tmp/proj/Main.spec');
		ed:onDocumentEdited(nextText: 'dirty');
		coord:requestQuit();
		Assert:isTrue(ed:unsavedDialogOpen():current());
		Assert:isFalse(host:exitRequested);
		ed:confirmDiscardAndContinue();
		Assert:isTrue(host:exitRequested);
		coord:destroy();
	}

	Function is testEntryPointClassifierRules(){
		Assert:areEqualString('App', EntryPointClassifier:detectRunnableClassName(source: "Class is App {\n\tInt is x: 1;\n}\n"));
		Assert:areEqualString('Main', EntryPointClassifier:detectRunnableClassName(source: "Class is Main {\n\treplace Function is init(){}\n}\n"));
		Assert:areEqualString('CliApp', EntryPointClassifier:detectRunnableClassName(source: "Class is CliApp {\n\treplace Function is init(Map of String is args){}\n}\n"));
		Assert:areEqualString('', EntryPointClassifier:detectRunnableClassName(source: "Class is Service {\n\treplace Function is init(String is req){}\n}\n"));
		Assert:areEqualString('', EntryPointClassifier:detectRunnableClassName(source: "Interface is IFoo {\n\tFunction is run();\n}\n"));
		Assert:areEqualString('', EntryPointClassifier:detectRunnableClassName(source: "Enum is Mode { A, B }\n"));
		Assert:areEqualString('', EntryPointClassifier:detectRunnableClassName(source: "Class of SpecUnitTest is TestFoo {}\n"));
	}

	Function is testRunConfigsSettingsStoreAndCommandBuilder(){
		local String is baseTmp: "{{Uri:systemTempDir()}}/specifide_settings_test_{{Process:getPid()}}";
		Dir:makeDirAll(path: baseTmp);
		local ProjectSettingsStoreAdapter is realStore: ();
		local ProjectSettings is ps: ();
		ps:activeRunConfigId: 'custom_1';
		ps:activeEntryPath: 'src/Tool.spec';
		ps:customRunConfigs:add(item: RunConfig(
			id: 'custom_1',
			name: 'Fast Opt',
			isBuiltIn: false,
			command: RunCommandKind:RUN,
			optLevel: '2',
			lto: RunLtoMode:ON,
			noCache: true,
			verbose: true,
			programArgs: '--flag hello'
		));
		Assert:isTrue(realStore:save(projectDir: baseTmp, settings: ps));
		local ProjectSettings is loaded: realStore:load(projectDir: baseTmp);
		Assert:areEqualString('custom_1', loaded:activeRunConfigId);
		Assert:areEqualString('src/Tool.spec', loaded:activeEntryPath);
		Assert:areEqualInt(1, loaded:customRunConfigs:length());
		Assert:areEqualString('Fast Opt', loaded:customRunConfigs:get(index: 0):name);
		Assert:isTrue(loaded:customRunConfigs:get(index: 0):lto == RunLtoMode:ON);

		local RunConfig is dbg: RunConfig:defaultDebug();
		local EntryPointInfo is mainEp: (
			filePath: "{{baseTmp}}/src/Main.spec",
			relPath: 'src/Main.spec',
			className: 'Main',
			label: 'demo (src/Main.spec)',
			isManifestSource: true
		);
		local String is dbgCmd: RunCommandBuilder:buildCommand(
			projectDir: baseTmp,
			manifestPath: "{{baseTmp}}/demo.json",
			entry: mainEp,
			cfg: dbg
		);
		Assert:isTrue(dbgCmd:contains(needle: 'specbuild'));
		Assert:isTrue(dbgCmd:contains(needle: '--debug'));

		local EntryPointInfo is altEp: (
			filePath: "{{baseTmp}}/src/Alt.spec",
			relPath: 'src/Alt.spec',
			className: 'Alt',
			label: 'Alt (src/Alt.spec)',
			isManifestSource: false
		);
		local String is altCmd: RunCommandBuilder:buildCommand(
			projectDir: baseTmp,
			manifestPath: '',
			entry: altEp,
			cfg: loaded:customRunConfigs:get(index: 0)
		);
		Assert:isTrue(altCmd:contains(needle: '-i'));
		Assert:isTrue(altCmd:contains(needle: '--opt 2'));
		Assert:isTrue(altCmd:contains(needle: '--lto'));
		Assert:isTrue(altCmd:contains(needle: '--no-cache'));
		Assert:isTrue(altCmd:contains(needle: '--flag hello'));

		File:fileRemove(path: ProjectSettingsStoreAdapter:settingsPath(projectDir: baseTmp));
		Dir:removeDir(path: IdePaths:joinPath(dirPath: baseTmp, entry: '.specifide'));
		Dir:removeDir(path: baseTmp);
	}

	Function is testRunCoordinatorUnsavedPromptAndTerminals(){
		local InMemoryFileStore is fileStore: ();
		fileStore:put(path: '/tmp/run_proj/Main.spec', content: 'line("hi");');
		local InMemoryProjectInspector is inspector: ();
		inspector:setEntry(dirPath: '/tmp/run_proj', kind: ProjectKind:SPEC_PROJECT);
		local InMemoryParserService is parserSvc: ();
		parserSvc:setEntries(entries: Array([
			EntryPointInfo(
				filePath: '/tmp/run_proj/Main.spec',
				relPath: 'src/Main.spec',
				className: 'Main',
				label: 'demo (src/Main.spec)',
				isManifestSource: true
			)
		]));
		local InMemoryProjectSettingsStore is settingsStore: ();
		local NoOpIdeHost is host: ();
		local Array of NoOpPtyPort is ptys: Array();
		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			inspector: inspector,
			fileStore: fileStore,
			settingsStore: settingsStore,
			parserService: parserSvc,
			ptyFactory: local Function of IPtyPort(){
				local NoOpPtyPort is p: ();
				ptys:add(item: p);
				return p as IPtyPort;
			},
			host: host
		);
		local IRunCoordinator is run: coord:run();
		local IEditorCoordinator is ed: coord:editor();
		local ITerminalsCoordinator is terms: coord:terminals();

		coord:openProjectDir(dirPath: '/tmp/run_proj');
		coord:drainBackgroundWork();
		Assert:areEqualInt(1, run:entryPointLabels():current():length());
		Assert:areEqualInt(2, run:configNames():current():length());

		# Built-in Debug cannot be deleted
		run:deleteConfig();
		Assert:areEqualInt(2, run:configNames():current():length());

		# Duplicate creates editable custom config persisted in store
		run:duplicateConfig();
		Assert:areEqualInt(3, run:configNames():current():length());
		Assert:isTrue(run:canDeleteEdit():current());
		run:setEditName(value: 'My Custom');
		run:saveEdit();
		Assert:isTrue(settingsStore:saveCount > 0);
		Assert:areEqualString('My Custom', run:configNames():current():get(index: 2));

		# Dirty doc prompts before Run; Cancel aborts; Discard launches terminal tab
		ed:openFile(filePath: '/tmp/run_proj/Main.spec');
		ed:onDocumentEdited(nextText: 'line("edited");');
		run:triggerCommand(kind: RunCommandKind:RUN, useOverride: false);
		Assert:isTrue(ed:unsavedDialogOpen():current());
		Assert:areEqualInt(0, terms:tabCount());
		ed:cancelUnsavedDialog();
		Assert:areEqualInt(0, terms:tabCount());

		run:triggerCommand(kind: RunCommandKind:RUN, useOverride: false);
		ed:confirmDiscardAndContinue();
		Assert:areEqualInt(1, terms:tabCount());
		Assert:isTrue(ptys:get(index: 0):spawned);
		Assert:isTrue(ptys:get(index: 0):writtenText:contains(needle: 'specbuild'));

		# Verify new icons use #FFFFFF for luminance-based tinting
		Assert:isTrue(IdeIcons:shared:runSvg:contains(needle: '#FFFFFF'));
		Assert:isTrue(IdeIcons:shared:buildSvg:contains(needle: '#FFFFFF'));
		Assert:isTrue(IdeIcons:shared:gearSvg:contains(needle: '#FFFFFF'));
		Assert:isTrue(IdeIcons:shared:newTermSvg:contains(needle: '#FFFFFF'));
		Assert:isTrue(IdeIcons:shared:scrollLockSvg:contains(needle: '#FFFFFF'));

		coord:destroy();
		Assert:isTrue(ptys:get(index: 0):closed);
	}

	Function is testHeadlessBuildEventsAndSmartLaunch(){
		# AppKind detection
		Assert:isTrue(EntryPointClassifier:detectAppKind(source: "['base', 'suit', SuitApp]") == AppKind:GUI);
		Assert:isTrue(EntryPointClassifier:detectAppKind(source: "['base', 'theo', TheoApp]") == AppKind:THEO_TUI);
		Assert:isTrue(EntryPointClassifier:detectAppKind(source: "['base', 'sys', as Output()]") == AppKind:CLI_TUI);

		# LaunchMode resolution
		local BuildLaunchPlan is pGui: (appKind: AppKind:GUI, launchMode: LaunchMode:AUTO);
		Assert:isTrue(pGui:effectiveLaunchMode() == LaunchMode:GUI);
		local BuildLaunchPlan is pTheo: (appKind: AppKind:THEO_TUI, launchMode: LaunchMode:AUTO);
		Assert:isTrue(pTheo:effectiveLaunchMode() == LaunchMode:TERMINAL_WINDOW);
		local BuildLaunchPlan is pTheoTab: (appKind: AppKind:THEO_TUI, launchMode: LaunchMode:TERMINAL_TAB);
		Assert:isTrue(pTheoTab:effectiveLaunchMode() == LaunchMode:TERMINAL_TAB);

		# NDJSON BuildEvent parsing
		local BuildEvent is evPass: BuildEvent:parseJsonLine(
			rawLine: '{"type":"pass_done","origin":"spec","phase":"opt","index":6,"total":14,"name":"arc-borrow","order":19,"ms":42,"functionsVisited":120}'
		);
		Assert:areEqualString('pass_done', evPass:eventType);
		Assert:areEqualString('arc-borrow', evPass:name);
		Assert:areEqualInt(42, evPass:ms);

		# End-to-end headless build -> auto Theo standalone terminal window + Run monitor
		local NoOpBuildServicePort is buildSvc: ();
		local NoOpAppRunnerPort is appRunner: ();
		local NoOpIdeHost is host: ();
		local InMemoryProjectInspector is inspector: ();
		inspector:setEntry(dirPath: '/tmp/theo_proj', kind: ProjectKind:SPEC_PROJECT);
		local InMemoryParserService is parserSvc: ();
		parserSvc:setEntries(entries: Array([
			EntryPointInfo(
				filePath: '/tmp/theo_proj/src/Main.spec',
				relPath: 'src/Main.spec',
				className: 'Main',
				label: 'Main (src/Main.spec)',
				isManifestSource: true,
				appKind: AppKind:THEO_TUI
			)
		]));
		local IdeCoordinator is coord: (
			inspector: inspector,
			parserService: parserSvc,
			buildService: buildSvc,
			appRunner: appRunner,
			useHeadlessBuild: true,
			host: host
		);
		coord:openProjectDir(dirPath: '/tmp/theo_proj');
		coord:drainBackgroundWork();
		coord:run():triggerCommand(kind: RunCommandKind:RUN, useOverride: false);
		Assert:isTrue(buildSvc:running);
		Assert:areEqualString('specbuild', buildSvc:lastCommand);

		buildSvc:pushEvent(ev: BuildEvent:parseJsonLine(
			rawLine: '{"type":"stage_start","origin":"spec","phase":"opt","n":4,"total":6,"label":"optimizing IR"}'
		));
		buildSvc:pushEvent(ev: evPass);
		buildSvc:pushEvent(ev: BuildEvent:parseJsonLine(
			rawLine: '{"type":"metrics","origin":"spec","cpuPct":150,"peakCpuPct":400,"memKb":65536,"peakMemKb":131072,"activeThreads":4,"maxThreads":8}'
		));
		buildSvc:pushEvent(ev: BuildEvent:parseJsonLine(
			rawLine: '{"type":"build_done","origin":"specbuild","ok":true,"cancelled":false,"exitCode":0,"command":"build","output":"/tmp/theo_proj/bin/theo_proj","totalMs":1200}'
		));
		coord:drainBackgroundWork();

		local IBuildCoordinator is bCoord: coord:build();
		Assert:isFalse(bCoord:running():current());
		Assert:isTrue(bCoord:passesText():current():contains(needle: 'arc-borrow'));
		Assert:isTrue(bCoord:metricsText():current():contains(needle: 'CPU: 150%'));
		Assert:isTrue(host:secondaryOpen);
		Assert:isTrue(appRunner:attachedPid > 0);
		Assert:isTrue(coord:runMonitor():running():current());
		coord:destroy();
	}
}
