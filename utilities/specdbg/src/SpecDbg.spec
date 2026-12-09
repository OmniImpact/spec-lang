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
		['specdbg', 'util', [DbgFormat, DbgStrings]],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapThread, DapVariable]]
	];

	Int is selectedFrameIdx: 0;
	Int is activeThreadId: -1;
	Int is waitTimeoutMs: 10000;
	Int is defaultMaxFrames: 30;
	String is runningFrom: '';
	String is explicitSourceDir: '';
	String is detectedSourceDir: '';
	String is breakCondition: '';
	Json is json: ();

	local Function of Int is activeFrameId(DapClient is client){
		local Array of DapFrame is frames: client:stackTrace(threadId: activeThreadId);
		if { frames:length() == 0 } then { return 0; }
		local Int is idx: selectedFrameIdx;
		if { idx < 0 || idx >= frames:length() } then { idx: 0; }
		return frames:get(index: idx):id;
	}

	local Function is printLocalsForFrame(DapClient is client, Int is frameId, Int is depth: 0, Boolean is hasNextTopGroup: false, Boolean is hasChild: false){
		local Array of DapVariable is vars: client:locals(frameId: frameId);
		times vars:length() { (Int is i)
			local DapVariable is v: vars:get(index: i);
			Output:line(DbgFormat:shared:formatLocalLine(
				depth: depth,
				hasNextTopGroup: hasNextTopGroup,
				hasChild: hasChild,
				name: v:name,
				typeName: v:typeName,
				value: v:value
			));
		}
	}

	local Function of Boolean is sliceHasNextTopGroup(Array of Int is depths, Int is pos, Boolean is hasMore){
		if { hasMore } then { return true; }
		local Int is j: pos + 1;
		while { j < depths:length() } {
			if { depths:get(index: j, default: 0) == 0 } then { return true; }
			j: j + 1;
		}
		return false;
	}

	local Function is printFrameSlice(
		DapClient is client,
		Array of DapFrame is frames,
		Int is startIndex,
		Int is count,
		Boolean is hasMore,
		Int is remaining,
		Boolean is includeTopLocals
	){
		local Array of Int is depths: DbgFormat:shared:computeClassDepths(frames: frames, startIndex: startIndex, count: count);
		times count { (Int is i)
			local Int is fi: startIndex + i;
			local DapFrame is f: frames:get(index: fi);
			local Int is d: depths:get(index: i, default: 0);
			local Boolean is hasChild: i + 1 < count && depths:get(index: i + 1, default: 0) > d;
			local Boolean is hasNextTop: sliceHasNextTopGroup(depths: depths, pos: i, hasMore: hasMore);
			Output:line(DbgFormat:shared:formatClassFrameLine(
				displayIndex: fi,
				frame: f,
				sourceDir: detectedSourceDir,
				depth: d,
				hasChild: hasChild,
				hasNextTopGroup: hasNextTop
			));
			if { includeTopLocals && i == 0 } then {
				printLocalsForFrame(client: client, frameId: f:id, depth: d, hasNextTopGroup: hasNextTop, hasChild: hasChild);
			}
		}
		if { hasMore && remaining > 0 } then {
			Output:line(DbgFormat:shared:formatTruncatedLine(remaining: remaining));
		}
	}

	local Function is printLocalStacktrace(DapClient is client, Array of DapFrame is frames){
		if { frames:length() == 0 } then { return; }
		if { DbgFormat:shared:isLocalFrame(frame: frames:get(index: 0), sourceDir: detectedSourceDir) } then { return; }
		local Int is firstLocal: -1;
		local Int is i: 1;
		while { i < frames:length() && firstLocal < 0 } {
			if { DbgFormat:shared:isLocalFrame(frame: frames:get(index: i), sourceDir: detectedSourceDir) } then {
				firstLocal: i;
			}
			i: i + 1;
		}
		if { firstLocal < 0 } then { return; }
		local Int is endLocal: firstLocal;
		while { endLocal + 1 < frames:length() && DbgFormat:shared:isLocalFrame(frame: frames:get(index: endLocal + 1), sourceDir: detectedSourceDir) } {
			endLocal: endLocal + 1;
		}
		local Int is localCount: (endLocal - firstLocal) + 1;
		Output:line('Local Stacktrace:');
		printFrameSlice(
			client: client,
			frames: frames,
			startIndex: firstLocal,
			count: localCount,
			hasMore: false,
			remaining: 0,
			includeTopLocals: false
		);
		local DapFrame is triggerFrame: frames:get(index: firstLocal);
		local Array of String is localSrc: DbgFormat:shared:formatSourceContext(filePath: triggerFrame:file, line: triggerFrame:line, radius: 1);
		if { localSrc:length() > 0 } then {
			times localSrc:length() { (Int is si)
				Output:line(localSrc:get(index: si));
			}
		}
	}

	local Function is printBacktraceFrames(DapClient is client, Array of DapFrame is frames, Int is maxFrames, Boolean is includeTopLocals){
		local Int is count: if({ maxFrames > 0 && frames:length() > maxFrames }, { maxFrames }, { frames:length() });
		local Int is total: if({ client:lastTotalFrames > frames:length() }, { client:lastTotalFrames }, { frames:length() });
		local Boolean is hasMore: total > count;
		printFrameSlice(
			client: client,
			frames: frames,
			startIndex: 0,
			count: count,
			hasMore: hasMore,
			remaining: total - count,
			includeTopLocals: includeTopLocals
		);
	}

	local Function is printFrameState(DapClient is client, Int is frameId){
		local Array of DapVariable is vars: client:locals(frameId: frameId);
		if { vars:length() == 0 } then { return; }
		Output:line('Arguments & Locals:');
		times vars:length() { (Int is i)
			local DapVariable is v: vars:get(index: i);
			if { v:name == 'self' } then {
				local String is rtRaw: client:runtimeTypeName(varName: 'self', frameId: frameId);
				local String is rtName: DbgFormat:shared:demangleTypeName(rawName: rtRaw);
				local String is hdrType: if({ rtName != '' }, { rtName }, { DbgFormat:shared:demangleTypeName(rawName: v:typeName) });
				if { hdrType != '' } then {
					Output:line("  self = {{hdrType}} at {{v:value}}");
				} else {
					Output:line("  self = {{v:value}}");
				}
				if { v:variablesReference > 0 } then {
					local Array of DapVariable is fields: client:expandVariable(
						variablesReference: v:variablesReference,
						frameId: frameId,
						parentExpr: 'self'
					);
					local Int is fCount: fields:length();
					local Int is startIdx: if({ fCount > 10 }, { fCount - 10 }, { 0 });
					if { startIdx > 0 } then {
						Output:line("    ... ({{startIdx}} inherited field(s))");
					}
					local Int is fi: startIdx;
					while { fi < fCount } {
						local DapVariable is fv: fields:get(index: fi);
						Output:line("    .{{fv:name}} = {{fv:value}}");
						fi: fi + 1;
					}
				}
			} else {
				if { v:typeName != '' } then {
					Output:line("  {{v:name}} : {{v:typeName}} = {{v:value}}");
				} else {
					Output:line("  {{v:name}} = {{v:value}}");
				}
			}
		}
	}

	local Function is printStopReport(DapClient is client, DapStopEvent is ev, Boolean is includeBacktrace){
		local String is appName: DbgFormat:shared:detectAppName(sourceDir: detectedSourceDir, programPath: runningFrom);
		local String is ts: DbgFormat:shared:currentTimestamp();
		if { ev:exited } then {
			Output:line("SPECDBG: `{{appName}}` exited at {{ts}} (reason: {{ev:reason}}, code: {{ev:exitCode}})");
			return;
		}
		if { !ev:stopped } then {
			Output:line("SPECDBG: `{{appName}}` timed out at {{ts}} waiting for stop event");
			return;
		}
		activeThreadId: ev:threadId;
		selectedFrameIdx: 0;
		local Int is fetchLevels: if({ defaultMaxFrames > 64 }, { defaultMaxFrames }, { 64 });
		local Array of DapFrame is frames: client:stackTrace(threadId: ev:threadId, levels: fetchLevels);
		detectedSourceDir: DbgFormat:shared:detectSourceDir(frames: frames, explicitDir: explicitSourceDir);
		appName: DbgFormat:shared:detectAppName(sourceDir: detectedSourceDir, programPath: runningFrom);
		local Boolean is isCrash: ev:reason == 'signal' || ev:reason == 'exception';
		local String is verb: if({ isCrash }, { 'has crashed' }, { 'stopped' });
		local Int is topFrameId: if({ frames:length() > 0 }, { frames:get(index: 0):id }, { -1 });
		local String is desc: client:describeStop(ev: ev, topFrameId: topFrameId, frames: frames);

		Output:line("SPECDBG: `{{appName}}` {{verb}} on thread {{ev:threadId}} at {{ts}}");
		Output:line("Running From: `{{runningFrom}}`");
		Output:line("Source Directory: `{{detectedSourceDir}}`");
		if { frames:length() > 0 } then {
			local DapFrame is top: frames:get(index: 0);
			local String is fromLoc: DbgFormat:shared:formatFromLocation(frame: top, sourceDir: detectedSourceDir);
			Output:line("From: `{{fromLoc}}`");
		}
		Output:line("Reason: {{ev:reason}}");
		Output:line("Description: {{desc}}");
		if { frames:length() > 0 } then {
			local DapFrame is topFrame: frames:get(index: 0);
			local Array of String is srcLines: DbgFormat:shared:formatSourceContext(filePath: topFrame:file, line: topFrame:line, radius: 2);
			if { srcLines:length() > 0 } then {
				Output:line('Source:');
				times srcLines:length() { (Int is si)
					Output:line(srcLines:get(index: si));
				}
			}
			printFrameState(client: client, frameId: topFrame:id);
		}
		if { includeBacktrace && frames:length() > 0 } then {
			printLocalStacktrace(client: client, frames: frames);
			Output:line('Full Stacktrace:');
			printBacktraceFrames(client: client, frames: frames, maxFrames: defaultMaxFrames, includeTopLocals: false);
		}
	}

	local Function is printBacktrace(DapClient is client, Int is threadId: -1, Int is maxFrames: 30){
		local Int is tid: if({ threadId > 0 }, { threadId }, { activeThreadId });
		local Int is fetchLevels: if({ maxFrames > 64 }, { maxFrames }, { 64 });
		local Array of DapFrame is frames: client:stackTrace(threadId: tid, levels: fetchLevels);
		if { detectedSourceDir == '' } then {
			detectedSourceDir: DbgFormat:shared:detectSourceDir(frames: frames, explicitDir: explicitSourceDir);
		}
		printBacktraceFrames(client: client, frames: frames, maxFrames: maxFrames, includeTopLocals: false);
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

	local Function is printTraceHit(DapClient is client, DapStopEvent is ev, Int is hitNum, Int is maxHits){
		activeThreadId: ev:threadId;
		local Int is levels: if({ detectedSourceDir == '' }, { 32 }, { 8 });
		local Array of DapFrame is frames: client:stackTrace(threadId: ev:threadId, levels: levels);
		local String is ts: DbgFormat:shared:currentTimestamp();
		if { detectedSourceDir == '' } then {
			detectedSourceDir: DbgFormat:shared:detectSourceDir(frames: frames, explicitDir: explicitSourceDir);
			local String is appName: DbgFormat:shared:detectAppName(sourceDir: detectedSourceDir, programPath: runningFrom);
			Output:line("SPECDBG: `{{appName}}` trace session (max {{maxHits}} hit(s)) at {{ts}}");
			Output:line("Running From: `{{runningFrom}}`");
			Output:line("Source Directory: `{{detectedSourceDir}}`");
			if { breakCondition != '' } then {
				Output:line("Condition: `{{breakCondition}}`");
			}
		}
		Output:line('');
		Output:line("Hit #{{hitNum}} on thread {{ev:threadId}} at {{ts}}");
		if { frames:length() == 0 } then {
			Output:line("Reason: {{ev:reason}}");
			return;
		}
		local DapFrame is top: frames:get(index: 0);
		local String is sym: DbgFormat:shared:demangleSymbol(rawName: top:name);
		local String is fromLoc: DbgFormat:shared:formatFromLocation(frame: top, sourceDir: detectedSourceDir);
		Output:line("From: `{{fromLoc}}`");
		if { frames:length() > 1 } then {
			local DapFrame is caller: frames:get(index: 1);
			local String is callerSym: DbgFormat:shared:demangleSymbol(rawName: caller:name);
			Output:line("Call: `{{sym}}` <- `{{callerSym}}`");
		} else {
			Output:line("Call: `{{sym}}`");
		}
		local Array of String is srcLines: DbgFormat:shared:formatSourceContext(filePath: top:file, line: top:line, radius: 1);
		if { srcLines:length() > 0 } then {
			Output:line('Source:');
			times srcLines:length() { (Int is si)
				Output:line(srcLines:get(index: si));
			}
		}
		printFrameState(client: client, frameId: top:id);
	}

	local Function is runTraceLoop(DapClient is client, DapStopEvent is firstEv, Int is maxHits){
		local DapStopEvent is ev: firstEv;
		local Int is hitNum: 0;
		while { hitNum < maxHits && ev:stopped } {
			local Boolean is isCrash: ev:reason == 'signal' || ev:reason == 'exception';
			if { isCrash } then {
				if { hitNum > 0 } then { Output:line(''); }
				printStopReport(client: client, ev: ev, includeBacktrace: true);
				return;
			}
			hitNum: hitNum + 1;
			printTraceHit(client: client, ev: ev, hitNum: hitNum, maxHits: maxHits);
			if { hitNum < maxHits } then {
				client:continueExec(threadId: ev:threadId);
				ev: client:waitForStop(timeoutMs: waitTimeoutMs);
			}
		}
		if { ev:exited } then {
			Output:line('');
			printStopReport(client: client, ev: ev, includeBacktrace: false);
		} else {
			if { !ev:stopped } then {
				Output:line('');
				Output:line("SPECDBG: trace finished after {{hitNum}} hit(s) (no further hits within timeout)");
			}
		}
	}

	local Function is applyAllBreakpoints(DapClient is client, Map of Array of Int is bpMap, Array of String is fnBreaks, Boolean is quiet){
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
			local String is helpTxt: 'Commands: b <file>:<line>, bf <sym>, c, n, s, o, bt [n], frame <n>, threads, locals, p <expr>, regs, disas [sym], mem <addr> [n], raw <cmd>, q';
			if { !captureOnly } then { Output:line(helpTxt); }
			return helpTxt;
		}
		if { cmd == 'threads' || cmd == 't' } then {
			return formatThreadsList(client: client, captureOnly: captureOnly);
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
			if { !captureOnly } then { printStopReport(client: client, ev: ev, includeBacktrace: false); }
			if { ev:exited } then { return '__QUIT__'; }
			return ev:reason;
		}
		local String is unk: "Unknown command '{{cmd}}'. Type 'help' for available commands.";
		if { !captureOnly } then { Output:line(unk); }
		return unk;
	}

	local Function is emitJsonReport(DapClient is client, DapStopEvent is ev, Array of String is cmdOutputs){
		local Int is fetchLevels: if({ defaultMaxFrames > 64 }, { defaultMaxFrames }, { 64 });
		local Array of DapFrame is frames: if({ ev:stopped }, { client:stackTrace(threadId: ev:threadId, levels: fetchLevels) }, { Array() });
		detectedSourceDir: DbgFormat:shared:detectSourceDir(frames: frames, explicitDir: explicitSourceDir);
		local String is appName: DbgFormat:shared:detectAppName(sourceDir: detectedSourceDir, programPath: runningFrom);
		local Int is topFrameId: if({ frames:length() > 0 }, { frames:get(index: 0):id }, { -1 });
		local String is desc: if({ ev:stopped }, { client:describeStop(ev: ev, topFrameId: topFrameId, frames: frames) }, { ev:description });
		local Array of String is frameJsons: Array();
		times frames:length() { (Int is i)
			local DapFrame is f: frames:get(index: i);
			frameJsons:add(item: "{\"index\":{{i}},\"name\":{{json:stringify(value: f:name)}},\"symbol\":{{json:stringify(value: DbgFormat:shared:demangleSymbol(rawName: f:name))}},\"file\":{{json:stringify(value: f:file)}},\"relFile\":{{json:stringify(value: DbgFormat:shared:relativePath(baseDir: detectedSourceDir, targetPath: f:file))}},\"line\":{{f:line}},\"column\":{{f:column}}}");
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
		Output:line("{\"app\":{{json:stringify(value: appName)}},\"runningFrom\":{{json:stringify(value: runningFrom)}},\"sourceDir\":{{json:stringify(value: detectedSourceDir)}},\"stop\":{\"stopped\":{{stoppedStr}},\"exited\":{{exitedStr}},\"reason\":{{json:stringify(value: ev:reason)}},\"exitCode\":{{ev:exitCode}},\"threadId\":{{ev:threadId}},\"description\":{{json:stringify(value: desc)}}},\"frames\":[{{frameJsons:join(separator: ',')}}],\"locals\":[{{localJsons:join(separator: ',')}}],\"commands\":[{{cmdJsons:join(separator: ',')}}],\"output\":{{json:stringify(value: client:lastOutput)}}}");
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
		runningFrom: DbgFormat:shared:resolveProgramPath(programPath: program);
		local Array of String is targetArgs: Array();
		range 1 pos:length() { (Int is pi)
			targetArgs:add(item: pos:get(index: pi));
		}

		local String is gdbPath: cli:getString(name: 'gdb', default: DbgStrings:DEFAULT_GDB);
		local Boolean is jsonMode: cli:getBool(name: 'json');
		local Array of String is rawTraces: cli:getList(name: 'trace');
		local Array of String is traceFns: cli:getList(name: 'trace-fn');
		local Boolean is traceMode: rawTraces:length() > 0 || traceFns:length() > 0;
		local Int is maxHits: cli:getInt(name: 'hits', default: if({ traceMode }, { 10 }, { 1 }));
		if { maxHits <= 0 } then { maxHits: 1; }
		local Boolean is batchMode: jsonMode || traceMode || maxHits > 1 || cli:getBool(name: 'batch');
		local Boolean is stopAtEntry: cli:getBool(name: 'stop-at-entry');
		explicitSourceDir: cli:getString(name: 'source-dir');
		breakCondition: cli:getString(name: 'when');
		defaultMaxFrames: cli:getInt(name: 'max-frames', default: 30);
		if { defaultMaxFrames <= 0 } then { defaultMaxFrames: 30; }
		waitTimeoutMs: cli:getInt(name: 'timeout', default: 10000);
		if { waitTimeoutMs <= 0 } then { waitTimeoutMs: 10000; }

		local Map of Array of Int is bpMap: Map();
		local Array of String is rawBreaks: cli:getList(name: 'break');
		times rawBreaks:length() { (Int is bi)
			addBreakpointSpec(bpMap: bpMap, spec: rawBreaks:get(index: bi):trim());
		}
		times rawTraces:length() { (Int is ti)
			addBreakpointSpec(bpMap: bpMap, spec: rawTraces:get(index: ti):trim());
		}
		local Array of String is fnBreaks: cli:getList(name: 'break-fn');
		times traceFns:length() { (Int is tfi)
			fnBreaks:add(item: traceFns:get(index: tfi):trim());
		}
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
		applyAllBreakpoints(client: client, bpMap: bpMap, fnBreaks: fnBreaks, quiet: jsonMode || traceMode);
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

		if { (traceMode || maxHits > 1) && exCmds:length() == 0 } then {
			runTraceLoop(client: client, firstEv: ev, maxHits: maxHits);
			client:close();
			return;
		}

		local Boolean is showAutoBt: (batchMode || ev:exited) && exCmds:length() == 0;
		printStopReport(client: client, ev: ev, includeBacktrace: showAutoBt);

		if { batchMode || ev:exited } then {
			if { ev:stopped && exCmds:length() > 0 } then {
				times exCmds:length() { (Int is ei)
					local String is cmdStr: exCmds:get(index: ei);
					Output:line("({{cmdStr}})");
					local String is res: runSingleCommand(client: client, bpMap: bpMap, fnBreaks: fnBreaks, rawCmd: cmdStr, captureOnly: false);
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

		runRepl(client: client, bpMap: bpMap, fnBreaks: fnBreaks);
		client:close();
	}
}
