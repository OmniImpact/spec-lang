#! specunit: suite
#! Headless core (model, sub-coordinators, ports, adapters, wizard, templates) tests for `specifide`.

Class of SpecUnitTest is TestSpecifideCore{
	replace [String] is namespace: ['specifide', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Process(), as Uri()]],
		['base', 'wardrobe', TreeNode],
		['specifide', 'model', [IdeScreen, IdeState, PlannedFile, ProjectKind, ProjectProps, ProjectTemplate, WizardConfig]],
		['specifide', 'coordinator', IdeCoordinator],
		['specifide', 'coordinator', 'interfaces', [
			IProjectExplorerCoordinator, IProjectPropsCoordinator, IWizardCoordinator, IWorkspaceLayoutCoordinator,
			InMemoryAppConfigStore, InMemoryProjectInspector,
			InMemoryProjectScaffolderPort, InMemoryRecentStore, NoOpIdeHost
		]],
		['specifide', 'util', [FileTreeProviderAdapter, IdeConstants, IdeIcons, ProjectInspectorAdapter, ProjectManifestStoreAdapter, ProjectTemplateGenerator]]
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
}
