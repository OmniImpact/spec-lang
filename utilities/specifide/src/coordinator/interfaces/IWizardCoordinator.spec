#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for the 5-step new-project setup wizard.

## Feature coordinator interface consumed by `WizardView`.
Interface is IWizardCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode]
	];

	## Active wizard step route (`'directory'`, `'properties'`, `'configuration'`, `'template'`, `'confirmation'`).
	Function of TextEmitter is stepRoute();

	## Header title for the active wizard step.
	Function of TextEmitter is stepTitle();

	## Primary continue/create button label (`'Continue'` or `'Create'`).
	Function of TextEmitter is nextLabel();

	## Validation or creation error message in the wizard.
	Function of TextEmitter is error();

	## Target directory path being initialized in the wizard.
	Function of TextEmitter is targetDir();

	## Wizard project name emitter.
	Function of TextEmitter is projectName();

	## Wizard project version emitter.
	Function of TextEmitter is version();

	## Wizard project description emitter.
	Function of TextEmitter is description();

	## Wizard project category emitter.
	Function of TextEmitter is category();

	## Wizard scaling index emitter (`0` = Logical Points, `1` = Physical Pixels).
	Function of IntEmitter is scalingIndex();

	## Label for the default standard library radio option.
	Function of TextEmitter is defaultStdlibLabel();

	## `true` if a default standard library was detected.
	Function of BoolEmitter is hasDefaultStdlib();

	## `true` when the default standard library radio is selected.
	Function of BoolEmitter is useDefaultStdlib();

	## `true` when the custom standard library radio is selected.
	Function of BoolEmitter is useCustomStdlib();

	## Custom standard library path emitter.
	Function of TextEmitter is customStdlibPath();

	## `stb_image` dependency toggle.
	Function of BoolEmitter is stbImage();

	## `miniaudio` dependency toggle.
	Function of BoolEmitter is miniaudio();

	## `ffmpeg` dependency toggle.
	Function of BoolEmitter is ffmpeg();

	## Preferred `speclint` binary path.
	Function of TextEmitter is speclintPath();

	## Preferred `specunit` binary path.
	Function of TextEmitter is specunitPath();

	## Preferred `spec` compiler binary path.
	Function of TextEmitter is compilerPath();

	## `Use Spec Source Repository` toggle.
	Function of BoolEmitter is useSpecSource();

	## Spec source repository path (`specSourcePath`).
	Function of TextEmitter is specSourcePath();

	## Selected template index (`0..11`).
	Function of IntEmitter is templateIndex();

	## Selected template description.
	Function of TextEmitter is templateDesc();

	## Plain-text settings summary shown on the confirmation screen.
	Function of TextEmitter is summaryText();

	## Returns existing directory [TreeNode]s for Wizard Step 1.
	Function of Array of TreeNode is dirTreeNodes();

	## Returns planned file [TreeNode]s for Wizard Step 5.
	Function of Array of TreeNode is confirmTreeNodes();

	## Returns display rows for Wizard Step 4 template selection.
	Function of Array of Array of String is templateRows();

	## Moves back in the wizard (or returns to Welcome from Step 1).
	Function is back();

	## Validates and advances the wizard (or creates the project on Step 5).
	Function is next();

	## Cancels the wizard and returns to Welcome.
	Function is cancel();

	## Opens the folder dialog to pick the target directory for the wizard.
	Function is browseDir();

	## Opens the folder dialog to pick a custom standard library directory.
	Function is browseCustomStdlib();

	## Opens the file dialog to pick the `speclint` binary path.
	Function is browseSpeclint();

	## Opens the file dialog to pick the `specunit` binary path.
	Function is browseSpecunit();

	## Opens the file dialog to pick the `spec` compiler binary path.
	Function is browseCompiler();

	## Opens the folder dialog to pick the Spec source repository directory.
	Function is browseSpecSource();

	## Updates the wizard's target directory path and refreshes directory contents.
	Function is setTargetDir(String is dirPath);

	## Sets wizard project name.
	Function is setProjectName(String is value);

	## Sets wizard project version.
	Function is setVersion(String is value);

	## Sets wizard project description.
	Function is setDescription(String is value);

	## Sets wizard project category.
	Function is setCategory(String is value);

	## Sets wizard scaling mode (`0` = Logical Points, `1` = Physical Pixels).
	Function is setScalingIndex(Int is idx);

	## Selects default (`true`) or custom (`false`) standard library.
	Function is setUseDefaultStdlib(Boolean is useDefault);

	## Sets custom standard library path.
	Function is setCustomStdlibPath(String is value);

	## Toggles `stb_image` multimedia dependency.
	Function is setStbImage(Boolean is enabled);

	## Toggles `miniaudio` multimedia dependency.
	Function is setMiniaudio(Boolean is enabled);

	## Toggles `ffmpeg` multimedia dependency.
	Function is setFfmpeg(Boolean is enabled);

	## Sets preferred `speclint` binary path.
	Function is setSpeclintPath(String is value);

	## Sets preferred `specunit` binary path.
	Function is setSpecunitPath(String is value);

	## Sets preferred `spec` compiler binary path.
	Function is setCompilerPath(String is value);

	## Toggles `Use Spec Source Repository`.
	Function is setUseSpecSource(Boolean is enabled);

	## Sets `specSourcePath` for the Spec source repository.
	Function is setSpecSourcePath(String is value);

	## Selects the starter template at [idx].
	Function is setTemplateIndex(Int is idx);
}
