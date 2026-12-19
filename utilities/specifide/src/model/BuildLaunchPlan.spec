#! Package specifide:model
#! Resolved command and artifact metadata for a headless build + post-build launch.

## Carries the headless build command, expected output binary, and launch arguments.
Class is BuildLaunchPlan{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', [AppKind, LaunchMode, RunCommandKind]]
	];

	String is buildCommand: '';
	Array of String is buildArgs: Array();
	String is workingDir: '';
	String is binaryPath: '';
	Array of String is programArgs: Array();
	String is title: '';
	RunCommandKind is commandKind: RunCommandKind:BUILD;
	AppKind is appKind: AppKind:CLI_TUI;
	LaunchMode is launchMode: LaunchMode:AUTO;
	Boolean is launchAfterBuild: false;

	## Resolves the effective [LaunchMode] given [launchMode] and detected [appKind].
	Function of LaunchMode is effectiveLaunchMode(){
		if { launchMode != LaunchMode:AUTO } then { return launchMode; }
		return match appKind when [
			AppKind:GUI:      { LaunchMode:GUI },
			AppKind:THEO_TUI: { LaunchMode:TERMINAL_WINDOW },
			else:             { LaunchMode:TERMINAL_TAB }
		];
	}
}
