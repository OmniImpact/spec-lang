#! Package cleodbg
#! Composition root for CleoDbg: Cleo rich-terminal CIMV frontend over [base:tooling:debug].

Class is CleoDbg{
	replace [String] is namespace: ['cleodbg'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['cleodbg', 'coordinator', CleoDbgCoordinator],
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
			timeoutMs: cli:getInt(name: 'timeout', default: 10000),
			gdbPath: cli:getString(name: 'gdb')
		);
		view:renderSnapshot();

		if { !cli:getBool(name: 'batch') } then {
			while { !coord:isFinished() } {
				Output:consOut(text: 'cleodbg> ');
				local Boolean is got: false;
				local String is line: '';
				Input:readLine(onLine: local Function(String is text){ got: true; line: text; });
				if { !got } then {
					coord:runCommand(rawCmd: 'q');
				} else {
					coord:runCommand(rawCmd: line);
					if { coord:lastCommandResult() != '' } then {
						Output:line(coord:lastCommandResult());
					}
					if { !coord:isFinished() } then {
						view:renderSnapshot();
					}
				}
			}
		}
		coord:close();
	}
}
