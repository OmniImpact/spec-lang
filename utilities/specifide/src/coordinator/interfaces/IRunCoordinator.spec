#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for Run configurations, entry points, and launch actions.

## Feature coordinator interface driving the action-bar Run controls and `RunConfigPopoverView`.
Interface is IRunCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['specifide', 'model', RunCommandKind]
	];

	## Emits display labels for discovered runnable entry points.
	Function of StringListEmitter is entryPointLabels();

	## Emits the selected entry-point dropdown index.
	Function of IntEmitter is selectedEntryIndex();

	## Emits display names for all run configurations (`Debug`, `Release`, custom).
	Function of StringListEmitter is configNames();

	## Emits the active run configuration dropdown index.
	Function of IntEmitter is selectedConfigIndex();

	## Emits whether the Run Configuration popover is open.
	Function of BoolEmitter is popoverOpen();

	## Emits whether the currently edited configuration is built-in (read-only name / non-deletable).
	Function of BoolEmitter is editIsBuiltIn();

	## Emits whether deleting the currently edited configuration is allowed.
	Function of BoolEmitter is canDeleteEdit();

	## Emits whether the config editor form has unsaved edits.
	Function of BoolEmitter is editDirty();

	## Emits the editable configuration name.
	Function of TextEmitter is editName();
	## Emits the editable command dropdown index (`Run`, `Build`, `Test`, `Lint`, `Clean`).
	Function of IntEmitter is editCommandIndex();
	## Emits entry-point override dropdown options.
	Function of StringListEmitter is editEntryOptions();
	## Emits the selected entry-point override dropdown index.
	Function of IntEmitter is editEntryIndex();
	## Emits the selected launch-mode dropdown index (`Auto`, `GUI`, `Terminal Window`, `Terminal Tab`).
	Function of IntEmitter is editLaunchModeIndex();
	## Emits whether `--debug` is enabled in the draft config.
	Function of BoolEmitter is editDebug();
	## Emits whether `--release` is enabled in the draft config.
	Function of BoolEmitter is editRelease();
	## Emits the selected optimization-level dropdown index.
	Function of IntEmitter is editOptIndex();
	## Emits the selected LTO mode dropdown index.
	Function of IntEmitter is editLtoIndex();
	## Emits whether `--no-cache` is enabled in the draft config.
	Function of BoolEmitter is editNoCache();
	## Emits whether `--verbose` is enabled in the draft config.
	Function of BoolEmitter is editVerbose();
	## Emits extra compiler/specbuild flags text.
	Function of TextEmitter is editExtraFlags();
	## Emits arguments passed to the target binary on Run.
	Function of TextEmitter is editProgramArgs();
	## Emits the working directory override path.
	Function of TextEmitter is editWorkingDir();
	## Emits the custom compiler binary path.
	Function of TextEmitter is editCustomCompiler();
	## Emits the custom linter binary path.
	Function of TextEmitter is editCustomLinter();
	## Emits validation or persistence error messages for the config form.
	Function of TextEmitter is editError();

	## Selects an entry point from the toolbar dropdown.
	Function is selectEntryAt(Int is idx);

	## Selects a run configuration from the toolbar dropdown or popover list.
	Function is selectConfigAt(Int is idx);

	## Opens or closes the Run Configuration popover.
	Function is togglePopover();

	## Sets popover visibility to [open].
	Function is setPopoverOpen(Boolean is open);

	## Triggers an asynchronous background entry-point rescan.
	Function is refreshEntryPoints();

	## Creates a new custom run configuration and selects it for editing.
	Function is createConfig();

	## Duplicates the currently selected configuration as a new custom configuration.
	Function is duplicateConfig();

	## Deletes the currently selected custom configuration.
	Function is deleteConfig();

	## Saves edits to the currently selected custom configuration into `.specifide/specifide.json`.
	Function is saveEdit();

	## Discards pending form edits for the selected configuration.
	Function is revertEdit();

	## Updates the draft configuration name.
	Function is setEditName(String is value);
	## Updates the draft command dropdown index.
	Function is setEditCommandIndex(Int is idx);
	## Updates the draft entry-point override dropdown index.
	Function is setEditEntryIndex(Int is idx);
	## Updates the draft launch-mode dropdown index.
	Function is setEditLaunchModeIndex(Int is idx);
	## Updates the draft `--debug` toggle.
	Function is setEditDebug(Boolean is enabled);
	## Updates the draft `--release` toggle.
	Function is setEditRelease(Boolean is enabled);
	## Updates the draft optimization-level dropdown index.
	Function is setEditOptIndex(Int is idx);
	## Updates the draft LTO mode dropdown index.
	Function is setEditLtoIndex(Int is idx);
	## Updates the draft `--no-cache` toggle.
	Function is setEditNoCache(Boolean is enabled);
	## Updates the draft `--verbose` toggle.
	Function is setEditVerbose(Boolean is enabled);
	## Updates the draft extra flags string.
	Function is setEditExtraFlags(String is value);
	## Updates the draft program arguments string.
	Function is setEditProgramArgs(String is value);
	## Updates the draft working directory string.
	Function is setEditWorkingDir(String is value);
	## Updates the draft custom compiler path string.
	Function is setEditCustomCompiler(String is value);
	## Updates the draft custom linter path string.
	Function is setEditCustomLinter(String is value);

	## Opens a directory picker for the draft working directory.
	Function is browseWorkingDir();
	## Opens a file picker for the draft custom compiler binary.
	Function is browseCompiler();
	## Opens a file picker for the draft custom linter binary.
	Function is browseLinter();

	## Launches the active configuration with an optional [kind] command override (prompting if files are dirty).
	Function is triggerCommand(RunCommandKind is kind, Boolean is useOverride: false);

	## Executes the pending launch directly (after unsaved-changes confirmation or when clean).
	Function is executeLaunch(RunCommandKind is kind, Boolean is useOverride: false);
}
