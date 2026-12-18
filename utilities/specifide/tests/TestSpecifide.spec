#! specunit: suite
#! Headless SuitApp and FileDialog UI tests for `specifide`.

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
		['specifide', 'model', ProjectKind],
		['specifide', 'coordinator', IdeCoordinator],
		['specifide', 'coordinator', 'interfaces', [InMemoryProjectInspector, InMemoryProjectScaffolderPort, InMemoryRecentStore, NoOpIdeHost]],
		['specifide', 'util', [IdeConstants, IdeHostAdapter, ProjectInspectorAdapter]],
		['specifide', 'view', IdeRootView]
	];

	replace [Str] is testGroup: ['utilities', 'specifide'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testFileDialogHooks(){
		local String is baseTmp: "{{Uri:systemTempDir()}}/specifide_ui_test_{{Process:getPid()}}";
		local String is projDir: "{{baseTmp}}/my_spec_proj";
		local String is conflictDir: "{{baseTmp}}/conflict_dir";
		local String is conflictSrc: "{{conflictDir}}/src";
		Dir:makeDirAll(path: projDir);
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
		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			inspector: inspector,
			host: NoOpIdeHost()
		);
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
		Dir:removeDir(path: conflictSrc);
		Dir:removeDir(path: conflictDir);
		Dir:removeDir(path: baseTmp);
	}

	Function is testHeadlessNavStackAndWizardUi(){
		local InMemoryProjectInspector is inspector: ();
		inspector:setEntry(dirPath: '/tmp/alpha_proj', kind: ProjectKind:SPEC_PROJECT);
		inspector:setEntry(dirPath: '/tmp/new_proj', kind: ProjectKind:INITIALIZABLE_DIR);
		local InMemoryProjectScaffolderPort is scaffolderPort: ();
		local NoOpIdeHost is host: ();

		local IdeCoordinator is coord: (
			recentStore: InMemoryRecentStore(),
			inspector: inspector,
			host: host
		);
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
		coord:destroy();

		local SuitApp is wizApp: (title: IdeConstants:APP_TITLE, width: 900, height: 640);
		wizApp:setTheme(theme: Theme:forPreset(preset: ThemePreset:DARK));
		local IdeHostAdapter is uiHost: (app: wizApp);
		local IdeCoordinator is uiCoord: (
			recentStore: InMemoryRecentStore(),
			inspector: inspector,
			scaffolder: scaffolderPort,
			host: uiHost
		);
		wizApp:setRootView(view: IdeRootView(coord: uiCoord));
		uiCoord:onFolderDialogSelect(paths: Array(['/tmp/new_proj']));
		wizApp:runHeadless(durationMs: 60);
		Assert:areEqualString('wizard', uiCoord:activeRoute():current());
		uiCoord:destroy();
	}
}
