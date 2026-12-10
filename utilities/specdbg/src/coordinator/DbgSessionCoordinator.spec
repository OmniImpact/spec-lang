#! Package specdbg:coordinator
#! DAP session coordinator for [SpecDbg]: manages breakpoints, active thread/frame,
#! trace loops, scripted `-e/--ex` execution, and the interactive REPL.

Class is DbgSessionCoordinator{
	replace [String] is namespace: ['specdbg', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapThread, DapVariable]],
		['specdbg', 'util', DbgStrings],
		['specdbg', 'view', DbgOutputView]
	];

	DbgOutputView is view;
	Int is selectedFrameIdx: 0;
	Int is activeThreadId: -1;
	Int is waitTimeoutMs: 10000;
	String is breakCondition: '';

	## Initializes a [DbgSessionCoordinator] writing formatted output through [view].
	replace Function is init(DbgOutputView is view, Int is waitTimeoutMs: 10000, String is breakCondition: ''){
		:view: view;
		:waitTimeoutMs: waitTimeoutMs;
		:breakCondition: breakCondition;
	}

	## Returns the DAP frame id for the currently selected stack frame.
	Function of Int is activeFrameId(DapClient is client){
		local Array of DapFrame is frames: client:stackTrace(threadId: activeThreadId);
		if { frames:length() == 0 } then { return 0; }
		local Int is idx: selectedFrameIdx;
		if { idx < 0 || idx >= frames:length() } then { idx: 0; }
		return frames:get(index: idx):id;
	}

	local Function of Int is lastColonIndex(String is s){
		local Int is last: -1;
		times s:length() { (Int is idx)
			if { s:substring(start: idx, end: idx + 1) == ':' } then { last: idx; }
		}
		return last;
	}

	## Parses `<file>:<line>` and inserts it into [bpMap].
	Function is addBreakpointSpec(Map of Array of Int is bpMap, String is spec){
		local Int is colon: lastColonIndex(s: spec);
		if { colon <= 0 || colon + 1 >= spec:length() } then { return; }
		local String is file: spec:substring(start: 0, end: colon);
		local Int is line: spec:substring(start: colon + 1, end: spec:length()):parseInt(default: 0);
		if { line <= 0 } then { return; }
		if { !bpMap:has(key: file) } then {
			bpMap:set(key: file, value: Array());
		}
		bpMap:get(key: file, default: Array()):add(item: line);
	}

	## Sends all source and function breakpoints to [client].
	Function is applyAllBreakpoints(DapClient is client, Map of Array of Int is bpMap, Array of String is fnBreaks, Boolean is quiet){
		local Array of String is files: bpMap:keys();
		times files:length() { (Int is i)
			local String is file: files:get(index: i);
			local Array of Int is lines: bpMap:get(key: file, default: Array());
			local Array of Int is verified: client:setBreakpoints(file: file, lines: lines, condition: breakCondition);
			if { !quiet } then {
				Output:line("[bp] {{file}}: {{verified:length()}}/{{lines:length()}} verified");
			}
		}
		if { fnBreaks:length() > 0 } then {
			local Array of String is vFns: client:setFunctionBreakpoints(names: fnBreaks, condition: breakCondition);
			if { !quiet } then {
				Output:line("[bp-fn] {{vFns:length()}}/{{fnBreaks:length()}} verified");
			}
		}
	}

	## Runs a `--trace` hit loop up to [maxHits] or until exit/crash.
	Function is runTraceLoop(DapClient is client, DapStopEvent is firstEv, Int is maxHits){
		local DapStopEvent is ev: firstEv;
		local Int is hitNum: 0;
		while { hitNum < maxHits && ev:stopped } {
			local Boolean is isCrash: ev:reason == 'signal' || ev:reason == 'exception';
			if { isCrash } then {
				if { hitNum > 0 } then { Output:line(''); }
				activeThreadId: ev:threadId;
				selectedFrameIdx: 0;
				view:printStopReport(client: client, ev: ev, includeBacktrace: true);
				return;
			}
			hitNum: hitNum + 1;
			activeThreadId: ev:threadId;
			view:printTraceHit(client: client, ev: ev, hitNum: hitNum, maxHits: maxHits);
			if { hitNum < maxHits } then {
				client:continueExec(threadId: ev:threadId);
				ev: client:waitForStop(timeoutMs: waitTimeoutMs);
			}
		}
		if { ev:exited } then {
			Output:line('');
			view:printStopReport(client: client, ev: ev, includeBacktrace: false);
		} else {
			if { !ev:stopped } then {
				Output:line('');
				Output:line("SPECDBG: trace finished after {{hitNum}} hit(s) (no further hits within timeout)");
			}
		}
	}

	local Function of String is formatThreadsList(DapClient is client, Boolean is captureOnly){
		local Array of DapThread is tList: client:threads();
		local Array of String is lines: Array();
		times tList:length() { (Int is i)
			local DapThread is th: tList:get(index: i);
			local String is mark: if({ th:id == activeThreadId }, { '*' }, { ' ' });
			local String is ln: " {{mark}}Thread #{{th:id}}: {{th:name}}";
			lines:add(item: ln);
			if { !captureOnly } then { Output:line(ln); }
		}
		return lines:join(separator: "\n");
	}

	## Executes one REPL or `-e/--ex` debugger command. Returns `'__QUIT__'` when session ends.
	Function of String is runSingleCommand(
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
			local String is helpTxt: 'Commands: b <file>:<line>, bf <sym>, c, n, s, o, bt [n], frame <n>, threads, locals, p <expr>, regs, disas [sym], mem <addr> [n], raw <cmd>, q';
			if { !captureOnly } then { Output:line(helpTxt); }
			return helpTxt;
		}
		if { cmd == 'threads' || cmd == 't' } then {
			return formatThreadsList(client: client, captureOnly: captureOnly);
		}
		if { cmd == 'bt' || cmd:startsWith(prefix: 'bt ') } then {
			local Int is lim: if({ cmd:startsWith(prefix: 'bt ') }, { cmd:substring(start: 3, end: cmd:length()):trim():parseInt(default: 30) }, { 30 });
			if { !captureOnly } then { view:printBacktrace(client: client, threadId: activeThreadId, maxFrames: lim); }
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
			if { !captureOnly } then { view:printLocalsForFrame(client: client, frameId: fid); }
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
			local String is res: client:evaluateRepl(expr: cmd:substring(start: 4, end: cmd:length()):trim(), frameId: fid);
			if { !captureOnly } then { Output:line(res); }
			return res;
		}
		if { cmd:startsWith(prefix: 'p ') } then {
			local Int is fid: activeFrameId(client: client);
			local String is res: client:evaluate(expr: cmd:substring(start: 2, end: cmd:length()):trim(), frameId: fid);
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
			if { ev:stopped } then {
				activeThreadId: ev:threadId;
				selectedFrameIdx: 0;
			}
			if { !captureOnly } then { view:printStopReport(client: client, ev: ev, includeBacktrace: false); }
			if { ev:exited } then { return '__QUIT__'; }
			return ev:reason;
		}
		local String is unk: "Unknown command '{{cmd}}'. Type 'help' for available commands.";
		if { !captureOnly } then { Output:line(unk); }
		return unk;
	}

	## Runs the interactive debugger REPL until EOF or `quit`.
	Function is runRepl(DapClient is client, Map of Array of Int is bpMap, Array of String is fnBreaks){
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
}
