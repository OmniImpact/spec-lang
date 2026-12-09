#! Package cleodbg:coordinator
#! CIMV Coordinator driving [DapClient] and preparing formatted snapshot lines for [CleoDbgView].

## CIMV Coordinator driving [DapClient] and formatting snapshot lines for [ICleoDbgCoordinator].
Class of ICleoDbgCoordinator is CleoDbgCoordinator{
	replace [String] is namespace: ['cleodbg', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapVariable]],
		['cleodbg', 'coordinator', 'interfaces', ICleoDbgCoordinator],
		['cleodbg', 'util', CleoDbgConstants]
	];

	DapClient is client: ();
	String is programPath: '';
	Int is timeoutMs: CleoDbgConstants:DEFAULT_TIMEOUT_MS;
	Int is activeThreadId: -1;
	Int is selectedFrameIdx: 0;
	Boolean is finished: false;
	String is statusText: 'Idle';
	String is cmdResult: '';
	Array of String is btLines: Array([CleoDbgConstants:EMPTY_BACKTRACE]);
	Array of String is locLines: Array([CleoDbgConstants:EMPTY_LOCALS]);
	Array of String is outLines: Array([CleoDbgConstants:EMPTY_OUTPUT]);

	## Starts a DAP debugging session for [program] with optional breakpoints and [targetArgs].
	##
	## @param program: Path to the debug-enabled binary (`--debug`).
	## @param targetArgs: Arguments forwarded to the debugged process.
	## @param lineBreaks: Source breakpoints formatted as `file:line`.
	## @param fnBreaks: Function or symbol names to break on.
	## @param stopAtEntry: When `true`, pauses at program entry before `main`.
	## @param timeoutMs: Stop-event wait timeout in milliseconds.
	## @param gdbPath: Optional override path for the DAP adapter binary.
	## @return: `true` if the DAP session initialized and launched successfully.
	Function of Boolean is startSession(
		String is program,
		Array of String is targetArgs,
		Array of String is lineBreaks,
		Array of String is fnBreaks,
		Boolean is stopAtEntry: false,
		Int is timeoutMs: CleoDbgConstants:DEFAULT_TIMEOUT_MS,
		String is gdbPath: ''
	){
		programPath: program;
		:timeoutMs: if({ timeoutMs > 0 }, { timeoutMs }, { CleoDbgConstants:DEFAULT_TIMEOUT_MS });
		finished: false;
		cmdResult: '';
		if { !client:start(gdbPath: gdbPath) } then {
			statusText: "Failed to start DAP adapter ({{client:lastError}})";
			finished: true;
			return false;
		}
		if { !client:initialize() } then {
			statusText: "DAP initialize failed: {{client:lastError}}";
			client:close();
			finished: true;
			return false;
		}
		client:launch(program: program, args: targetArgs, stopAtEntry: stopAtEntry);
		applyBreakpoints(lineBreaks: lineBreaks, fnBreaks: fnBreaks);
		client:configurationDone();
		refreshAfterStop(ev: client:waitForStop(timeoutMs: :timeoutMs));
		return true;
	}

	## Returns the index of the last `:` in [s], or `-1` when absent.
	##
	## @param s: Breakpoint specification string.
	## @return: Zero-based index of the last colon, or `-1`.
	local Function of Int is lastColonIndex(String is s){
		local Int is last: -1;
		times s:length() { (Int is idx)
			if { s:substring(start: idx, end: idx + 1) == ':' } then { last: idx; }
		}
		return last;
	}

	## Parses and registers [lineBreaks] (`file:line`) and [fnBreaks] on [client].
	##
	## @param lineBreaks: Source line breakpoint specifications.
	## @param fnBreaks: Function/symbol breakpoint names.
	local Function is applyBreakpoints(Array of String is lineBreaks, Array of String is fnBreaks){
		local Map of Array of Int is bpMap: Map();
		times lineBreaks:length() { (Int is i)
			local String is spec: lineBreaks:get(index: i):trim();
			local Int is colon: lastColonIndex(s: spec);
			if { colon > 0 && colon + 1 < spec:length() } then {
				local String is file: spec:substring(start: 0, end: colon);
				local Int is ln: spec:substring(start: colon + 1, end: spec:length()):parseInt(default: 0);
				if { ln > 0 } then {
					if { !bpMap:has(key: file) } then { bpMap:set(key: file, value: Array()); }
					bpMap:get(key: file, default: Array()):add(item: ln);
				}
			}
		}
		local Array of String is files: bpMap:keys();
		times files:length() { (Int is fi)
			local String is f: files:get(index: fi);
			client:setBreakpoints(file: f, lines: bpMap:get(key: f, default: Array()));
		}
		if { fnBreaks:length() > 0 } then {
			client:setFunctionBreakpoints(names: fnBreaks);
		}
	}

	## Updates status, stack, locals, and output lines from a DAP stop/exit event [ev].
	##
	## @param ev: Stop event returned by `DapClient:waitForStop`.
	local Function is refreshAfterStop(DapStopEvent is ev){
		if { ev:exited } then {
			statusText: "EXITED  reason={{ev:reason}}  code={{ev:exitCode}}";
			finished: true;
			btLines: Array([CleoDbgConstants:EMPTY_BACKTRACE]);
			locLines: Array([CleoDbgConstants:EMPTY_LOCALS]);
		} else if { !ev:stopped } then {
			statusText: 'TIMEOUT  no stop event received';
			finished: true;
		} else {
			activeThreadId: ev:threadId;
			selectedFrameIdx: 0;
			statusText: "STOPPED  reason={{ev:reason}}  thread={{ev:threadId}}  {{ev:description}}";
			refreshFramesAndLocals();
		}
		refreshOutputLines();
	}

	## Queries stack frames and local variables for [activeThreadId] and formats display lines.
	local Function is refreshFramesAndLocals(){
		local Array of DapFrame is frames: client:stackTrace(threadId: activeThreadId);
		local Array of String is nextBt: Array();
		local Int is maxFrames: CleoDbgConstants:MAX_BACKTRACE_FRAMES;
		local Int is limit: if({ frames:length() > maxFrames }, { maxFrames }, { frames:length() });
		times limit { (Int is i)
			local DapFrame is f: frames:get(index: i);
			local String is mark: if({ i == selectedFrameIdx }, { '>' }, { ' ' });
			nextBt:add(item: "{{mark}} #{{i}}  {{f:name}}  ({{f:file}}:{{f:line}})");
		}
		if { frames:length() > limit } then {
			nextBt:add(item: "  ... ({{frames:length() - limit}} more frame(s))");
		}
		if { nextBt:length() == 0 } then {
			nextBt:add(item: CleoDbgConstants:EMPTY_BACKTRACE);
		}
		btLines: nextBt;

		local Array of String is nextLoc: Array();
		if { frames:length() > 0 } then {
			local Int is fIdx: if({ selectedFrameIdx >= 0 && selectedFrameIdx < frames:length() }, { selectedFrameIdx }, { 0 });
			local Array of DapVariable is vars: client:locals(frameId: frames:get(index: fIdx):id);
			times vars:length() { (Int is vi)
				local DapVariable is v: vars:get(index: vi);
				nextLoc:add(item: "{{v:name}} : {{v:typeName}} = {{v:value}}");
			}
		}
		if { nextLoc:length() == 0 } then {
			nextLoc:add(item: CleoDbgConstants:EMPTY_LOCALS);
		}
		locLines: nextLoc;
	}

	## Splits captured target output into display lines with an empty-state fallback.
	local Function is refreshOutputLines(){
		local Array of String is lines: Array();
		if { client:lastOutput != '' } then {
			local Array of String is raw: client:lastOutput:lines();
			times raw:length() { (Int is i)
				lines:add(item: raw:get(index: i));
			}
		}
		if { lines:length() == 0 } then {
			lines:add(item: CleoDbgConstants:EMPTY_OUTPUT);
		}
		outLines: lines;
	}

	## Returns the formatted session title including [programPath].
	##
	## @return: Session title string.
	replace Function of String is sessionTitle(){ "cleodbg · {{programPath}}" }

	## Returns the current stop/exit status summary.
	##
	## @return: Status summary string.
	replace Function of String is statusSummary(){ statusText }

	## Returns the formatted backtrace lines.
	##
	## @return: Array of backtrace lines.
	replace Function of Array of String is backtraceLines(){ btLines }

	## Returns the formatted local variable lines.
	##
	## @return: Array of local variable lines.
	replace Function of Array of String is localLines(){ locLines }

	## Returns the captured target output lines.
	##
	## @return: Array of output lines.
	replace Function of Array of String is outputLines(){ outLines }

	## Returns the result string from the last executed command.
	##
	## @return: Last command output string.
	replace Function of String is lastCommandResult(){ cmdResult }

	## Returns `true` when the debugging session has ended.
	##
	## @return: Session completion flag.
	replace Function of Boolean is isFinished(){ finished }

	## Executes one interactive debugger command (`c`, `n`, `s`, `o`, `frame <n>`, `p <expr>`, `q`).
	##
	## @param rawCmd: Raw command string entered at the prompt.
	replace Function is runCommand(String is rawCmd){
		local String is cmd: rawCmd:trim();
		match [
			{ cmd == '' }: {},
			{ cmd == 'q' || cmd == 'quit' }: {
				finished: true;
			},
			{ cmd:startsWith(prefix: 'frame ') || cmd:startsWith(prefix: 'f ') }: {
				local Int is off: if({ cmd:startsWith(prefix: 'frame ') }, { 6 }, { 2 });
				selectedFrameIdx: cmd:substring(start: off, end: cmd:length()):trim():parseInt(default: 0);
				refreshFramesAndLocals();
				cmdResult: "Selected frame #{{selectedFrameIdx}}";
			},
			{ cmd:startsWith(prefix: 'p ') }: {
				local Array of DapFrame is frames: client:stackTrace(threadId: activeThreadId);
				local Int is fid: if({ frames:length() > 0 }, { frames:get(index: 0):id }, { 0 });
				cmdResult: client:evaluate(expr: cmd:substring(start: 2, end: cmd:length()):trim(), frameId: fid);
			},
			{ cmd == 'c' || cmd == 'n' || cmd == 's' || cmd == 'o' }: {
				match [
					{ cmd == 'c' }: { client:continueExec(threadId: activeThreadId); },
					{ cmd == 'n' }: { client:next(threadId: activeThreadId); },
					{ cmd == 's' }: { client:stepIn(threadId: activeThreadId); },
					else: { client:stepOut(threadId: activeThreadId); }
				];
				cmdResult: '';
				refreshAfterStop(ev: client:waitForStop(timeoutMs: timeoutMs));
			},
			else: {
				cmdResult: "Unknown command '{{cmd}}' {{CleoDbgConstants:COMMAND_HELP}}";
			}
		];
	}

	## Runs the interactive debugger loop using boundary callbacks [onRender], [onReadLine], and [onOutput].
	##
	## @param onRender: Callback invoked to render the updated Cleo snapshot after a command.
	## @param onReadLine: Callback invoked to read the next command line from the user.
	## @param onOutput: Callback invoked when [runCommand] produces a non-empty response line.
	Function is runInteractive(Function() is onRender, Function of String() is onReadLine, Function(String) is onOutput){
		while { !finished } {
			runCommand(rawCmd: onReadLine());
			if { cmdResult != '' } then {
				onOutput(cmdResult);
			}
			if { !finished } then {
				onRender();
			}
		}
	}

	## Closes the underlying DAP session cleanly.
	Function is close(){
		client:close();
	}
}
