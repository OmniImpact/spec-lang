#! Package base:tooling:debug
#! Pure-Spec Debug Adapter Protocol (DAP) client driving `gdb -i dap` directly with zero Python.

Class is DapClient{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'struct', [Array, Map]],
		['base', 'data', Json],
		['base', 'tooling', 'debug', [
			DapFrame, DapInstruction, DapMemoryBlock, DapStopEvent,
			DapThread, DapTransport, DapVariable, DwarfLineReader, SpecValueFormatter
		]]
	];

	DapTransport is transport: ();
	Json is json: ();
	Int is seq: 0;
	Int is lastThreadId: 1;
	Int is lastTotalFrames: 0;
	String is launchedProgram: '';
	String is lastOutput: '';
	local String is lastError: '';
	local Boolean is isLldbAdapter: false;
	local Boolean is autoContinueOnConfigDone: false;
	local Boolean is hasPendingExit: false;
	local DapStopEvent is pendingExitEvent: ();
	Array of Map of Any is eventQueue: Array();

	## Returns the default native DAP adapter binary for the host OS (`gdb` on Linux, `lldb-dap` on macOS/Windows).
	Function of String is defaultAdapterCommand(){
		local String is os: Process:osName();
		if { os == 'macos' } then {
			local Array of String is macPaths: Array([
				'/Library/Developer/CommandLineTools/usr/bin/lldb-dap',
				'/Applications/Xcode.app/Contents/Developer/usr/bin/lldb-dap',
				'/opt/homebrew/opt/llvm/bin/lldb-dap',
				'/usr/local/opt/llvm/bin/lldb-dap'
			]);
			local Int is i: 0;
			while { i < macPaths:length() } {
				local String is p: macPaths:get(index: i);
				if { File:fileExists(path: p) } then { return p; }
				i: i + 1;
			}
			return 'lldb-dap';
		}
		if { os == 'windows' } then { return 'lldb-dap'; }
		return 'gdb';
	}

	## Returns the default CLI arguments for [adapterCmd] (`-i dap --quiet` for `gdb`, empty for `lldb-dap`).
	Function of Array of String is defaultAdapterArgs(String is adapterCmd){
		if { adapterCmd:toLower():contains(needle: 'lldb') } then { return Array(); }
		return Array(['-i', 'dap', '--quiet']);
	}

	## Starts the DAP adapter (defaulting to the host OS adapter) in [cwd].
	Function of Boolean is start(String is gdbPath: '', String is cwd: ''){
		seq: 0;
		lastOutput: '';
		lastError: '';
		eventQueue: Array();
		local String is cmd: if({ gdbPath != '' }, { gdbPath }, { defaultAdapterCommand() });
		isLldbAdapter: cmd:toLower():contains(needle: 'lldb');
		autoContinueOnConfigDone: false;
		hasPendingExit: false;
		pendingExitEvent: DapStopEvent();
		if { cmd:startsWith(prefix: '/') && !File:fileExists(path: cmd) } then {
			lastError: "Adapter binary not found: {{cmd}}";
			return false;
		}
		return transport:start(
			command: cmd,
			args: defaultAdapterArgs(adapterCmd: cmd),
			cwd: cwd
		);
	}

	local Function of Int is nextSeq(){
		seq: seq + 1;
		return seq;
	}

	local Function of String is jsonEscape(String is s){
		return json:stringify(value: s);
	}

	local Function of String is buildStringArrayJson(Array of String is items){
		local Array of String is parts: Array();
		times items:length() { (Int is i)
			parts:add(item: jsonEscape(s: items:get(index: i)));
		}
		return "[{{parts:join(separator: ',')}}]";
	}

	local Function is recordEvent(Map of Any is msg){
		local String is evName: json:getString(obj: msg, key: 'event');
		if { evName == 'output' } then {
			local Map of Any is body: json:getObject(obj: msg, key: 'body');
			local String is txt: json:getString(obj: body, key: 'output');
			if { txt != '' } then { lastOutput: "{{lastOutput}}{{txt}}"; }
		} else {
			eventQueue:add(item: msg);
		}
	}

	## Sends a DAP request without waiting for its response (used for `launch` before `configurationDone`).
	Function of Int is sendRequestAsync(String is command, String is argsJson: '{}'){
		local Int is reqSeq: nextSeq();
		local String is payload: "{\"seq\":{{reqSeq}},\"type\":\"request\",\"command\":{{jsonEscape(s: command)}},\"arguments\":{{argsJson}}}";
		if { !transport:sendJson(body: payload) } then {
			return -1;
		}
		return reqSeq;
	}

	## Sends a DAP request and waits up to [timeoutMs] for its matching response, queueing any events.
	Function of Map of Any is sendRequest(String is command, String is argsJson: '{}', Int is timeoutMs: 15000){
		local Int is reqSeq: sendRequestAsync(command: command, argsJson: argsJson);
		if { reqSeq < 0 } then {
			lastError: "Failed to send DAP request '{{command}}'";
			return Map();
		}
		local Map of Any is response: Map();
		forever {
			local Map of Any is msg: transport:readMessage(timeoutMs: timeoutMs);
			if { msg:length() == 0 } then {
				lastError: "Timed out waiting for DAP response to '{{command}}'";
				return false;
			}
			local String is msgType: json:getString(obj: msg, key: 'type');
			if { msgType == 'event' } then {
				recordEvent(msg: msg);
				return true;
			}
			if { msgType == 'response' && json:getInt(obj: msg, key: 'request_seq', default: -1) == reqSeq } then {
				response: msg;
				if { !json:getBool(obj: msg, key: 'success', default: false) } then {
					lastError: json:getString(obj: msg, key: 'message', default: "DAP request '{{command}}' failed");
				} else {
					lastError: '';
				}
				return false;
			}
			return true;
		}
		return response;
	}

	## Performs the DAP `initialize` handshake.
	Function of Boolean is initialize(){
		local String is args: '{"adapterID":"gdb","linesStartAt1":true,"columnsStartAt1":true,"pathFormat":"path"}';
		local Map of Any is resp: sendRequest(command: 'initialize', argsJson: args);
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Queues a DAP `launch` request for [program] with [args] and [cwd]. Call [setBreakpoints] then [configurationDone] next.
	Function of Boolean is launch(String is program, Array of String is args, String is cwd: '', Boolean is stopAtEntry: false){
		launchedProgram: program;
		local Boolean is effStop: stopAtEntry;
		autoContinueOnConfigDone: false;
		# GDB 14/15 DAP can start running immediately on `launch` when stopOnEntry is false,
		# racing `setBreakpoints`. Force an internal entry stop on GDB and auto-continue in `configurationDone`.
		if { !isLldbAdapter && !stopAtEntry } then {
			effStop: true;
			autoContinueOnConfigDone: true;
		}
		local String is stopFlag: if({ effStop }, { 'true' }, { 'false' });
		local String is cwdPart: if({ cwd != '' }, { ",\"cwd\":{{jsonEscape(s: cwd)}}" }, { '' });
		local String is argsJson: "{\"program\":{{jsonEscape(s: program)}},\"args\":{{buildStringArrayJson(items: args)}},\"stopAtBeginningOfMainSubprogram\":{{stopFlag}},\"stopOnEntry\":{{stopFlag}}{{cwdPart}}}";
		return sendRequestAsync(command: 'launch', argsJson: argsJson) > 0;
	}

	## Sets line breakpoints in [file] for [lines] (with optional [condition]), returning verified line numbers.
	Function of Array of Int is setBreakpoints(String is file, Array of Int is lines, String is condition: ''){
		local Array of String is bpParts: Array();
		local String is condPart: if({ condition != '' }, { ",\"condition\":{{jsonEscape(s: condition)}}" }, { '' });
		times lines:length() { (Int is i)
			bpParts:add(item: "{\"line\":{{lines:get(index: i)}}{{condPart}}}");
		}
		local String is bps: "[{{bpParts:join(separator: ',')}}]";
		local String is argsJson: "{\"source\":{\"path\":{{jsonEscape(s: file)}}},\"breakpoints\":{{bps}}}";
		local Map of Any is resp: sendRequest(command: 'setBreakpoints', argsJson: argsJson);
		local Array of Int is verified: Array();
		local Map of Any is body: json:getObject(obj: resp, key: 'body');
		local Array is arr: json:getArray(obj: body, key: 'breakpoints');
		times arr:length() { (Int is i)
			local Map of Any is bp: json:getObjectAt(arr: arr, index: i);
			local Int is bpLine: json:getInt(obj: bp, key: 'line', default: 0);
			if { json:getBool(obj: bp, key: 'verified', default: false) || json:getInt(obj: bp, key: 'id', default: 0) > 0 } then {
				verified:add(item: if({ bpLine > 0 }, { bpLine }, { lines:get(index: i, default: 0) }));
			}
		}
		return verified;
	}

	## Sets function/symbol breakpoints by [names] (with optional [condition]), returning verified names.
	Function of Array of String is setFunctionBreakpoints(Array of String is names, String is condition: ''){
		local Array of String is bpParts: Array();
		local String is condPart: if({ condition != '' }, { ",\"condition\":{{jsonEscape(s: condition)}}" }, { '' });
		times names:length() { (Int is i)
			bpParts:add(item: "{\"name\":{{jsonEscape(s: names:get(index: i))}}{{condPart}}}");
		}
		local String is bps: "[{{bpParts:join(separator: ',')}}]";
		local Map of Any is resp: sendRequest(command: 'setFunctionBreakpoints', argsJson: "{\"breakpoints\":{{bps}}}");
		local Array of String is verified: Array();
		local Map of Any is body: json:getObject(obj: resp, key: 'body');
		local Array is arr: json:getArray(obj: body, key: 'breakpoints');
		times arr:length() { (Int is i)
			local Map of Any is bp: json:getObjectAt(arr: arr, index: i);
			if { json:getBool(obj: bp, key: 'verified', default: false) || json:getInt(obj: bp, key: 'id', default: 0) > 0 } then {
				verified:add(item: names:get(index: i, default: ''));
			}
		}
		return verified;
	}

	## Sends `configurationDone` to start execution of the launched target.
	Function of Boolean is configurationDone(){
		local Map of Any is resp: sendRequest(command: 'configurationDone', argsJson: '{}');
		local Boolean is ok: json:getBool(obj: resp, key: 'success', default: false);
		if { !ok && lastError == 'notStopped' } then {
			# GDB 14/15 DAP returns `notStopped` for `configurationDone` when the target is already running.
			lastError: '';
			ok: true;
		}
		if { !ok } then { return false; }
		if { autoContinueOnConfigDone } then {
			autoContinueOnConfigDone: false;
			local DapStopEvent is entryEv: waitForStop(timeoutMs: 15000);
			if { entryEv:stopped && !entryEv:exited } then {
				return continueExec(threadId: entryEv:threadId);
			}
			if { entryEv:exited } then {
				hasPendingExit: true;
				pendingExitEvent: entryEv;
				return true;
			}
		}
		return true;
	}

	local Function of DapStopEvent is decodeStopOrExit(Map of Any is ev){
		local String is evName: json:getString(obj: ev, key: 'event');
		local Map of Any is body: json:getObject(obj: ev, key: 'body');
		if { evName == 'stopped' } then {
			local Int is tid: json:getInt(obj: body, key: 'threadId', default: lastThreadId);
			lastThreadId: tid;
			local String is desc: json:getString(obj: body, key: 'description');
			if { desc == '' } then { desc: json:getString(obj: body, key: 'text'); }
			return DapStopEvent(
				stopped: true,
				reason: json:getString(obj: body, key: 'reason', default: 'stopped'),
				threadId: tid,
				description: desc
			);
		}
		if { evName == 'exited' } then {
			return DapStopEvent(
				exited: true,
				reason: 'exited',
				exitCode: json:getInt(obj: body, key: 'exitCode', default: 0)
			);
		}
		if { evName == 'terminated' } then {
			return DapStopEvent(exited: true, reason: 'terminated');
		}
		return DapStopEvent();
	}

	## Non-blocking check for the next `stopped`, `exited`, or `terminated` event (returns empty [DapStopEvent] if still running).
	Function of DapStopEvent is pollStop(){
		return waitForStop(timeoutMs: 0);
	}

	## Waits up to [timeoutMs] for the next `stopped`, `exited`, or `terminated` event.
	Function of DapStopEvent is waitForStop(Int is timeoutMs: 8000){
		if { hasPendingExit } then {
			hasPendingExit: false;
			local DapStopEvent is evOut: pendingExitEvent;
			pendingExitEvent: DapStopEvent();
			return evOut;
		}
		local DapStopEvent is found: ();
		# Check any already-queued events first
		while { eventQueue:length() > 0 && !found:stopped && !found:exited } {
			local Map of Any is ev: eventQueue:get(index: 0);
			eventQueue:removeAt(index: 0);
			local DapStopEvent is decoded: decodeStopOrExit(ev: ev);
			if { decoded:stopped || decoded:exited } then { found: decoded; }
		}
		if { found:stopped || found:exited } then { return found; }

		forever {
			local Map of Any is msg: transport:readMessage(timeoutMs: timeoutMs);
			if { msg:length() == 0 } then { return false; }
			local String is msgType: json:getString(obj: msg, key: 'type');
			if { msgType == 'event' } then {
				local String is evName: json:getString(obj: msg, key: 'event');
				if { evName == 'output' } then {
					recordEvent(msg: msg);
					return true;
				}
				local DapStopEvent is decoded: decodeStopOrExit(ev: msg);
				if { decoded:stopped || decoded:exited } then {
					found: decoded;
					return false;
				}
			}
			return true;
		}
		return found;
	}

	## Resumes execution of [threadId].
	Function of Boolean is continueExec(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of Any is resp: sendRequest(command: 'continue', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Pauses execution of a running target on [threadId].
	Function of Boolean is pause(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of Any is resp: sendRequest(command: 'pause', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Lists all active threads in the debugged process.
	Function of Array of DapThread is threads(){
		local Array of DapThread is out: Array();
		local Map of Any is resp: sendRequest(command: 'threads', argsJson: '{}');
		local Map of Any is body: json:getObject(obj: resp, key: 'body');
		local Array is arr: json:getArray(obj: body, key: 'threads');
		local Boolean is sawStoppedTid: false;
		times arr:length() { (Int is i)
			local Map of Any is t: json:getObjectAt(arr: arr, index: i);
			local Int is tid: json:getInt(obj: t, key: 'id', default: 0);
			if { tid == lastThreadId } then { sawStoppedTid: true; }
			out:add(item: DapThread(
				id: tid,
				name: json:getString(obj: t, key: 'name')
			));
		}
		if { lastThreadId > 0 && !sawStoppedTid } then {
			out:add(item: DapThread(id: lastThreadId, name: "Thread {{lastThreadId}}"));
		}
		return out;
	}

	## Reads [count] bytes of raw target memory starting at [memoryReference] + [offset].
	Function of DapMemoryBlock is readMemory(String is memoryReference, Int is count: 64, Int is offset: 0){
		local Int is effCount: if({ count > 0 }, { count }, { 64 });
		local String is argsJson: "{\"memoryReference\":{{jsonEscape(s: memoryReference)}},\"offset\":{{offset}},\"count\":{{effCount}}}";
		local Map of Any is resp: sendRequest(command: 'readMemory', argsJson: argsJson);
		if { !json:getBool(obj: resp, key: 'success', default: false) } then {
			return DapMemoryBlock(address: memoryReference, unreadableBytes: effCount);
		}
		local Map of Any is body: json:getObject(obj: resp, key: 'body');
		return DapMemoryBlock(
			address: json:getString(obj: body, key: 'address', default: memoryReference),
			dataBase64: json:getString(obj: body, key: 'data'),
			unreadableBytes: json:getInt(obj: body, key: 'unreadableBytes', default: 0)
		);
	}

	## Disassembles [instructionCount] instructions starting at [memoryReference] (shifted by [instructionOffset]).
	Function of Array of DapInstruction is disassemble(String is memoryReference, Int is instructionCount: 16, Int is instructionOffset: 0){
		local Array of DapInstruction is out: Array();
		local Int is effCount: if({ instructionCount > 0 }, { instructionCount }, { 16 });
		local String is argsJson: "{\"memoryReference\":{{jsonEscape(s: memoryReference)}},\"instructionOffset\":{{instructionOffset}},\"instructionCount\":{{effCount}},\"resolveSymbols\":true}";
		local Map of Any is resp: sendRequest(command: 'disassemble', argsJson: argsJson);
		if { !json:getBool(obj: resp, key: 'success', default: false) } then { return out; }
		local Map of Any is body: json:getObject(obj: resp, key: 'body');
		local Array is arr: json:getArray(obj: body, key: 'instructions');
		times arr:length() { (Int is i)
			local Map of Any is ins: json:getObjectAt(arr: arr, index: i);
			local Map of Any is loc: json:getObject(obj: ins, key: 'location');
			local String is filePath: json:getString(obj: loc, key: 'path', default: json:getString(obj: loc, key: 'name'));
			out:add(item: DapInstruction(
				address: json:getString(obj: ins, key: 'address'),
				instruction: json:getString(obj: ins, key: 'instruction'),
				symbol: json:getString(obj: ins, key: 'symbol'),
				file: filePath,
				line: json:getInt(obj: ins, key: 'line', default: 0)
			));
		}
		return out;
	}

	## Steps over one source line on [threadId].
	Function of Boolean is next(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of Any is resp: sendRequest(command: 'next', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Steps into a call on [threadId].
	Function of Boolean is stepIn(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of Any is resp: sendRequest(command: 'stepIn', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Steps out of the current function on [threadId].
	Function of Boolean is stepOut(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of Any is resp: sendRequest(command: 'stepOut', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Fetches the call stack for [threadId] up to [levels] frames.
	Function of Array of DapFrame is stackTrace(Int is threadId: -1, Int is levels: 64){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Int is lim: if({ levels > 0 }, { levels }, { 64 });
		local Map of Any is resp: sendRequest(command: 'stackTrace', argsJson: "{\"threadId\":{{tid}},\"startFrame\":0,\"levels\":{{lim}}}");
		local Array of DapFrame is frames: Array();
		local Map of Any is body: json:getObject(obj: resp, key: 'body');
		local Array is arr: json:getArray(obj: body, key: 'stackFrames');
		times arr:length() { (Int is i)
			local Map of Any is f: json:getObjectAt(arr: arr, index: i);
			local Map of Any is src: json:getObject(obj: f, key: 'source');
			local String is filePath: json:getString(obj: src, key: 'path', default: json:getString(obj: src, key: 'name'));
			frames:add(item: DapFrame(
				id: json:getInt(obj: f, key: 'id', default: 0),
				name: json:getString(obj: f, key: 'name', default: '<unknown>'),
				file: filePath,
				line: json:getInt(obj: f, key: 'line', default: 0),
				column: json:getInt(obj: f, key: 'column', default: 0),
				pc: json:getString(obj: f, key: 'instructionPointerReference')
			));
		}
		lastTotalFrames: json:getInt(obj: body, key: 'totalFrames', default: frames:length());
		if { launchedProgram != '' && frames:length() > 0 } then {
			DwarfLineReader():resolveColumns(binaryPath: launchedProgram, frames: frames);
		}
		return frames;
	}

	local Function of Int is parseHexAddr(String is raw){
		local Int is idx: raw:indexOf(search: '0x');
		if { idx < 0 } then { return -1; }
		local Int is i: idx + 2;
		local Int is val: 0;
		local Boolean is anyDigit: false;
		while { i < raw:byteLength() } {
			local Int is b: raw:byteAt(index: i, default: 0);
			local Int is d: -1;
			if { b >= 48 && b <= 57 } then { d: b - 48; }
			if { b >= 97 && b <= 102 } then { d: 10 + (b - 97); }
			if { b >= 65 && b <= 70 } then { d: 10 + (b - 65); }
			if { d < 0 } then {
				return if({ anyDigit }, { val }, { -1 });
			}
			anyDigit: true;
			val: (val * 16) + d;
			i: i + 1;
		}
		return if({ anyDigit }, { val }, { -1 });
	}

	local Function of String is extractHexToken(String is raw){
		local Int is idx: raw:indexOf(search: '0x');
		if { idx < 0 } then { return ''; }
		local Int is i: idx + 2;
		while { i < raw:byteLength() } {
			local Int is b: raw:byteAt(index: i, default: 0);
			local Boolean is isHex: (b >= 48 && b <= 57) || (b >= 97 && b <= 102) || (b >= 65 && b <= 70);
			if { !isHex } then {
				return raw:substring(start: idx, end: i);
			}
			i: i + 1;
		}
		return raw:substring(start: idx, end: raw:length());
	}

	local Function of String is extractSignalLine(String is infoProgram){
		local Array of String is lines: infoProgram:split(delimiter: "\n");
		local String is prefix: 'It stopped with signal ';
		local String is found: '';
		local Int is i: 0;
		while { i < lines:length() && found == '' } {
			local String is ln: lines:get(index: i, default: ''):trim();
			if { ln:startsWith(prefix: prefix) } then {
				local String is s: ln:substring(start: prefix:length(), end: ln:length()):trim();
				if { s:endsWith(suffix: '.') } then {
					s: s:substring(start: 0, end: s:length() - 1);
				}
				found: s;
			}
			i: i + 1;
		}
		return found;
	}

	local Function of Boolean is sameFrameSite(DapFrame is a, DapFrame is b){
		return a:name == b:name && a:line == b:line && a:file == b:file;
	}

	local Function of String is formatSimpleSymbol(String is rawName){
		if { rawName == '' } then { return '<unknown>()'; }
		if { rawName:startsWith(prefix: '__anon_') } then {
			return "<closure #{{rawName:substring(start: 7, end: rawName:length())}}>()";
		}
		if { rawName:startsWith(prefix: 'spec_') || rawName:startsWith(prefix: 'pal_') || !rawName:contains(needle: '_') } then {
			return "{{rawName}}()";
		}
		return "{{rawName:replaceAll(search: '__', replacement: ' of '):replaceAll(search: '_', replacement: ':')}}()";
	}

	local Function of String is detectRecursionSummary(Array of DapFrame is frames){
		local Int is n: frames:length();
		local Int is i: 0;
		while { i + 1 < n } {
			local DapFrame is fi: frames:get(index: i);
			local DapFrame is fiNext: frames:get(index: i + 1);
			local Int is j: i + 2;
			while { j + 1 < n } {
				if { sameFrameSite(a: fi, b: frames:get(index: j)) && sameFrameSite(a: fiNext, b: frames:get(index: j + 1)) } then {
					local Int is cycleLen: j - i;
					local Int is k: j + cycleLen;
					if { k + 1 < n && sameFrameSite(a: fi, b: frames:get(index: k)) && sameFrameSite(a: fiNext, b: frames:get(index: k + 1)) } then {
						local String is sym: formatSimpleSymbol(rawName: fi:name);
						return "{{cycleLen}}-frame recursion cycle via {{sym}}";
					}
				}
				j: j + 1;
			}
			i: i + 1;
		}
		return '';
	}

	local Function of String is describeFaultSignal(String is desc, Int is topFrameId, Array of DapFrame is frames){
		local String is addrRaw: evaluate(expr: '(void*)$_siginfo._sifields._sigfault.si_addr', frameId: topFrameId);
		local Int is faultAddr: parseHexAddr(raw: addrRaw);
		local String is addrHex: extractHexToken(raw: addrRaw);
		if { faultAddr == 0 } then {
			return "{{desc}} - null pointer dereference";
		}
		if { faultAddr > 0 && faultAddr < 4096 } then {
			return "{{desc}} - null pointer dereference (field offset +{{faultAddr}})";
		}
		if { faultAddr <= 0 } then { return desc; }
		local String is rspRaw: evaluate(expr: '(void*)$rsp', frameId: topFrameId);
		local Int is rspAddr: parseHexAddr(raw: rspRaw);
		if { rspAddr > 0 } then {
			local Int is diff: if({ faultAddr >= rspAddr }, { faultAddr - rspAddr }, { rspAddr - faultAddr });
			if { diff <= 65536 } then {
				local String is cyc: detectRecursionSummary(frames: frames);
				if { cyc != '' } then {
					return "{{desc}} - stack overflow ({{cyc}})";
				}
				return "{{desc}} - stack overflow (exhausted stack memory)";
			}
		}
		return "{{desc}} - invalid memory access at {{addrHex}}";
	}

	## Builds a human-readable description for a stop event (including signal name, fault classification, and recursion cycle when available).
	Function of String is describeStop(DapStopEvent is ev, Int is topFrameId: -1, Array of DapFrame is frames: Array()){
		local String is desc: ev:description:trim();
		if { ev:reason == 'signal' || ev:reason == 'exception' } then {
			if { desc == '' } then {
				local String is progInfo: evaluateRepl(expr: 'info program', frameId: topFrameId);
				desc: extractSignalLine(infoProgram: progInfo);
			}
			if { desc == '' } then { desc: 'Process received fatal signal'; }
			local Boolean is isSegv: desc:contains(needle: 'SIGSEGV') || desc:contains(needle: 'SIGBUS');
			local Boolean is faultSig: isSegv || desc:contains(needle: 'SIGFPE') || desc:contains(needle: 'SIGILL');
			if { faultSig } then {
				return describeFaultSignal(desc: desc, topFrameId: topFrameId, frames: frames);
			}
			return desc;
		}
		if { desc != '' } then { return desc; }
		return match(when: [
			{ ev:reason == 'breakpoint' }: { 'Hit source breakpoint' },
			{ ev:reason == 'function breakpoint' }: { 'Hit function breakpoint' },
			{ ev:reason == 'entry' }: { 'Stopped at program entry' },
			{ ev:reason == 'step' }: { 'Step completed' },
			{ ev:reason == 'pause' }: { 'Paused by debugger' },
			else: { ev:reason }
		]);
	}

	## Evaluates [expr] in [frameId] and returns the raw adapter result string.
	Function of String is evaluate(String is expr, Int is frameId: 0){
		local String is argsJson: "{\"expression\":{{jsonEscape(s: expr)}},\"frameId\":{{frameId}},\"context\":\"watch\"}";
		local Map of Any is resp: sendRequest(command: 'evaluate', argsJson: argsJson);
		if { !json:getBool(obj: resp, key: 'success', default: false) } then { return ''; }
		local Map of Any is body: json:getObject(obj: resp, key: 'body');
		return json:getString(obj: body, key: 'result');
	}

	## Evaluates a raw debugger command or expression in DAP `repl` context (e.g. `disas`, `x/4gx`).
	Function of String is evaluateRepl(String is expr, Int is frameId: -1){
		local Int is outBefore: lastOutput:length();
		local String is framePart: if({ frameId >= 0 }, { ",\"frameId\":{{frameId}}" }, { '' });
		local String is argsJson: "{\"expression\":{{jsonEscape(s: expr)}}{{framePart}},\"context\":\"repl\"}";
		local Map of Any is resp: sendRequest(command: 'evaluate', argsJson: argsJson);
		local String is emitted: '';
		if { lastOutput:length() > outBefore } then {
			emitted: lastOutput:substring(start: outBefore, end: lastOutput:length());
			lastOutput: lastOutput:substring(start: 0, end: outBefore);
		}
		if { !json:getBool(obj: resp, key: 'success', default: false) } then {
			return if({ emitted != '' }, { emitted }, { lastError });
		}
		local Map of Any is body: json:getObject(obj: resp, key: 'body');
		local String is res: json:getString(obj: body, key: 'result');
		if { emitted != '' && res != '' } then { return "{{emitted}}{{res}}"; }
		return if({ res != '' }, { res }, { emitted });
	}

	## Fetches CPU register values for [frameId] from the adapter's Registers scope.
	Function of Array of DapVariable is registers(Int is frameId){
		local Array of DapVariable is out: Array();
		local Map of Any is scopesResp: sendRequest(command: 'scopes', argsJson: "{\"frameId\":{{frameId}}}");
		local Map of Any is sBody: json:getObject(obj: scopesResp, key: 'body');
		local Array is scopes: json:getArray(obj: sBody, key: 'scopes');
		times scopes:length() { (Int is si)
			local Map of Any is sc: json:getObjectAt(arr: scopes, index: si);
			local String is scName: json:getString(obj: sc, key: 'name');
			local String is hint: json:getString(obj: sc, key: 'presentationHint');
			local Int is ref: json:getInt(obj: sc, key: 'variablesReference', default: 0);
			if { ref > 0 && (hint == 'registers' || scName == 'Registers') } then {
				local Map of Any is vResp: sendRequest(command: 'variables', argsJson: "{\"variablesReference\":{{ref}}}");
				local Map of Any is vBody: json:getObject(obj: vResp, key: 'body');
				local Array is vars: json:getArray(obj: vBody, key: 'variables');
				times vars:length() { (Int is vi)
					local Map of Any is vm: json:getObjectAt(arr: vars, index: vi);
					out:add(item: DapVariable(
						name: json:getString(obj: vm, key: 'name'),
						typeName: json:getString(obj: vm, key: 'type'),
						value: json:getString(obj: vm, key: 'value')
					));
				}
			}
		}
		return out;
	}

	local Function of String is extractSymbolClass(String is evalRes){
		local Int is p1: evalRes:indexOf(search: '<.typename.');
		if { p1 >= 0 } then {
			local String is rest: evalRes:substring(start: p1 + 11, end: evalRes:length());
			local Int is endIdx: rest:indexOf(search: '>');
			if { endIdx > 0 } then { return rest:substring(start: 0, end: endIdx); }
		}
		local Int is p2: evalRes:indexOf(search: '<.vtable.');
		if { p2 >= 0 } then {
			local String is rest: evalRes:substring(start: p2 + 9, end: evalRes:length());
			local Int is endIdx: rest:indexOf(search: '>');
			if { endIdx > 0 } then { return rest:substring(start: 0, end: endIdx); }
		}
		local Int is p3: evalRes:indexOf(search: '<vtable[');
		if { p3 >= 0 } then {
			local String is rest: evalRes:substring(start: p3 + 8, end: evalRes:length());
			local Int is endIdx: rest:indexOf(search: ']');
			if { endIdx > 0 } then { return rest:substring(start: 0, end: endIdx); }
		}
		return '';
	}

	local Function of String is probeRuntimeClass(String is expr, Int is frameId){
		if { expr == '' || frameId < 0 } then { return ''; }
		local String is slot1: evaluate(expr: "((void**)({{expr}}))[1]", frameId: frameId);
		local String is cls: extractSymbolClass(evalRes: slot1);
		if { cls != '' } then { return cls; }
		local String is slot0: evaluate(expr: "((void**)({{expr}}))[0]", frameId: frameId);
		return extractSymbolClass(evalRes: slot0);
	}

	local Function of String is formatSpecExpr(String is expr, String is rawType, String is fallback, Int is frameId){
		if { fallback == 'null' || fallback == '0x0' } then { return 'null'; }
		local String is kind: SpecValueFormatter:shared:specKindForType(typeName: rawType);
		if { kind == '' } then { return fallback; }
		if { kind == 'Function' } then { return '<closure>'; }
		if { kind == 'String' } then {
			local String is strEval: evaluate(expr: "(char*)(((struct SpecBuf*)({{expr}}))->data)", frameId: frameId);
			if { strEval != '' } then {
				local String is s: SpecValueFormatter:shared:extractGdbString(evalResult: strEval);
				if { s:length() > 72 } then {
					return "{{s:substring(start: 0, end: 69)}}...\"";
				}
				return s;
			}
			return fallback;
		}
		if { kind == 'Array' } then {
			local String is lenStr: evaluate(expr: "((struct SpecArray*)({{expr}}))->length", frameId: frameId);
			if { lenStr != '' } then { return "Array[len={{lenStr}}]"; }
			return 'Array';
		}
		if { kind == 'Map' } then {
			local String is lenStr: evaluate(expr: "((struct SpecMap*)({{expr}}))->length", frameId: frameId);
			if { lenStr != '' } then { return "Map{len={{lenStr}}}"; }
			return 'Map';
		}
		return fallback;
	}

	local Function of String is formatSpecVariable(DapVariable is v, Int is frameId){
		return formatSpecExpr(expr: v:name, rawType: v:typeName, fallback: v:value, frameId: frameId);
	}

	## Evaluates `(char*)(<varName>->_type_name)` in [frameId] to retrieve a Spec object's runtime class name, or `''`.
	Function of String is runtimeTypeName(String is varName, Int is frameId){
		if { varName == '' } then { return ''; }
		local String is raw: evaluate(expr: "(char*)({{varName}}->_type_name)", frameId: frameId);
		if { raw == '' || !raw:contains(needle: '"') } then { return ''; }
		local String is quoted: SpecValueFormatter:shared:extractGdbString(evalResult: raw);
		if { quoted:length() >= 2 && quoted:startsWith(prefix: '"') && quoted:endsWith(suffix: '"') } then {
			return quoted:substring(start: 1, end: quoted:length() - 1);
		}
		return '';
	}

	## Expands child fields of a structured DAP variable referenced by [variablesReference],
	## automatically dereferencing a single-level pointer wrapper (`value`), formatting Spec types when
	## [frameId] and [parentExpr] are provided, and hiding internal `_` fields.
	Function of Array of DapVariable is expandVariable(Int is variablesReference, Int is frameId: -1, String is parentExpr: ''){
		local Array of DapVariable is out: Array();
		if { variablesReference <= 0 } then { return out; }
		local Int is ref: variablesReference;
		local Map of Any is vResp: sendRequest(command: 'variables', argsJson: "{\"variablesReference\":{{ref}}}");
		local Map of Any is vBody: json:getObject(obj: vResp, key: 'body');
		local Array is vars: json:getArray(obj: vBody, key: 'variables');
		if { vars:length() == 1 } then {
			local Map of Any is only: json:getObjectAt(arr: vars, index: 0);
			local String is onlyName: json:getString(obj: only, key: 'name');
			local Int is onlyRef: json:getInt(obj: only, key: 'variablesReference', default: 0);
			if { (onlyName == 'value' || onlyName == '*self') && onlyRef > 0 } then {
				vResp: sendRequest(command: 'variables', argsJson: "{\"variablesReference\":{{onlyRef}}}");
				vBody: json:getObject(obj: vResp, key: 'body');
				vars: json:getArray(obj: vBody, key: 'variables');
			}
		}
		times vars:length() { (Int is vi)
			local Map of Any is vm: json:getObjectAt(arr: vars, index: vi);
			local String is vName: json:getString(obj: vm, key: 'name');
			if { !SpecValueFormatter:shared:isInternalSymbol(name: vName) } then {
				local String is rawType: json:getString(obj: vm, key: 'type');
				local String is val: json:getString(obj: vm, key: 'value');
				if { val == '0x0' } then { val: 'null'; }
				if { rawType == '' && frameId >= 0 && parentExpr != '' && val:startsWith(prefix: '0x') } then {
					rawType: evaluateRepl(expr: "whatis ({{parentExpr}})->{{vName}}", frameId: frameId):trim();
				}
				local String is specKind: SpecValueFormatter:shared:specKindForType(typeName: rawType);
				if { frameId >= 0 && parentExpr != '' && specKind != '' } then {
					val: formatSpecExpr(expr: "{{parentExpr}}->{{vName}}", rawType: rawType, fallback: val, frameId: frameId);
				} else {
					if { val:startsWith(prefix: '0x') } then {
						local String is stName: SpecValueFormatter:shared:structNameForType(typeName: rawType);
						if { stName == '' && frameId >= 0 && parentExpr != '' } then {
							stName: probeRuntimeClass(expr: "{{parentExpr}}->{{vName}}", frameId: frameId);
						}
						if { stName != '' } then {
							val: "{{stName:replaceAll(search: '_', replacement: ':')}} at {{val}}";
						}
					}
				}
				out:add(item: DapVariable(
					name: vName,
					typeName: if({ specKind != '' }, { specKind }, { rawType }),
					value: val,
					variablesReference: json:getInt(obj: vm, key: 'variablesReference', default: 0)
				));
			}
		}
		return out;
	}

	local Function of DapVariable is decodeLocalVar(Map of Any is vm, String is vName, Int is frameId){
		local String is rawType: json:getString(obj: vm, key: 'type');
		local String is rawVal: json:getString(obj: vm, key: 'value');
		if { rawVal == '0x0' } then { rawVal: 'null'; }
		if { rawType == '' && rawVal:startsWith(prefix: '0x') } then {
			rawType: evaluateRepl(expr: "whatis {{vName}}", frameId: frameId):trim();
		}
		local String is specKind: SpecValueFormatter:shared:specKindForType(typeName: rawType);
		local DapVariable is dv: (
			name: vName,
			typeName: if({ specKind != '' }, { specKind }, { SpecValueFormatter:shared:structNameForType(typeName: rawType) }),
			value: rawVal,
			variablesReference: if({ specKind != '' }, { 0 }, { json:getInt(obj: vm, key: 'variablesReference', default: 0) })
		);
		local DapVariable is rawForFmt: (name: vName, typeName: rawType, value: dv:value);
		dv:value: formatSpecVariable(v: rawForFmt, frameId: frameId);
		if { dv:value:startsWith(prefix: '0x') && vName != 'self' } then {
			local String is clsLabel: dv:typeName;
			if { clsLabel == '' } then {
				clsLabel: probeRuntimeClass(expr: vName, frameId: frameId);
			}
			if { clsLabel != '' } then {
				dv:value: "{{clsLabel:replaceAll(search: '_', replacement: ':')}} at {{dv:value}}";
				dv:typeName: '';
			}
		}
		return dv;
	}

	## Fetches filtered, Spec-formatted local variables for [frameId].
	Function of Array of DapVariable is locals(Int is frameId){
		local Array of DapVariable is out: Array();
		local Map of Any is scopesResp: sendRequest(command: 'scopes', argsJson: "{\"frameId\":{{frameId}}}");
		local Map of Any is sBody: json:getObject(obj: scopesResp, key: 'body');
		local Array is scopes: json:getArray(obj: sBody, key: 'scopes');
		times scopes:length() { (Int is si)
			local Map of Any is sc: json:getObjectAt(arr: scopes, index: si);
			local String is scName: json:getString(obj: sc, key: 'name');
			local String is hint: json:getString(obj: sc, key: 'presentationHint');
			local Int is ref: json:getInt(obj: sc, key: 'variablesReference', default: 0);
			if { ref > 0 && hint != 'registers' && scName != 'Registers' } then {
				local Map of Any is vResp: sendRequest(command: 'variables', argsJson: "{\"variablesReference\":{{ref}}}");
				local Map of Any is vBody: json:getObject(obj: vResp, key: 'body');
				local Array is vars: json:getArray(obj: vBody, key: 'variables');
				times vars:length() { (Int is vi)
					local Map of Any is vm: json:getObjectAt(arr: vars, index: vi);
					local String is vName: json:getString(obj: vm, key: 'name');
					if { !SpecValueFormatter:shared:isInternalSymbol(name: vName) } then {
						out:add(item: decodeLocalVar(vm: vm, vName: vName, frameId: frameId));
					}
				}
			}
		}
		return out;
	}

	## Disconnects cleanly from the debug adapter and closes the pipe.
	Function is close(){
		if { transport:isAlive() } then {
			sendRequestAsync(command: 'disconnect', argsJson: '{"terminateDebuggee":true}');
		}
		transport:close();
	}
}
