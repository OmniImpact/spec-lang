#! Package specdbg
#! Pure-Spec CLI debugger frontend driving [DapClient] (`gdb -i dap`) with zero Python.

Class is SpecDbg{
	replace [String] is namespace: ['specdbg'];

	merge [[String]] is using: [
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'struct', [Array, Map]],
		['specdbg', 'util', DbgStrings],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapVariable]]
	];

	local Function is printUsage(){
		Output:line("{{DbgStrings:APP_NAME}} v{{DbgStrings:APP_VERSION}} - Native Spec DAP CLI Debugger");
		Output:line('Usage: specdbg [--break file:line ...] [--batch] [--stop-at-entry] [--gdb path] <binary>');
		Output:line('REPL commands: b <file>:<line>, c, n, s, o, bt, locals, p <expr>, help, q');
	}

	local Function is printLocationAndLocals(DapClient is client, DapStopEvent is ev){
		if({ ev:exited }, {
			Output:line("[exited] reason={{ev:reason}} code={{ev:exitCode}}");
			return;
		});
		if({ !ev:stopped }, {
			Output:line('[timeout] no stop event received');
			return;
		});
		Output:line("[stopped] reason={{ev:reason}} thread={{ev:threadId}} {{ev:description}}");
		local Array of DapFrame is frames: client:stackTrace(threadId: ev:threadId);
		if({ frames:length() > 0 }, {
			local DapFrame is top: frames:get(index: 0);
			Output:line("  at {{top:name}} ({{top:file}}:{{top:line}})");
			local Array of DapVariable is vars: client:locals(frameId: top:id);
			times(count: vars:length(), worker: local Function(Int is i){
				local DapVariable is v: vars:get(index: i);
				Output:line("    {{v:name}} : {{v:typeName}} = {{v:value}}");
			});
		});
	}

	local Function is printBacktrace(DapClient is client){
		local Array of DapFrame is frames: client:stackTrace();
		times(count: frames:length(), worker: local Function(Int is i){
			local DapFrame is f: frames:get(index: i);
			Output:line("  #{{i}} {{f:name}} at {{f:file}}:{{f:line}}");
		});
	}

	local Function of Int is lastColonIndex(String is s){
		local Int is last: -1;
		times(count: s:length(), worker: local Function(Int is idx){
			if({ s:substring(start: idx, end: idx + 1) == ':' }, { last: idx; });
		});
		return last;
	}

	local Function is addBreakpointSpec(Map of String to Array of Int is bpMap, String is spec){
		local Int is colon: lastColonIndex(s: spec);
		if({ colon <= 0 || colon + 1 >= spec:length() }, { return; });
		local String is file: spec:substring(start: 0, end: colon);
		local Int is line: spec:substring(start: colon + 1, end: spec:length()):parseInt(default: 0);
		if({ line <= 0 }, { return; });
		if({ !bpMap:has(key: file) }, {
			bpMap:set(key: file, value: Array());
		});
		local Array of Int is lines: bpMap:get(key: file, default: Array());
		lines:add(item: line);
	}

	local Function is applyAllBreakpoints(DapClient is client, Map of String to Array of Int is bpMap){
		local Array of String is files: bpMap:keys();
		times(count: files:length(), worker: local Function(Int is i){
			local String is file: files:get(index: i);
			local Array of Int is lines: bpMap:get(key: file, default: Array());
			local Array of Int is verified: client:setBreakpoints(file: file, lines: lines);
			Output:line("[bp] {{file}}: {{verified:length()}}/{{lines:length()}} verified");
		});
	}

	replace Function is init(Map of String to String is args){
		if({ args:has(key: 'help') || args:has(key: 'h') }, {
			printUsage();
			Process:exit(status: 0);
		});

		local String is program: args:get(key: '0', default: args:get(key: 'program', default: ''));
		if({ program == '' }, {
			printUsage();
			Process:exit(status: 1);
		});

		local String is gdbPath: args:get(key: 'gdb', default: DbgStrings:DEFAULT_GDB);
		local Boolean is batchMode: args:has(key: 'batch');
		local Boolean is stopAtEntry: args:has(key: 'stop-at-entry');
		local Map of String to Array of Int is bpMap: Map();

		local String is rawBreaks: args:get(key: 'break', default: args:get(key: 'b', default: ''));
		if({ rawBreaks != '' }, {
			local Array of String is specs: rawBreaks:split(delimiter: "\n");
			times(count: specs:length(), worker: local Function(Int is i){
				addBreakpointSpec(bpMap: bpMap, spec: specs:get(index: i):trim());
			});
		});

		local DapClient is client: DapClient();
		if({ !client:start(gdbPath: gdbPath) }, {
			Stderr:line("Failed to launch {{gdbPath}} -i dap");
			Process:exit(status: 1);
		});
		if({ !client:initialize() }, {
			Stderr:line("DAP initialize failed: {{client:lastError}}");
			client:close();
			Process:exit(status: 1);
		});

		client:launch(program: program, args: Array(), stopAtEntry: stopAtEntry);
		applyAllBreakpoints(client: client, bpMap: bpMap);
		client:configurationDone();

		local DapStopEvent is ev: client:waitForStop(timeoutMs: 10000);
		printLocationAndLocals(client: client, ev: ev);

		if({ batchMode || ev:exited }, {
			if({ client:lastOutput != '' }, {
				Output:line('--- program output ---');
				Output:consOut(text: client:lastOutput);
			});
			client:close();
			return;
		});

		# Interactive REPL
		forever(worker: {
			Output:consOut(text: DbgStrings:PROMPT);
			local Boolean is gotLine: false;
			local String is line: '';
			Input:readLine(onLine: local Function(String is text){
				gotLine: true;
				line: text:trim();
			});
			if({ !gotLine }, { return false; });
			if({ line == '' }, { return true; });
			local Int is sp: line:indexOf(search: ' ');
			local String is cmd: if({ sp > 0 }, { line:substring(start: 0, end: sp) }, { line });
			local String is rest: if({ sp > 0 }, { line:substring(start: sp + 1, end: line:length()):trim() }, { '' });

			return match(when: [
				{ cmd == DbgStrings:CMD_QUIT || cmd == DbgStrings:CMD_QUIT_LONG }: { false },
				{ cmd == DbgStrings:CMD_HELP }: { printUsage(); true },
				{ cmd == DbgStrings:CMD_BT }: { printBacktrace(client: client); true },
				{ cmd == DbgStrings:CMD_LOCALS }: {
					local Array of DapFrame is frs: client:stackTrace();
					if({ frs:length() > 0 }, {
						local Array of DapVariable is vs: client:locals(frameId: frs:get(index: 0):id);
						times(count: vs:length(), worker: local Function(Int is vi){
							local DapVariable is v: vs:get(index: vi);
							Output:line("  {{v:name}} : {{v:typeName}} = {{v:value}}");
						});
					});
					true
				},
				{ cmd == DbgStrings:CMD_BREAK || cmd == DbgStrings:CMD_BREAK_LONG }: {
					addBreakpointSpec(bpMap: bpMap, spec: rest);
					applyAllBreakpoints(client: client, bpMap: bpMap);
					true
				},
				{ cmd == DbgStrings:CMD_PRINT || cmd == DbgStrings:CMD_PRINT_LONG }: {
					local Array of DapFrame is frs: client:stackTrace();
					local Int is fid: if({ frs:length() > 0 }, { frs:get(index: 0):id }, { 0 });
					Output:line(client:evaluate(expr: rest, frameId: fid));
					true
				},
				{ cmd == DbgStrings:CMD_CONTINUE || cmd == DbgStrings:CMD_CONTINUE_LONG }: {
					client:continueExec();
					local DapStopEvent is nextEv: client:waitForStop(timeoutMs: 10000);
					printLocationAndLocals(client: client, ev: nextEv);
					!nextEv:exited
				},
				{ cmd == DbgStrings:CMD_NEXT || cmd == DbgStrings:CMD_NEXT_LONG }: {
					client:next();
					local DapStopEvent is nextEv: client:waitForStop(timeoutMs: 10000);
					printLocationAndLocals(client: client, ev: nextEv);
					!nextEv:exited
				},
				{ cmd == DbgStrings:CMD_STEP || cmd == DbgStrings:CMD_STEP_LONG }: {
					client:stepIn();
					local DapStopEvent is nextEv: client:waitForStop(timeoutMs: 10000);
					printLocationAndLocals(client: client, ev: nextEv);
					!nextEv:exited
				},
				{ cmd == DbgStrings:CMD_OUT || cmd == DbgStrings:CMD_OUT_LONG }: {
					client:stepOut();
					local DapStopEvent is nextEv: client:waitForStop(timeoutMs: 10000);
					printLocationAndLocals(client: client, ev: nextEv);
					!nextEv:exited
				},
				else: {
					Output:line("Unknown command '{{cmd}}'. Type 'help' for commands.");
					true
				}
			]);
		});

		client:close();
	}
}
