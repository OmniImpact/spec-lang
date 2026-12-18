#! Package specifide:coordinator:interfaces
#! Hoisted capability interface for the `specifide` IDE coordinator.

## Hoisted CIMV interface consumed by `specifide` views.
Interface is IIdeCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode]
	];

	## Route name (`'welcome'` or `'workspace'`) driving the root [NavStack].
	Function of TextEmitter is activeRoute();

	## Active window/project title.
	Function of TextEmitter is projectTitle();

	## Active project directory path (empty on welcome screen).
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

	## Folder-picker dialog visibility emitter.
	Function of BoolEmitter is folderDialogOpen();

	## Folder/file dialog directory-mode emitter (`true` = directories, `false` = files).
	Function of BoolEmitter is folderDialogDirMode();

	## Folder/file dialog title emitter.
	Function of TextEmitter is folderDialogTitle();

	## Opens the Open Project folder dialog.
	Function is requestOpenProject();

	## Enters the new-project wizard on Step 1 (Directory Selection).
	Function is requestNewProject();

	## Opens the folder dialog to pick the target directory for the wizard.
	Function is browseWizardDir();

	## Opens the folder dialog to pick a custom standard library directory.
	Function is browseCustomStdlib();

	## Opens the file dialog to pick the `speclint` binary path.
	Function is browseSpeclint();

	## Opens the file dialog to pick the `specunit` binary path.
	Function is browseSpecunit();

	## Opens the file dialog to pick the `specbuild` binary path.
	Function is browseSpecbuild();

	## Opens the folder dialog to pick the Spec source repository directory.
	Function is browseSpecSource();

	## Updates the wizard's target directory path and refreshes directory contents.
	Function is setWizardTargetDir(String is dirPath);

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

	## Active wizard step route (`'directory'`, `'properties'`, `'configuration'`, `'template'`, `'confirmation'`).
	Function of TextEmitter is wizardStepRoute();

	## Header title for the active wizard step.
	Function of TextEmitter is wizardStepTitle();

	## Primary continue/create button label (`'Continue'` or `'Create'`).
	Function of TextEmitter is wizardNextLabel();

	## Validation or creation error message in the wizard.
	Function of TextEmitter is wizardError();

	## Target directory path being initialized in the wizard.
	Function of TextEmitter is wizardTargetDir();

	## Wizard project name emitter.
	Function of TextEmitter is wizardProjectName();

	## Wizard project version emitter.
	Function of TextEmitter is wizardVersion();

	## Wizard project description emitter.
	Function of TextEmitter is wizardDescription();

	## Wizard project category emitter.
	Function of TextEmitter is wizardCategory();

	## Wizard scaling index emitter (`0` = Logical Points, `1` = Physical Pixels).
	Function of IntEmitter is wizardScalingIndex();

	## Label for the default standard library radio option.
	Function of TextEmitter is wizardDefaultStdlibLabel();

	## `true` if a default standard library was detected.
	Function of BoolEmitter is wizardHasDefaultStdlib();

	## `true` when the default standard library radio is selected.
	Function of BoolEmitter is wizardUseDefaultStdlib();

	## `true` when the custom standard library radio is selected.
	Function of BoolEmitter is wizardUseCustomStdlib();

	## Custom standard library path emitter.
	Function of TextEmitter is wizardCustomStdlibPath();

	## `stb_image` dependency toggle.
	Function of BoolEmitter is wizardStbImage();

	## `miniaudio` dependency toggle.
	Function of BoolEmitter is wizardMiniaudio();

	## `ffmpeg` dependency toggle.
	Function of BoolEmitter is wizardFfmpeg();

	## Preferred `speclint` binary path.
	Function of TextEmitter is wizardSpeclintPath();

	## Preferred `specunit` binary path.
	Function of TextEmitter is wizardSpecunitPath();

	## Preferred `specbuild` binary path.
	Function of TextEmitter is wizardSpecbuildPath();

	## `Use Spec Source Repository` toggle.
	Function of BoolEmitter is wizardUseSpecSource();

	## Spec source repository path (`specSourcePath`).
	Function of TextEmitter is wizardSpecSourcePath();

	## Selected template index (`0..11`).
	Function of IntEmitter is wizardTemplateIndex();

	## Selected template description.
	Function of TextEmitter is wizardTemplateDesc();

	## Plain-text settings summary shown on the confirmation screen.
	Function of TextEmitter is wizardSummaryText();

	## Returns existing directory [TreeNode]s for Wizard Step 1.
	Function of Array of TreeNode is wizardDirTreeNodes();

	## Returns planned file [TreeNode]s for Wizard Step 5.
	Function of Array of TreeNode is wizardConfirmTreeNodes();

	## Returns display rows for Wizard Step 4 template selection.
	Function of Array of Array of String is wizardTemplateRows();

	## Open editor tab titles in the workspace central Tab Area.
	Function of StringListEmitter is editorTabTitles();

	## Active editor tab index in the workspace central Tab Area.
	Function of IntEmitter is activeEditorTabIndex();

	## Selects the editor tab at [idx].
	Function is selectEditorTab(Int is idx);

	## Closes the editor tab at [idx].
	Function is closeEditorTab(Int is idx);

	## Returns the saved dockable toolbar layout JSON string.
	Function of String is toolbarLayout();

	## Persists the dockable toolbar layout [json].
	Function is saveToolbarLayout(String is json);

	## Moves back in the wizard (or returns to Welcome from Step 1).
	Function is wizardBack();

	## Validates and advances the wizard (or creates the project on Step 5).
	Function is wizardContinue();

	## Cancels the wizard and returns to Welcome.
	Function is wizardCancel();

	## Sets wizard project name.
	Function is setWizardProjectName(String is value);

	## Sets wizard project version.
	Function is setWizardVersion(String is value);

	## Sets wizard project description.
	Function is setWizardDescription(String is value);

	## Sets wizard project category.
	Function is setWizardCategory(String is value);

	## Sets wizard scaling mode (`0` = Logical Points, `1` = Physical Pixels).
	Function is setWizardScalingIndex(Int is idx);

	## Selects default (`true`) or custom (`false`) standard library.
	Function is setWizardUseDefaultStdlib(Boolean is useDefault);

	## Sets custom standard library path.
	Function is setWizardCustomStdlibPath(String is value);

	## Toggles `stb_image` multimedia dependency.
	Function is setWizardStbImage(Boolean is enabled);

	## Toggles `miniaudio` multimedia dependency.
	Function is setWizardMiniaudio(Boolean is enabled);

	## Toggles `ffmpeg` multimedia dependency.
	Function is setWizardFfmpeg(Boolean is enabled);

	## Sets preferred `speclint` binary path.
	Function is setWizardSpeclintPath(String is value);

	## Sets preferred `specunit` binary path.
	Function is setWizardSpecunitPath(String is value);

	## Sets preferred `specbuild` binary path.
	Function is setWizardSpecbuildPath(String is value);

	## Toggles `Use Spec Source Repository`.
	Function is setWizardUseSpecSource(Boolean is enabled);

	## Sets `specSourcePath` for the Spec source repository.
	Function is setWizardSpecSourcePath(String is value);

	## Selects the starter template at [idx].
	Function is setWizardTemplateIndex(Int is idx);

	## Visibility emitter for the dockable `Project Properties` tool window (defaults to `true`).
	Function of BoolEmitter is projectPropsVisible();

	## Toggles visibility of the dockable `Project Properties` tool window.
	Function is toggleProjectProps();

	## Sets visibility of the dockable `Project Properties` tool window.
	Function is setProjectPropsVisible(Boolean is visible);

	## Active project manifest filename emitter shown in the `Project Properties` panel.
	Function of TextEmitter is projPropsManifestFile();

	## Active project name emitter in the `Project Properties` panel.
	Function of TextEmitter is projPropsName();

	## Active project version emitter in the `Project Properties` panel.
	Function of TextEmitter is projPropsVersion();

	## Active project description emitter in the `Project Properties` panel.
	Function of TextEmitter is projPropsDescription();

	## Active project category emitter in the `Project Properties` panel.
	Function of TextEmitter is projPropsCategory();

	## Active project scaling index emitter (`0` = Logical Points, `1` = Physical Pixels).
	Function of IntEmitter is projPropsScalingIndex();

	## Save/validation status message emitter in the `Project Properties` panel.
	Function of TextEmitter is projPropsStatus();

	## Sets active project name in the `Project Properties` panel.
	Function is setProjPropsName(String is value);

	## Sets active project version in the `Project Properties` panel.
	Function is setProjPropsVersion(String is value);

	## Sets active project description in the `Project Properties` panel.
	Function is setProjPropsDescription(String is value);

	## Sets active project category in the `Project Properties` panel.
	Function is setProjPropsCategory(String is value);

	## Sets active project scaling mode (`0` = Logical Points, `1` = Physical Pixels).
	Function is setProjPropsScalingIndex(Int is idx);

	## Validates and writes edited `Project Properties` fields back to the project's `specbuild` manifest.
	Function is saveProjectProps();

	## `true` when any `Project Properties` field differs from the last saved manifest.
	Function of BoolEmitter is projPropsDirty();

	## `true` when `Project Name` differs from the last saved manifest.
	Function of BoolEmitter is projPropsNameDirty();

	## `true` when `Version` differs from the last saved manifest.
	Function of BoolEmitter is projPropsVersionDirty();

	## `true` when `Description` differs from the last saved manifest.
	Function of BoolEmitter is projPropsDescriptionDirty();

	## `true` when `Category` differs from the last saved manifest.
	Function of BoolEmitter is projPropsCategoryDirty();

	## `true` when `Scaling Type` differs from the last saved manifest.
	Function of BoolEmitter is projPropsScalingDirty();
}
