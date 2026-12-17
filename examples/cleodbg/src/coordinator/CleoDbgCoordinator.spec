#! Package cleodbg:coordinator
#! CIMV Coordinator driving [IDapClient] and updating [CleoDbgState] for [CleoDbgView].

## CIMV Coordinator driving [IDapClient] and formatting snapshot lines for [ICleoDbgCoordinator].
Class of ICleoDbgCoordinator is CleoDbgCoordinator{
	replace [String] is namespace: ['cleodbg', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', StringListEmitter],
		['base', 'struct', [Array, Map]],
		['base', 'tooling', 'debug', [DapFrame, DapStopEvent, DapVariable]],
		['cleodbg', 'coordinator', 'interfaces', [ICleoDbgCoordinator, IDapClient]],
		['cleodbg', 'model', CleoDbgState],
		['cleodbg', 'util', CleoDbgConstants]
	];

	IDapClient is client;
	CleoDbgState is state: ();
	local StringListEmitter is backtraceEm: (initial: [CleoDbgConstants:EMPTY_BACKTRACE]);
	local StringListEmitter is localsEm: (initial: [CleoDbgConstants:EMPTY_LOCALS]);
	local StringListEmitter is outputEm: (initial: [CleoDbgConstants:EMPTY_OUTPUT]);

	## Initializes the coordinator with an [IDapClient] implementation.
	##
	## @param client: DAP client port used to drive debugging sessions.
	replace Function is init(IDapClient is client){
		:client: client;
	}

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
		local Int is resolvedTimeout: if({ timeoutMs > 0 }, { timeoutMs }, { CleoDbgConstants:DEFAULT_TIMEOUT_MS });
		state:resetSession(program: program, timeout: resolvedTimeout);
		if { !client:start(gdbPath: gdbPath) } then {
			state:markFailed(message: "Failed to start DAP adapter ({{client:lastError()}})");
			syncEmitters();
			return false;
		}
		if { !client:initialize() } then {
			state:markFailed(message: "DAP initialize failed: {{client:lastError()}}");
			syncEmitters();
			client:close();
			return false;
		}
		client:launch(program: program, args: targetArgs, stopAtEntry: stopAtEntry);
		applyBreakpoints(lineBreaks: lineBreaks, fnBreaks: fnBreaks);
		client:configurationDone();
		refreshAfterStop(ev: client:waitForStop(timeoutMs: state:timeoutMs));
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
	## @param ev: Stop event returned by `IDapClient:waitForStop`.
	local Function is refreshAfterStop(DapStopEvent is ev){
		if { ev:exited } then {
			state:markExited(reason: ev:reason, exitCode: ev:exitCode);
		} else if { !ev:stopped } then {
			state:markTimedOut();
		} else {
			state:markStopped(threadId: ev:threadId, reason: ev:reason, description: ev:description);
			refreshFramesAndLocals();
		}
		refreshOutputLines();
	}

	## Queries stack frames and local variables for [state:activeThreadId] and formats display lines.
	local Function is refreshFramesAndLocals(){
		local Array of DapFrame is frames: client:stackTrace(threadId: state:activeThreadId);
		local Array of String is nextBt: Array();
		local Int is maxFrames: CleoDbgConstants:MAX_BACKTRACE_FRAMES;
		local Int is limit: if({ frames:length() > maxFrames }, { maxFrames }, { frames:length() });
		times limit { (Int is i)
			local DapFrame is f: frames:get(index: i);
			local String is mark: if({ i == state:selectedFrameIdx }, { '>' }, { ' ' });
			nextBt:add(item: "{{mark}} #{{i}}  {{f:name}}  ({{f:file}}:{{f:line}})");
		}
		if { frames:length() > limit } then {
			nextBt:add(item: "  ... ({{frames:length() - limit}} more frame(s))");
		}
		if { nextBt:length() == 0 } then {
			nextBt:add(item: CleoDbgConstants:EMPTY_BACKTRACE);
		}
		state:frames: nextBt;

		local Array of String is nextLoc: Array();
		if { frames:length() > 0 } then {
			local Int is fIdx: if({ state:selectedFrameIdx >= 0 && state:selectedFrameIdx < frames:length() }, { state:selectedFrameIdx }, { 0 });
			local Array of DapVariable is vars: client:locals(frameId: frames:get(index: fIdx):id);
			times vars:length() { (Int is vi)
				local DapVariable is v: vars:get(index: vi);
				nextLoc:add(item: "{{v:name}} : {{v:typeName}} = {{v:value}}");
			}
		}
		if { nextLoc:length() == 0 } then {
			nextLoc:add(item: CleoDbgConstants:EMPTY_LOCALS);
		}
		state:locals: nextLoc;
		syncEmitters();
	}

	## Splits captured target output into display lines with an empty-state fallback.
	local Function is refreshOutputLines(){
		local Array of String is lines: Array();
		local String is rawOutput: client:lastOutput();
		if { rawOutput != '' } then {
			local Array of String is raw: rawOutput:lines();
			times raw:length() { (Int is i)
				lines:add(item: raw:get(index: i));
			}
		}
		if { lines:length() == 0 } then {
			lines:add(item: CleoDbgConstants:EMPTY_OUTPUT);
		}
		state:outputLines: lines;
		syncEmitters();
	}

	local Function of [String] is toStringList(Array of String is arr){
		local [String] is list: [];
		times arr:length() { (Int is i)
			list:push(item: arr:get(index: i));
		}
		return list;
	}

	local Function is syncEmitters(){
		backtraceEm:emit(value: toStringList(arr: state:frames));
		localsEm:emit(value: toStringList(arr: state:locals));
		outputEm:emit(value: toStringList(arr: state:outputLines));
	}

	## Returns the formatted session title including [state:programPath].
	##
	## @return: Session title string.
	replace Function of String is sessionTitle(){ "cleodbg · {{state:programPath}}" }

	## Returns the current stop/exit status summary.
	##
	## @return: Status summary string.
	replace Function of String is statusSummary(){ state:statusText }

	## Returns the formatted backtrace lines.
	##
	## @return: Array of backtrace lines.
	replace Function of Array of String is backtraceLines(){ state:frames }

	## Returns the formatted local variable lines.
	##
	## @return: Array of local variable lines.
	replace Function of Array of String is localLines(){ state:locals }

	## Returns the captured target output lines.
	##
	## @return: Array of output lines.
	replace Function of Array of String is outputLines(){ state:outputLines }

	## Returns a reactive [StringListEmitter] of formatted backtrace lines.
	##
	## @return: Backtrace line emitter.
	replace Function of StringListEmitter is backtraceEmitter(){ backtraceEm }

	## Returns a reactive [StringListEmitter] of formatted local variable lines.
	##
	## @return: Locals line emitter.
	replace Function of StringListEmitter is localEmitter(){ localsEm }

	## Returns a reactive [StringListEmitter] of captured target output lines.
	##
	## @return: Output line emitter.
	replace Function of StringListEmitter is outputEmitter(){ outputEm }

	## Returns the debugger command to execute when interactive input reaches EOF.
	##
	## @return: Default EOF command string.
	replace Function of String is eofCommand(){ 'q' }

	## Returns the result string from the last executed command.
	##
	## @return: Last command output string.
	replace Function of String is lastCommandResult(){ state:cmdResult }

	## Returns `true` when the debugging session has ended.
	##
	## @return: Session completion flag.
	replace Function of Boolean is isFinished(){ state:finished }

	## Executes one interactive debugger command (`c`, `n`, `s`, `o`, `frame <n>`, `p <expr>`, `q`).
	##
	## @param rawCmd: Raw command string entered at the prompt.
	replace Function is runCommand(String is rawCmd){
		local String is cmd: rawCmd:trim();
		match [
			{ cmd == '' }: {},
			{ cmd == 'q' || cmd == 'quit' }: {
				state:finished: true;
				state:stopped: false;
			},
			{ cmd:startsWith(prefix: 'frame ') || cmd:startsWith(prefix: 'f ') }: {
				local Int is off: if({ cmd:startsWith(prefix: 'frame ') }, { 6 }, { 2 });
				state:selectedFrameIdx: cmd:substring(start: off, end: cmd:length()):trim():parseInt(default: 0);
				refreshFramesAndLocals();
				state:cmdResult: "Selected frame #{{state:selectedFrameIdx}}";
			},
			{ cmd:startsWith(prefix: 'p ') }: {
				local Array of DapFrame is frames: client:stackTrace(threadId: state:activeThreadId);
				local Int is fid: if({ frames:length() > 0 }, { frames:get(index: 0):id }, { 0 });
				state:cmdResult: client:evaluate(expr: cmd:substring(start: 2, end: cmd:length()):trim(), frameId: fid);
			},
			{ cmd == 'c' || cmd == 'n' || cmd == 's' || cmd == 'o' }: {
				match [
					{ cmd == 'c' }: { client:continueExec(threadId: state:activeThreadId); },
					{ cmd == 'n' }: { client:next(threadId: state:activeThreadId); },
					{ cmd == 's' }: { client:stepIn(threadId: state:activeThreadId); },
					else: { client:stepOut(threadId: state:activeThreadId); }
				];
				state:cmdResult: '';
				refreshAfterStop(ev: client:waitForStop(timeoutMs: state:timeoutMs));
			},
			else: {
				state:cmdResult: "Unknown command '{{cmd}}' {{CleoDbgConstants:COMMAND_HELP}}";
			}
		];
	}

	## Runs the interactive debugger loop using boundary callbacks [onRender], [onReadLine], and [onOutput].
	##
	## @param onRender: Callback invoked to render the updated Cleo snapshot after a command.
	## @param onReadLine: Callback invoked to read the next command line from the user.
	## @param onOutput: Callback invoked when [runCommand] produces a non-empty response line.
	Function is runInteractive(Function() is onRender, Function of String() is onReadLine, Function(String) is onOutput){
		while { !state:finished } {
			runCommand(rawCmd: onReadLine());
			if { state:cmdResult != '' } then {
				onOutput(state:cmdResult);
			}
			if { !state:finished } then {
				onRender();
			}
		}
	}

	## Closes the underlying DAP session cleanly.
	Function is close(){
		client:close();
	}
}
