#! Package cleodbg
#! Composition root for CleoDbg: Cleo rich-terminal CIMV frontend over [base:tooling:debug].

## Entry point wiring CLI argument parsing, [CleoDbgCoordinator], and [CleoDbgView].
Class is CleoDbg{
	replace [String] is namespace: ['cleodbg'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['cleodbg', 'coordinator', CleoDbgCoordinator],
		['cleodbg', 'util', [CleoDbgConstants, DapClientAdapter]],
		['cleodbg', 'view', CleoDbgView]
	];

	## Parses CLI flags, starts a DAP debugging session, renders the initial snapshot,
	## and enters the interactive REPL unless `--batch` is set.
	##
	## @param args: Raw process argument map (parsed via [Cli]).
	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();
		local Array of String is pos: cli:positionals();
		if { pos:length() == 0 } then {
			cli:printHelp();
			Process:exit(status: 1);
		}
		local String is program: pos:get(index: 0);
		local Array of String is targetArgs: Array();
		range 1 pos:length() { (Int is i)
			targetArgs:add(item: pos:get(index: i));
		}

		local CleoDbgCoordinator is coord: (client: DapClientAdapter());
		local CleoDbgView is view: (coord: coord);
		coord:startSession(
			program: program,
			targetArgs: targetArgs,
			lineBreaks: cli:getList(name: 'break'),
			fnBreaks: cli:getList(name: 'break-fn'),
			stopAtEntry: cli:getBool(name: 'stop-at-entry'),
			timeoutMs: cli:getInt(name: 'timeout', default: CleoDbgConstants:DEFAULT_TIMEOUT_MS),
			gdbPath: cli:getString(name: 'gdb')
		);
		view:renderSnapshot();

		if { !cli:getBool(name: 'batch') } then {
			coord:runInteractive(
				onRender: view:renderSnapshot,
				onReadLine: view:promptCommand,
				onOutput: view:renderMessage
			);
		}
		coord:close();
	}
}
