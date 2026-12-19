#! Package specifide:util
#! Centralized UI labels, tooltips, placeholders, and plain-English hints for `specifide`.

## Separated user-facing strings for Project Explorer, Run controls, and Run/Build configurations.
Class is IdeStrings{
	replace [String] is namespace: ['specifide', 'util'];

	# --- Workspace Tool Titles & Menus ---
	held String is TOOL_TITLE_PROJECT_EXPLORER: 'Project Explorer';
	held String is TOOL_TITLE_PROJECT_PROPS: 'Project Properties';
	held String is TOOL_TITLE_BUILD: 'Build';
	held String is TOOL_TITLE_RUN: 'Run';
	held String is TOOL_TITLE_DEBUG: 'Debug';
	held String is TOOL_TITLE_TERMINALS: 'Terminals';
	held String is MENU_OPEN_RECENT: 'Open Recent';

	# --- Build Tool Tab ---
	held String is BUILD_STATUS_IDLE: 'Idle — ready to build.';
	held String is BUILD_STATUS_SUCCEEDED: 'Build Succeeded';
	held String is BUILD_STATUS_FAILED: 'Build Failed';
	held String is BUILD_STATUS_CANCELLED: 'Build Cancelled';
	held String is BUILD_METRICS_IDLE: 'CPU: —  |  RAM: —  |  Threads: —';
	held String is BUILD_BTN_BUILD: 'Build';
	held String is BUILD_TOOLTIP_BUILD: 'Run the active build plan';
	held String is BUILD_BTN_REBUILD: 'Rebuild';
	held String is BUILD_TOOLTIP_REBUILD: 'Rebuild from scratch (--no-cache)';
	held String is BUILD_BTN_CANCEL: 'Cancel';
	held String is BUILD_TOOLTIP_CANCEL: 'Cancel the running build';
	held String is BUILD_BTN_CLEAR: 'Clear';
	held String is BUILD_TOOLTIP_CLEAR: 'Clear build output and diagnostics';
	held String is BUILD_BTN_RAW: 'Raw Stream';
	held String is BUILD_TOOLTIP_RAW: 'Toggle raw NDJSON event stream';
	held String is BUILD_SECTION_STATUS: 'Status';
	held String is BUILD_SECTION_STAGE: 'Current Stage';
	held String is BUILD_SECTION_METRICS: 'Resources';
	held String is BUILD_SECTION_DIAGNOSTICS: 'Diagnostics (select to open file)';
	held String is BUILD_SECTION_SUMMARY: 'Build Summary';
	held String is BUILD_SECTION_PASSES: 'IR Optimization Passes';
	held String is BUILD_SECTION_RAW: 'Raw NDJSON Event Stream';

	# --- Run Monitor Tool Tab ---
	held String is RUN_MON_IDLE_TITLE: 'No application running';
	held String is RUN_MON_STATUS_IDLE: 'Idle';
	held String is RUN_MON_STATUS_RUNNING: 'Running';
	held String is RUN_MON_STATUS_STOPPED: 'Stopped';
	held String is RUN_MON_METRICS_IDLE: 'CPU: —  |  RAM: —';
	held String is RUN_MON_BTN_STOP: 'Stop';
	held String is RUN_MON_TOOLTIP_STOP: 'Terminate the running application';
	held String is RUN_MON_BTN_RESTART: 'Restart';
	held String is RUN_MON_TOOLTIP_RESTART: 'Stop and relaunch the application';
	held String is RUN_MON_BTN_CLEAR: 'Clear Log';
	held String is RUN_MON_TOOLTIP_CLEAR: 'Clear captured stdout/stderr output';
	held String is RUN_MON_SECTION_STATUS: 'Status';
	held String is RUN_MON_SECTION_METRICS: 'Resources';
	held String is RUN_MON_SECTION_OUTPUT: 'Application Output (stdout / stderr)';
	held String is RUN_MON_THEO_WINDOW_HINT: 'Interactive Theo TUI is running in its standalone terminal window (closes automatically on exit).';
	held String is RUN_MON_THEO_TAB_HINT: 'Interactive Theo TUI is running in the Terminals dock tab.';

	# --- Debug Tool Tab ---
	held String is DEBUG_STATUS_IDLE: 'Idle — click Debug or set a breakpoint in the editor gutter.';
	held String is DEBUG_STATUS_BUILDING: 'Building with --debug...';
	held String is DEBUG_STATUS_STARTING: 'Starting debug adapter...';
	held String is DEBUG_STATUS_RUNNING: 'Running';
	held String is DEBUG_STATUS_STOPPED: 'Session ended';
	held String is DEBUG_BTN_CONTINUE: 'Continue';
	held String is DEBUG_TOOLTIP_CONTINUE: 'Resume execution until the next breakpoint or exit';
	held String is DEBUG_BTN_STEP_OVER: 'Step Over';
	held String is DEBUG_TOOLTIP_STEP_OVER: 'Execute the current line and stop at the next line';
	held String is DEBUG_BTN_STEP_IN: 'Step Into';
	held String is DEBUG_TOOLTIP_STEP_IN: 'Step into the function called on the current line';
	held String is DEBUG_BTN_STEP_OUT: 'Step Out';
	held String is DEBUG_TOOLTIP_STEP_OUT: 'Run until the current function returns';
	held String is DEBUG_BTN_STOP: 'Stop';
	held String is DEBUG_TOOLTIP_STOP: 'Terminate the active debug session';
	held String is DEBUG_BTN_CLEAR: 'Clear Output';
	held String is DEBUG_TOOLTIP_CLEAR: 'Clear captured debug output';
	held String is DEBUG_BTN_CLEAR_BPS: 'Clear All';
	held String is DEBUG_TOOLTIP_CLEAR_BPS: 'Remove all breakpoints';
	held String is DEBUG_BTN_EVAL: 'Evaluate';
	held String is DEBUG_TOOLTIP_EVAL: 'Evaluate expression in the selected stack frame';
	held String is DEBUG_PLACEHOLDER_EVAL: 'Expression...';
	held String is DEBUG_SECTION_STATUS: 'Status';
	held String is DEBUG_SECTION_STACK: 'Call Stack';
	held String is DEBUG_SECTION_LOCALS: 'Active Variables';
	held String is DEBUG_SECTION_BREAKPOINTS: 'Breakpoints';
	held String is DEBUG_SECTION_EVAL: 'Evaluate';
	held String is DEBUG_SECTION_OUTPUT: 'Output';
	held String is DEBUG_EMPTY_LOCALS: '(no locals in scope)';
	held String is DEBUG_EMPTY_BREAKPOINTS: 'Click the line-number gutter to toggle breakpoints.';

	# --- Run / Build Configuration Launch Mode ---
	held String is RUN_CFG_LABEL_LAUNCH_MODE: 'Launch Mode';
	held String is RUN_CFG_HINT_LAUNCH_MODE: 'Auto launches GUI apps with the Run tab, Theo TUI apps in a standalone terminal window, and CLI apps in the Terminals tab.';

	# --- Project Explorer ---
	held String is EXPLORER_TOOLTIP_EXPAND_ALL: 'Expand All Folders';
	held String is EXPLORER_TOOLTIP_COLLAPSE_ALL: 'Collapse All Folders';
	held String is EXPLORER_TOOLTIP_FILTER: 'Filter Files by Name';
	held String is EXPLORER_TOOLTIP_SHOW_HIDDEN: 'Hidden Files: Off — Click to Show Dot Files';
	held String is EXPLORER_TOOLTIP_HIDE_HIDDEN: 'Hidden Files: On — Click to Hide Dot Files';
	held String is EXPLORER_FILTER_PLACEHOLDER: 'Filter files...';

	# --- Run / Build Action Bar ---
	held String is RUN_BAR_TOOLTIP_ENTRY_POINT: 'Entry Point to Run or Build';
	held String is RUN_BAR_TOOLTIP_CONFIG: 'Active Run / Build Configuration';
	held String is RUN_BAR_TOOLTIP_EDIT_CONFIGS: 'Edit Run / Build Configurations';
	held String is RUN_BAR_TOOLTIP_RUN: 'Run Active Entry Point (F5)';
	held String is RUN_BAR_TOOLTIP_DEBUG: 'Debug Active Entry Point (--debug with breakpoints & stepping)';
	held String is RUN_BAR_TOOLTIP_BUILD: 'Build Project (Ctrl+B)';
	held String is RUN_BAR_TOOLTIP_TESTS: 'Run Tests (SpecUnit)';
	held String is RUN_BAR_TOOLTIP_LINT: 'Run Linter (speclint)';

	# --- Run / Build Configuration Popover ---
	held String is RUN_CFG_TITLE_CONFIGURATIONS: 'Configurations';
	held String is RUN_CFG_HINT_CONFIGURATIONS: 'Pick a preset or custom configuration. Presets are read-only; duplicate one to edit.';
	held String is RUN_CFG_BTN_NEW: 'New';
	held String is RUN_CFG_TOOLTIP_NEW: 'Create a new custom configuration';
	held String is RUN_CFG_BTN_DUPLICATE: 'Duplicate';
	held String is RUN_CFG_TOOLTIP_DUPLICATE: 'Copy the selected configuration into a new editable one';
	held String is RUN_CFG_BTN_DELETE: 'Delete';
	held String is RUN_CFG_TOOLTIP_DELETE: 'Delete the selected custom configuration';
	held String is RUN_CFG_BTN_REFRESH_ENTRIES: 'Refresh Entries';
	held String is RUN_CFG_TOOLTIP_REFRESH_ENTRIES: 'Re-scan project files for runnable entry points';
	held String is RUN_CFG_READONLY_NOTICE: 'Built-in presets are read-only. Click Duplicate to customize.';

	held String is RUN_CFG_LABEL_NAME: 'Name';
	held String is RUN_CFG_HINT_NAME: 'Display name shown in the toolbar dropdown and saved in .specifide/specifide.json.';
	held String is RUN_CFG_LABEL_COMMAND: 'Command';
	held String is RUN_CFG_HINT_COMMAND: 'Which action to run: Run builds and launches, Build compiles only, Test runs SpecUnit, Lint runs speclint, and Clean clears build outputs.';
	held String is RUN_CFG_LABEL_ENTRY: 'Entry Point Override';
	held String is RUN_CFG_HINT_ENTRY: 'Optional .spec entry file used instead of the toolbar entry-point dropdown or manifest default.';

	held String is RUN_CFG_LABEL_DEBUG: 'Debug (--debug)';
	held String is RUN_CFG_LABEL_RELEASE: 'Release (--release)';
	held String is RUN_CFG_HINT_BUILD_MODE: 'Debug includes symbols and extra checks for specdbg. Release enables optimizations for faster runtime.';

	held String is RUN_CFG_LABEL_OPT: 'Optimization';
	held String is RUN_CFG_HINT_OPT: 'Compiler optimization level (-O0 fastest compile, -O2/-O3 fastest code, -Os/-Oz smaller binary, -Og debug-friendly).';
	held String is RUN_CFG_LABEL_LTO: 'LTO';
	held String is RUN_CFG_HINT_LTO: 'Link-time optimization: Auto follows the mode, On optimizes across modules, Off skips LTO for quicker builds.';

	held String is RUN_CFG_LABEL_NO_CACHE: 'No Cache';
	held String is RUN_CFG_LABEL_VERBOSE: 'Verbose';
	held String is RUN_CFG_HINT_CACHE_VERBOSE: 'No Cache ignores cached build artifacts and rebuilds everything. Verbose prints full compiler commands in the terminal.';

	held String is RUN_CFG_LABEL_EXTRA_FLAGS: 'Extra Flags';
	held String is RUN_CFG_PLACEHOLDER_EXTRA_FLAGS: '--threads 4 ...';
	held String is RUN_CFG_HINT_EXTRA_FLAGS: 'Additional command-line flags appended directly to the spec or specbuild command.';

	held String is RUN_CFG_LABEL_PROGRAM_ARGS: 'Program Arguments';
	held String is RUN_CFG_PLACEHOLDER_PROGRAM_ARGS: 'Passed to binary on Run';
	held String is RUN_CFG_HINT_PROGRAM_ARGS: 'Arguments passed to your application when launched with Run (ignored for Build, Test, Lint, and Clean).';

	held String is RUN_CFG_LABEL_WORK_DIR: 'Working Directory';
	held String is RUN_CFG_PLACEHOLDER_WORK_DIR: 'Project root';
	held String is RUN_CFG_HINT_WORK_DIR: 'Folder the command runs inside. Leave blank to use the project root directory.';

	held String is RUN_CFG_LABEL_COMPILER: 'Custom Compiler';
	held String is RUN_CFG_PLACEHOLDER_COMPILER: 'Manifest / default';
	held String is RUN_CFG_HINT_COMPILER: 'Path to a custom spec compiler executable for this configuration. Leave blank to use the manifest or default.';

	held String is RUN_CFG_LABEL_LINTER: 'Custom Linter';
	held String is RUN_CFG_PLACEHOLDER_LINTER: 'Manifest / default';
	held String is RUN_CFG_HINT_LINTER: 'Path to a custom speclint executable used by Lint. Leave blank to use the manifest or default.';

	held String is RUN_CFG_BTN_BROWSE: 'Browse';
	held String is RUN_CFG_TOOLTIP_BROWSE: 'Choose a path using the file dialog';
	held String is RUN_CFG_BTN_REVERT: 'Revert';
	held String is RUN_CFG_TOOLTIP_REVERT: 'Discard unsaved edits to this configuration';
	held String is RUN_CFG_BTN_SAVE: 'Save';
	held String is RUN_CFG_TOOLTIP_SAVE: 'Save changes to .specifide/specifide.json';

	## Returns dropdown labels for Run/Build commands.
	held Function of Array of String is runCommandOptions(){
		return Array(['Run', 'Build', 'Test', 'Lint', 'Clean']);
	}

	## Returns dropdown labels for compiler optimization levels.
	held Function of Array of String is optimizationOptions(){
		return Array(['Default', '-O0', '-O1', '-O2', '-O3', '-Os', '-Oz', '-Og']);
	}

	## Returns dropdown labels for link-time optimization (LTO) modes.
	held Function of Array of String is ltoOptions(){
		return Array(['Auto', 'On (--lto)', 'Off (--no-lto)']);
	}

	## Returns dropdown labels for post-build launch modes.
	held Function of Array of String is launchModeOptions(){
		return Array(['Auto (Detect)', 'Desktop GUI (Run Tab)', 'Terminal Window (Auto-Close)', 'Built-in Terminal Tab']);
	}
}
