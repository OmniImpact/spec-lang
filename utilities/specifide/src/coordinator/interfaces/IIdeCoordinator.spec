#! Package specifide:coordinator:interfaces
#! Slim root capability interface for the `specifide` IDE shell, composing feature coordinators.

## Hoisted CIMV interface consumed by `specifide` root/shell views.
Interface is IIdeCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', [
			IBuildCoordinator, IDebugCoordinator, IDocsCoordinator, IEditorCoordinator, IEditorHost, ILintCoordinator,
			IProjectExplorerCoordinator, IProjectPropsCoordinator, IRunCoordinator, IRunMonitorCoordinator,
			ISettingsCoordinator, ITerminalsCoordinator, ITestCoordinator, IWizardCoordinator, IWorkspaceLayoutCoordinator
		]]
	];

	## Feature coordinator for the new-project setup wizard.
	Function of IWizardCoordinator is wizard();

	## Feature coordinator for the `Project Properties` tool window.
	Function of IProjectPropsCoordinator is projectProps();

	## Feature coordinator for the `Project Explorer` file tree.
	Function of IProjectExplorerCoordinator is projectExplorer();

	## Feature coordinator for dockable toolbar layout and tool visibility toggles.
	Function of IWorkspaceLayoutCoordinator is workspaceLayout();

	## Feature coordinator for open editor tabs, editing commands, and unsaved-changes prompts.
	Function of IEditorCoordinator is editor();

	## Feature coordinator for entry-point discovery, Run configs, and build/run launches.
	Function of IRunCoordinator is run();

	## Feature coordinator for the dockable `Build` tool window.
	Function of IBuildCoordinator is build();

	## Feature coordinator for the dockable `Run` monitoring tool window.
	Function of IRunMonitorCoordinator is runMonitor();

	## Feature coordinator for the dockable `Debug` tool window.
	Function of IDebugCoordinator is debug();

	## Feature coordinator for the dockable `Lint` tool window.
	Function of ILintCoordinator is lint();

	## Feature coordinator for the dockable `Tests` tool window.
	Function of ITestCoordinator is tests();

	## Feature coordinator for the main-area `Settings` tab.
	Function of ISettingsCoordinator is settings();

	## Feature coordinator for the dockable `Docs` browser and main-area documentation tab.
	Function of IDocsCoordinator is docs();

	## Opens or focuses the `Settings` tab in the main area.
	Function is openSettings();

	## Builds the active target with `--debug` and launches a DAP debugging session.
	Function is startDebug();

	## Feature coordinator for the dockable `Terminals` tool window.
	Function of ITerminalsCoordinator is terminals();

	## Attaches the concrete [IEditorHost] adapter to the editor coordinator.
	Function is bindEditorHost(IEditorHost is editorHost);

	## Route name (`'welcome'`, `'wizard'`, or `'workspace'`) driving the root [NavStack].
	Function of TextEmitter is activeRoute();

	## Active window/project title.
	Function of TextEmitter is projectTitle();

	## Active project directory path (empty on welcome/wizard screens).
	Function of TextEmitter is activeProjectDir();

	## Ordered MRU list of recent project directory paths.
	Function of StringListEmitter is recentProjects();

	## `true` when [recentProjects] is non-empty.
	Function of BoolEmitter is hasRecentProjects();

	## `true` when [recentProjects] is empty.
	Function of BoolEmitter is noRecentProjects();

	## Status bar message emitter.
	Function of TextEmitter is statusText();

	## About dialog visibility emitter.
	Function of BoolEmitter is aboutOpen();

	## Shared file/folder picker visibility emitter.
	Function of BoolEmitter is folderDialogOpen();

	## Shared file/folder picker directory-mode emitter (`true` = directories, `false` = files).
	Function of BoolEmitter is folderDialogDirMode();

	## Shared file/folder picker save-mode emitter (`true` = save dialog, `false` = open dialog).
	Function of BoolEmitter is folderDialogSaveMode();

	## Shared file/folder picker title emitter.
	Function of TextEmitter is folderDialogTitle();

	## Opens the Open Project folder dialog.
	Function is requestOpenProject();

	## Enters the new-project wizard on Step 1 (Directory Selection).
	Function is requestNewProject();

	## Opens the selected [dirPath] (from FileDialog or recent list).
	Function is openProjectDir(String is dirPath);

	## Callback for `FileDialog:onSelect` receiving [paths].
	Function is onFolderDialogSelect(Array of String is paths);

	## Callback for `FileDialog:onCancel`.
	Function is onFolderDialogCancel();

	## Opens the recent project at [idx] in [recentProjects].
	Function is openRecentAt(Int is idx);

	## Removes [dirPath] from [recentProjects] and persists the change.
	Function is removeRecentProject(String is dirPath);

	## Removes the recent project at [idx] from [recentProjects] and persists the change.
	Function is removeRecentAt(Int is idx);

	## Closes the current project and returns to the recent-projects welcome screen.
	Function is closeProject();

	## Requests application exit.
	Function is requestQuit();

	## Opens the About dialog.
	Function is openAbout();

	## Closes the About dialog.
	Function is closeAbout();

	## Returns a custom SVG icon string for compliant Spec project directories, or `''` otherwise.
	Function of String is folderIconSvg(String is dirPath);

	## Returns `''` if [dirPath] is selectable as a project/initializable directory, or a conflict message.
	Function of String is validateProjectDir(String is dirPath);
}
