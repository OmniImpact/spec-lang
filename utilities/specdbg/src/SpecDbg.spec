#! Package specdbg
#! Pure-Spec CLI debugger frontend driving [DapClient] (`gdb -i dap` / `lldb-dap`) with zero Python.
#! Supports interactive REPL, non-interactive `--batch` crash/breakpoint triage, repeatable `-e/--ex`
#! scripted commands, function breakpoints, frame selection, registers/disassembly/memory inspection,
#! and structured `--json` output.

Class is SpecDbg{
	replace [String] is namespace: ['specdbg'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'data', Json],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'struct', [Array, Map]],
		['specdbg', 'util', DbgStrings],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapVariable]]
	];

	Int is selectedFrameIdx: 0;
	Int is activeThreadId: -1;
	Int is waitTimeoutMs: 10000;
	Json is json: ();

	local Function of Int is activeFrameId(DapClient is client){
		local Array of DapFrame is frames: client:stackTrace(threadId: activeThreadId);
		if { frames:length() == 0 } then { return 0; }
		local Int is idx: selectedFrameIdx;
		if { idx < 0 || idx >= frames:length() } then { idx: 0; }
		return frames:get(index: idx):id;
	}

	local Function is printLocalsForFrame(DapClient is client, Int is frameId){
		local Array of DapVariable is vars: client:locals(frameId: frameId);
		times vars:length() { (Int is i)
			local DapVariable is v: vars:get(index: i);
			Output:line("    {{v:name}} : {{v:typeName}} = {{v:value}}");
		}
	}

	local Function is printLocationAndLocals(DapClient is client, DapStopEvent is ev){
		if { ev:exited } then {
			Output:line("[exited] reason={{ev:reason}} code={{ev:exitCode}}");
			return;
		}
		if { !ev:stopped } then {
			Output:line('[timeout] no stop event received');
			return;
		}
		activeThreadId: ev:threadId;
		selectedFrameIdx: 0;
		Output:line("[stopped] reason={{ev:reason}} thread={{ev:threadId}} {{ev:description}}");
		local Array of DapFrame is frames: client:stackTrace(threadId: ev:threadId);
		if { frames:length() > 0 } then {
			local DapFrame is top: frames:get(index: 0);
			Output:line("  at {{top:name}} ({{top:file}}:{{top:line}})");
			printLocalsForFrame(client: client, frameId: top:id);
		}
	}

	local Function is printBacktrace(DapClient is client, Int is threadId: -1, Int is maxFrames: 30){
		local Int is tid: if({ threadId > 0 }, { threadId }, { activeThreadId });
		local Array of DapFrame is frames: client:stackTrace(threadId: tid);
		local Int is count: if({ maxFrames > 0 && frames:length() > maxFrames }, { maxFrames }, { frames:length() });
		times count { (Int is i)
			local DapFrame is f: frames:get(index: i);
			local String is marker: if({ i == selectedFrameIdx }, { '*' }, { ' ' });
			Output:line(" {{marker}}#{{i}} {{f:name}} at {{f:file}}:{{f:line}}");
		}
		if { frames:length() > count } then {
			Output:line("  ... ({{frames:length() - count}} more frame(s))");
		}
	}

	local Function of Int is lastColonIndex(String is s){
		local Int is last: -1;
		times s:length() { (Int is idx)
			if { s:substring(start: idx, end: idx + 1) == ':' } then { last: idx; }
		}
		return last;
	}

	local Function is addBreakpointSpec(Map of Array of Int is bpMap, String is spec){
		local Int is colon: lastColonIndex(s: spec);
		if { colon <= 0 || colon + 1 >= spec:length() } then { return; }
		local String is file: spec:substring(start: 0, end: colon);
		local Int is line: spec:substring(start: colon + 1, end: spec:length()):parseInt(default: 0);
		if { line <= 0 } then { return; }
		if { !bpMap:has(key: file) } then {
			bpMap:set(key: file, value: Array());
		}
		local Array of Int is lines: bpMap:get(key: file, default: Array());
		lines:add(item: line);
	}

	local Function is applyAllBreakpoints(DapClient is client, Map of Array of Int is bpMap, Array of String is fnBreaks, Boolean is quiet){
		local Array of String is files: bpMap:keys();
		times files:length() { (Int is i)
			local String is file: files:get(index: i);
			local Array of Int is lines: bpMap:get(key: file, default: Array());
			local Array of Int is verified: client:setBreakpoints(file: file, lines: lines);
			if { !quiet } then {
				Output:line("[bp] {{file}}: {{verified:length()}}/{{lines:length()}} verified");
			}
		}
		if { fnBreaks:length() > 0 } then {
			local Array of String is vFns: client:setFunctionBreakpoints(names: fnBreaks);
			if { !quiet } then {
				Output:line("[bp-fn] {{vFns:length()}}/{{fnBreaks:length()}} verified");
			}
		}
	}

	local Function of String is runSingleCommand(
		DapClient is client,
		Map of Array of Int is bpMap,
		Array of String is fnBreaks,
		String is rawCmd,
		Boolean is captureOnly
	){
		local String is cmd: rawCmd:trim();
		if { cmd == '' } then { return ''; }
		if { cmd == 'q' || cmd == 'quit' || cmd == 'exit' } then { return '__QUIT__'; }
		if { cmd == 'help' || cmd == 'h' } then {
			local String is helpTxt: 'Commands: b <file>:<line>, bf <sym>, c, n, s, o, bt [n], frame <n>, locals, p <expr>, regs, disas [sym], mem <addr> [n], raw <cmd>, q';
			if { !captureOnly } then { Output:line(helpTxt); }
			return helpTxt;
		}
		if { cmd == 'bt' || cmd:startsWith(prefix: 'bt ') } then {
			local Int is lim: 30;
			if { cmd:startsWith(prefix: 'bt ') } then {
				lim: cmd:substring(start: 3, end: cmd:length()):trim():parseInt(default: 30);
			}
			if { !captureOnly } then { printBacktrace(client: client, maxFrames: lim); }
			return 'ok';
		}
		if { cmd:startsWith(prefix: 'frame ') || cmd:startsWith(prefix: 'f ') } then {
			local Int is off: if({ cmd:startsWith(prefix: 'frame ') }, { 6 }, { 2 });
			local Int is idx: cmd:substring(start: off, end: cmd:length()):trim():parseInt(default: 0);
			local Array of DapFrame is frames: client:stackTrace(threadId: activeThreadId);
			if { idx >= 0 && idx < frames:length() } then {
				selectedFrameIdx: idx;
				local DapFrame is sel: frames:get(index: idx);
				local String is msg: "Frame #{{idx}}: {{sel:name}} at {{sel:file}}:{{sel:line}}";
				if { !captureOnly } then { Output:line(msg); }
				return msg;
			}
			local String is oob: "Frame #{{idx}} out of range (0..{{frames:length() - 1}})";
			if { !captureOnly } then { Output:line(oob); }
			return oob;
		}
		if { cmd == 'locals' } then {
			local Int is fid: activeFrameId(client: client);
			if { !captureOnly } then { printLocalsForFrame(client: client, frameId: fid); }
			return 'ok';
		}
		if { cmd == 'regs' } then {
			local Int is fid: activeFrameId(client: client);
			local Array of DapVariable is rList: client:registers(frameId: fid);
			local Array of String is lines: Array();
			times rList:length() { (Int is i)
				local DapVariable is rv: rList:get(index: i);
				local String is ln: "  {{rv:name}} = {{rv:value}}";
				lines:add(item: ln);
				if { !captureOnly } then { Output:line(ln); }
			}
			return lines:join(separator: "\n");
		}
		if { cmd == 'disas' || cmd:startsWith(prefix: 'disas ') } then {
			local Int is fid: activeFrameId(client: client);
			local String is gdbCmd: if({ cmd == 'disas' }, { 'disassemble' }, { "disassemble {{cmd:substring(start: 6, end: cmd:length()):trim()}}" });
			local String is res: client:evaluateRepl(expr: gdbCmd, frameId: fid);
			if { !captureOnly } then { Output:line(res); }
			return res;
		}
		if { cmd:startsWith(prefix: 'mem ') } then {
			local Int is fid: activeFrameId(client: client);
			local Array of String is parts: cmd:substring(start: 4, end: cmd:length()):trim():split(delimiter: ' ');
			local String is addr: parts:get(index: 0, default: '');
			local Int is words: if({ parts:length() > 1 }, { parts:get(index: 1, default: '4'):parseInt(default: 4) }, { 4 });
			local String is res: client:evaluateRepl(expr: "x/{{words}}gx {{addr}}", frameId: fid);
			if { !captureOnly } then { Output:line(res); }
			return res;
		}
		if { cmd:startsWith(prefix: 'raw ') } then {
			local Int is fid: activeFrameId(client: client);
			local String is rawExpr: cmd:substring(start: 4, end: cmd:length()):trim();
			local String is res: client:evaluateRepl(expr: rawExpr, frameId: fid);
			if { !captureOnly } then { Output:line(res); }
			return res;
		}
		if { cmd:startsWith(prefix: 'p ') } then {
			local Int is fid: activeFrameId(client: client);
			local String is expr: cmd:substring(start: 2, end: cmd:length()):trim();
			local String is res: client:evaluate(expr: expr, frameId: fid);
			if { !captureOnly } then { Output:line("  = {{res}}"); }
			return res;
		}
		if { cmd:startsWith(prefix: 'bf ') } then {
			local String is sym: cmd:substring(start: 3, end: cmd:length()):trim();
			if { sym != '' } then {
				fnBreaks:add(item: sym);
				local Array of String is vf: client:setFunctionBreakpoints(names: fnBreaks);
				local String is msg: "[bp-fn] {{vf:length()}}/{{fnBreaks:length()}} verified";
				if { !captureOnly } then { Output:line(msg); }
				return msg;
			}
			return '';
		}
		if { cmd:startsWith(prefix: 'b ') } then {
			addBreakpointSpec(bpMap: bpMap, spec: cmd:substring(start: 2, end: cmd:length()):trim());
			applyAllBreakpoints(client: client, bpMap: bpMap, fnBreaks: fnBreaks, quiet: captureOnly);
			return 'ok';
		}
		if { cmd == 'c' || cmd == 'continue' || cmd == 'n' || cmd == 'next' || cmd == 's' || cmd == 'step' || cmd == 'o' || cmd == 'out' } then {
			if { cmd == 'c' || cmd == 'continue' } then { client:continueExec(threadId: activeThreadId); }
			if { cmd == 'n' || cmd == 'next' } then { client:next(threadId: activeThreadId); }
			if { cmd == 's' || cmd == 'step' } then { client:stepIn(threadId: activeThreadId); }
			if { cmd == 'o' || cmd == 'out' } then { client:stepOut(threadId: activeThreadId); }
			local DapStopEvent is ev: client:waitForStop(timeoutMs: waitTimeoutMs);
			if { !captureOnly } then { printLocationAndLocals(client: client, ev: ev); }
			if { ev:exited } then { return '__QUIT__'; }
			return ev:reason;
		}
		local String is unk: "Unknown command '{{cmd}}'. Type 'help' for available commands.";
		if { !captureOnly } then { Output:line(unk); }
		return unk;
	}

	local Function is emitJsonReport(DapClient is client, DapStopEvent is ev, Array of String is cmdOutputs){
		local Array of DapFrame is frames: if({ ev:stopped }, { client:stackTrace(threadId: ev:threadId) }, { Array() });
		local Array of String is frameJsons: Array();
		times frames:length() { (Int is i)
			local DapFrame is f: frames:get(index: i);
			frameJsons:add(item: "{\"index\":{{i}},\"name\":{{json:stringify(value: f:name)}},\"file\":{{json:stringify(value: f:file)}},\"line\":{{f:line}}}");
		}
		local Array of String is localJsons: Array();
		if { frames:length() > 0 } then {
			local Int is fid: activeFrameId(client: client);
			local Array of DapVariable is vars: client:locals(frameId: fid);
			times vars:length() { (Int is i)
				local DapVariable is v: vars:get(index: i);
				localJsons:add(item: "{\"name\":{{json:stringify(value: v:name)}},\"type\":{{json:stringify(value: v:typeName)}},\"value\":{{json:stringify(value: v:value)}}}");
			}
		}
		local Array of String is cmdJsons: Array();
		times cmdOutputs:length() { (Int is i)
			cmdJsons:add(item: json:stringify(value: cmdOutputs:get(index: i)));
		}
		local String is stoppedStr: if({ ev:stopped }, { 'true' }, { 'false' });
		local String is exitedStr: if({ ev:exited }, { 'true' }, { 'false' });
		Output:line("{\"stop\":{\"stopped\":{{stoppedStr}},\"exited\":{{exitedStr}},\"reason\":{{json:stringify(value: ev:reason)}},\"exitCode\":{{ev:exitCode}},\"threadId\":{{ev:threadId}},\"description\":{{json:stringify(value: ev:description)}}},\"frames\":[{{frameJsons:join(separator: ',')}}],\"locals\":[{{localJsons:join(separator: ',')}}],\"commands\":[{{cmdJsons:join(separator: ',')}}],\"output\":{{json:stringify(value: client:lastOutput)}}}");
	}

	local Function is runRepl(DapClient is client, Map of Array of Int is bpMap, Array of String is fnBreaks){
		forever {
			Output:consOut(text: DbgStrings:PROMPT);
			local Boolean is gotLine: false;
			local String is line: '';
			Input:readLine(onLine: local Function(String is text){
				gotLine: true;
				line: text;
			});
			if { !gotLine } then { return false; }
			local String is res: runSingleCommand(client: client, bpMap: bpMap, fnBreaks: fnBreaks, rawCmd: line, captureOnly: false);
			if { res == '__QUIT__' } then { return false; }
			return true;
		}
	}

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

		local String is gdbPath: cli:getString(name: 'gdb', default: DbgStrings:DEFAULT_GDB);
		local Boolean is jsonMode: cli:getBool(name: 'json');
		local Boolean is batchMode: jsonMode || cli:getBool(name: 'batch');
		local Boolean is stopAtEntry: cli:getBool(name: 'stop-at-entry');
		waitTimeoutMs: cli:getInt(name: 'timeout', default: 10000);
		if { waitTimeoutMs <= 0 } then { waitTimeoutMs: 10000; }

		local Map of Array of Int is bpMap: Map();
		local Array of String is rawBreaks: cli:getList(name: 'break');
		times rawBreaks:length() { (Int is bi)
			addBreakpointSpec(bpMap: bpMap, spec: rawBreaks:get(index: bi):trim());
		}
		local Array of String is fnBreaks: cli:getList(name: 'break-fn');
		local Array of String is exCmds: cli:getList(name: 'ex');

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
		applyAllBreakpoints(client: client, bpMap: bpMap, fnBreaks: fnBreaks, quiet: jsonMode);
		client:configurationDone();

		local DapStopEvent is ev: client:waitForStop(timeoutMs: waitTimeoutMs);
		if { ev:stopped } then { activeThreadId: ev:threadId; }

		if { jsonMode } then {
			local Array of String is cmdOutputs: Array();
			if { ev:stopped } then {
				times exCmds:length() { (Int is ei)
					local String is out: runSingleCommand(client: client, bpMap: bpMap, fnBreaks: fnBreaks, rawCmd: exCmds:get(index: ei), captureOnly: true);
					if { out != '__QUIT__' } then { cmdOutputs:add(item: out); }
				}
			}
			emitJsonReport(client: client, ev: ev, cmdOutputs: cmdOutputs);
			client:close();
			return;
		}

		printLocationAndLocals(client: client, ev: ev);

		if { batchMode || ev:exited } then {
			if { ev:stopped } then {
				if { exCmds:length() > 0 } then {
					times exCmds:length() { (Int is ei)
						local String is cmdStr: exCmds:get(index: ei);
						Output:line("({{cmdStr}})");
						local String is res: runSingleCommand(client: client, bpMap: bpMap, fnBreaks: fnBreaks, rawCmd: cmdStr, captureOnly: false);
						if { res == '__QUIT__' } then {
							client:close();
							return;
						}
					}
				} else {
					Output:line('--- backtrace ---');
					printBacktrace(client: client, threadId: ev:threadId);
				}
			}
			if { client:lastOutput != '' } then {
				Output:line('--- program output ---');
				Output:consOut(text: client:lastOutput);
			}
			client:close();
			return;
		}

		runRepl(client: client, bpMap: bpMap, fnBreaks: fnBreaks);
		client:close();
	}
}
