#! Package specifide:model
#! Run configuration model serialized inside `.specifide/specifide.json`.

## Represents a built-in (`Debug`, `Release`) or custom Run configuration.
Class is RunConfig{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['specifide', 'model', [LaunchMode, RunCommandKind, RunLtoMode]]
	];

	String is id: '';
	String is name: '';
	Boolean is isBuiltIn: false;
	RunCommandKind is command: RunCommandKind:RUN;
	String is entryOverride: '';
	String is optLevel: '';
	Boolean is debug: false;
	Boolean is release: false;
	RunLtoMode is lto: RunLtoMode:AUTO;
	Boolean is noCache: false;
	Boolean is verbose: false;
	String is extraFlags: '';
	String is programArgs: '';
	String is workingDir: '';
	String is customCompiler: '';
	String is customLinter: '';
	LaunchMode is launchMode: LaunchMode:AUTO;

	## Returns the built-in `Debug` run configuration.
	held Function of RunConfig is defaultDebug(){
		return RunConfig(
			id: 'debug',
			name: 'Debug',
			isBuiltIn: true,
			command: RunCommandKind:RUN,
			optLevel: 'g',
			debug: true,
			release: false,
			lto: RunLtoMode:OFF
		);
	}

	## Returns the built-in `Release` run configuration.
	held Function of RunConfig is defaultRelease(){
		return RunConfig(
			id: 'release',
			name: 'Release',
			isBuiltIn: true,
			command: RunCommandKind:RUN,
			optLevel: 's',
			debug: false,
			release: true,
			lto: RunLtoMode:AUTO
		);
	}

	## Parses a persisted [commandKey] string into a [RunCommandKind].
	held Function of RunCommandKind is parseCommand(String is commandKey){
		local String is k: commandKey:trim():toLower();
		if { k == 'build' } then { return RunCommandKind:BUILD; }
		if { k == 'test' } then { return RunCommandKind:TEST; }
		if { k == 'lint' } then { return RunCommandKind:LINT; }
		if { k == 'clean' } then { return RunCommandKind:CLEAN; }
		return RunCommandKind:RUN;
	}

	## Serializes [kind] to its lowercase JSON/CLI string.
	held Function of String is commandKey(RunCommandKind is kind){
		return match kind when [
			RunCommandKind:RUN:   { 'run' },
			RunCommandKind:BUILD: { 'build' },
			RunCommandKind:TEST:  { 'test' },
			RunCommandKind:LINT:  { 'lint' },
			RunCommandKind:CLEAN: { 'clean' }
		];
	}

	## Parses a persisted [ltoKey] string into a [RunLtoMode].
	held Function of RunLtoMode is parseLto(String is ltoKey){
		local String is k: ltoKey:trim():toLower();
		if { k == 'on' } then { return RunLtoMode:ON; }
		if { k == 'off' } then { return RunLtoMode:OFF; }
		return RunLtoMode:AUTO;
	}

	## Serializes [mode] to its lowercase JSON string.
	held Function of String is ltoKey(RunLtoMode is mode){
		return match mode when [
			RunLtoMode:AUTO: { 'auto' },
			RunLtoMode:ON:   { 'on' },
			RunLtoMode:OFF:  { 'off' }
		];
	}

	## Parses a persisted [modeKey] string into a [LaunchMode].
	held Function of LaunchMode is parseLaunchMode(String is modeKey){
		local String is k: modeKey:trim():toLower();
		if { k == 'gui' } then { return LaunchMode:GUI; }
		if { k == 'terminal_window' } then { return LaunchMode:TERMINAL_WINDOW; }
		if { k == 'terminal_tab' } then { return LaunchMode:TERMINAL_TAB; }
		return LaunchMode:AUTO;
	}

	## Serializes [mode] to its lowercase JSON string.
	held Function of String is launchModeKey(LaunchMode is mode){
		return match mode when [
			LaunchMode:AUTO:            { 'auto' },
			LaunchMode:GUI:             { 'gui' },
			LaunchMode:TERMINAL_WINDOW: { 'terminal_window' },
			LaunchMode:TERMINAL_TAB:    { 'terminal_tab' }
		];
	}

	## Returns a deep copy of this configuration.
	Function of RunConfig is clone(){
		return RunConfig(
			id: id,
			name: name,
			isBuiltIn: isBuiltIn,
			command: command,
			entryOverride: entryOverride,
			optLevel: optLevel,
			debug: debug,
			release: release,
			lto: lto,
			noCache: noCache,
			verbose: verbose,
			extraFlags: extraFlags,
			programArgs: programArgs,
			workingDir: workingDir,
			customCompiler: customCompiler,
			customLinter: customLinter,
			launchMode: launchMode
		);
	}
}
