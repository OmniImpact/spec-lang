#! Package specdbg
#! Pure-Spec CLI debugger composition root wiring [DapClient], [DbgSessionCoordinator], and [DbgOutputView].

Class is SpecDbg{
	replace [String] is namespace: ['specdbg'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'tooling', 'debug', [DapClient, DapStopEvent]],
		['specdbg', 'coordinator', DbgSessionCoordinator],
		['specdbg', 'util', DbgFormat],
		['specdbg', 'view', DbgOutputView]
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
		range 1 pos:length() { (Int is pi)
			targetArgs:add(item: pos:get(index: pi));
		}

		local String is gdbPath: cli:getString(name: 'gdb');
		local Boolean is jsonMode: cli:getBool(name: 'json');
		local Array of String is rawTraces: cli:getList(name: 'trace');
		local Array of String is traceFns: cli:getList(name: 'trace-fn');
		local Boolean is traceMode: rawTraces:length() > 0 || traceFns:length() > 0;
		local Int is maxHits: cli:getInt(name: 'hits', default: if({ traceMode }, { 10 }, { 1 }));
		if { maxHits <= 0 } then { maxHits: 1; }
		local Array of String is exCmds: cli:getList(name: 'ex');
		local Boolean is batchMode: jsonMode || traceMode || maxHits > 1 || exCmds:length() > 0 || cli:getBool(name: 'batch') || !Ansi:isTty();
		local Boolean is stopAtEntry: cli:getBool(name: 'stop-at-entry');
		local String is breakCondition: cli:getString(name: 'when');
		local Int is defaultMaxFrames: cli:getInt(name: 'max-frames', default: 30);
		if { defaultMaxFrames <= 0 } then { defaultMaxFrames: 30; }
		local Int is waitTimeoutMs: cli:getInt(name: 'timeout', default: 10000);
		if { waitTimeoutMs <= 0 } then { waitTimeoutMs: 10000; }

		local DbgOutputView is view: ();
		view:runningFrom: DbgFormat:shared:resolveProgramPath(programPath: program);
		view:explicitSourceDir: cli:getString(name: 'source-dir');
		view:breakCondition: breakCondition;
		view:defaultMaxFrames: defaultMaxFrames;

		local DbgSessionCoordinator is coord: (view: view, waitTimeoutMs: waitTimeoutMs, breakCondition: breakCondition);
		local Map of Array of Int is bpMap: Map();
		local Array of String is rawBreaks: cli:getList(name: 'break');
		times rawBreaks:length() { (Int is bi)
			coord:addBreakpointSpec(bpMap: bpMap, spec: rawBreaks:get(index: bi):trim());
		}
		times rawTraces:length() { (Int is ti)
			coord:addBreakpointSpec(bpMap: bpMap, spec: rawTraces:get(index: ti):trim());
		}
		local Array of String is fnBreaks: cli:getList(name: 'break-fn');
		times traceFns:length() { (Int is tfi)
			fnBreaks:add(item: traceFns:get(index: tfi):trim());
		}

		local DapClient is client: ();
		if { !client:start(gdbPath: gdbPath) } then {
			Stderr:line("Failed to launch {{gdbPath}} -i dap");
			Process:exit(status: 1);
		}
		if { !client:initialize() } then {
			Stderr:line("DAP initialize failed: {{client:lastError}}");
			client:close();
			Process:exit(status: 1);
		}

		client:launch(program: program, args: targetArgs, stopAtEntry: stopAtEntry);
		coord:applyAllBreakpoints(client: client, bpMap: bpMap, fnBreaks: fnBreaks, quiet: jsonMode || traceMode);
		client:configurationDone();

		local DapStopEvent is ev: client:waitForStop(timeoutMs: waitTimeoutMs);
		if { ev:stopped } then { coord:activeThreadId: ev:threadId; }

		if { jsonMode } then {
			local Array of String is cmdOutputs: Array();
			if { ev:stopped } then {
				times exCmds:length() { (Int is ei)
					local String is out: coord:runSingleCommand(client: client, bpMap: bpMap, fnBreaks: fnBreaks, rawCmd: exCmds:get(index: ei), captureOnly: true);
					if { out != '__QUIT__' } then { cmdOutputs:add(item: out); }
				}
			}
			local Int is fid: if({ ev:stopped }, { coord:activeFrameId(client: client) }, { 0 });
			view:emitJsonReport(client: client, ev: ev, activeFrameId: fid, cmdOutputs: cmdOutputs);
			client:close();
			return;
		}

		if { (traceMode || maxHits > 1) && exCmds:length() == 0 } then {
			coord:runTraceLoop(client: client, firstEv: ev, maxHits: maxHits);
			client:close();
			return;
		}

		local Boolean is showAutoBt: (batchMode || ev:exited) && exCmds:length() == 0;
		view:printStopReport(client: client, ev: ev, includeBacktrace: showAutoBt);

		if { batchMode || ev:exited } then {
			if { ev:stopped && exCmds:length() > 0 } then {
				times exCmds:length() { (Int is ei)
					local String is cmdStr: exCmds:get(index: ei);
					Output:line("({{cmdStr}})");
					local String is res: coord:runSingleCommand(client: client, bpMap: bpMap, fnBreaks: fnBreaks, rawCmd: cmdStr, captureOnly: false);
					if { res == '__QUIT__' } then {
						client:close();
						return;
					}
				}
			}
			if { client:lastOutput != '' } then {
				Output:line('--- program output ---');
				Output:consOut(text: client:lastOutput);
			}
			client:close();
			return;
		}

		coord:runRepl(client: client, bpMap: bpMap, fnBreaks: fnBreaks);
		client:close();
	}
}
