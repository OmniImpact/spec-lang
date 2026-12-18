#! Package specifide:coordinator:interfaces
#! Slim root capability interface for the `specifide` IDE shell, composing feature coordinators.

## Hoisted CIMV interface consumed by `specifide` root/shell views.
Interface is IIdeCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', [IProjectExplorerCoordinator, IProjectPropsCoordinator, IWizardCoordinator, IWorkspaceLayoutCoordinator]]
	];

	## Feature coordinator for the new-project setup wizard.
	Function of IWizardCoordinator is wizard();

	## Feature coordinator for the `Project Properties` tool window.
	Function of IProjectPropsCoordinator is projectProps();

	## Feature coordinator for the `Project Explorer` file tree.
	Function of IProjectExplorerCoordinator is projectExplorer();

	## Feature coordinator for dockable toolbar layout and tool visibility toggles.
	Function of IWorkspaceLayoutCoordinator is workspaceLayout();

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

	## Open editor tab titles in the workspace central Tab Area.
	Function of StringListEmitter is editorTabTitles();

	## Active editor tab index in the workspace central Tab Area.
	Function of IntEmitter is activeEditorTabIndex();

	## Selects the editor tab at [idx].
	Function is selectEditorTab(Int is idx);

	## Closes the editor tab at [idx].
	Function is closeEditorTab(Int is idx);
}
