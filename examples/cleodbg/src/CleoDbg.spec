#! Package cleodbg
#! Composition root for CleoDbg: Cleo rich-terminal CIMV frontend over [base:tooling:debug].

Class is CleoDbg{
	replace [String] is namespace: ['cleodbg'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['cleodbg', 'coordinator', CleoDbgCoordinator],
		['cleodbg', 'util', CleoDbgConstants],
		['cleodbg', 'view', CleoDbgView]
	];

	replace Function is init(Map of String is _args){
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

		local CleoDbgCoordinator is coord: ();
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
