#! Package base:tooling:debug
#! Pure-Spec Debug Adapter Protocol (DAP) client driving `gdb -i dap` directly with zero Python.

Class is DapClient{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	merge [[String]] is using: [
		['base', 'sys', as Process()],
		['base', 'struct', [Array, Map]],
		['base', 'data', Json],
		['base', 'tooling', 'debug', [DapFrame, DapStopEvent, DapTransport, DapVariable, SpecValueFormatter]]
	];

	DapTransport is transport: ();
	Json is json: ();
	Int is seq: 0;
	Int is lastThreadId: 1;
	String is lastOutput: '';
	local String is lastError: '';
	Array of Map of Any is eventQueue: Array();

	## Returns the default native DAP adapter binary for the host OS (`gdb` on Linux, `lldb-dap` on macOS/Windows).
	Function of String is defaultAdapterCommand(){
		local String is os: Process:osName();
		return match(when: [
			{ os == 'macos' }: { 'lldb-dap' },
			{ os == 'windows' }: { 'lldb-dap' },
			else: { 'gdb' }
		]);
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
	Function of Map of Any is sendRequest(String is command, String is argsJson: '{}', Int is timeoutMs: 5000){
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
		local String is stopFlag: if({ stopAtEntry }, { 'true' }, { 'false' });
		local String is cwdPart: if({ cwd != '' }, { ",\"cwd\":{{jsonEscape(s: cwd)}}" }, { '' });
		local String is argsJson: "{\"program\":{{jsonEscape(s: program)}},\"args\":{{buildStringArrayJson(items: args)}},\"stopAtBeginningOfMainSubprogram\":{{stopFlag}}{{cwdPart}}}";
		return sendRequestAsync(command: 'launch', argsJson: argsJson) > 0;
	}

	## Sets line breakpoints in [file] for [lines], returning verified line numbers.
	Function of Array of Int is setBreakpoints(String is file, Array of Int is lines){
		local Array of String is bpParts: Array();
		times lines:length() { (Int is i)
			bpParts:add(item: "{\"line\":{{lines:get(index: i)}}}");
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

	## Sets function/symbol breakpoints by [names], returning verified names.
	Function of Array of String is setFunctionBreakpoints(Array of String is names){
		local Array of String is bpParts: Array();
		times names:length() { (Int is i)
			bpParts:add(item: "{\"name\":{{jsonEscape(s: names:get(index: i))}}}");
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
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	local Function of DapStopEvent is decodeStopOrExit(Map of Any is ev){
		local String is evName: json:getString(obj: ev, key: 'event');
		local Map of Any is body: json:getObject(obj: ev, key: 'body');
		if { evName == 'stopped' } then {
			local Int is tid: json:getInt(obj: body, key: 'threadId', default: lastThreadId);
			lastThreadId: tid;
			return DapStopEvent(
				stopped: true,
				reason: json:getString(obj: body, key: 'reason', default: 'stopped'),
				threadId: tid,
				description: json:getString(obj: body, key: 'description')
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

	## Waits up to [timeoutMs] for the next `stopped`, `exited`, or `terminated` event.
	Function of DapStopEvent is waitForStop(Int is timeoutMs: 8000){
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

	## Fetches the call stack for [threadId].
	Function of Array of DapFrame is stackTrace(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of Any is resp: sendRequest(command: 'stackTrace', argsJson: "{\"threadId\":{{tid}},\"startFrame\":0,\"levels\":32}");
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
				column: json:getInt(obj: f, key: 'column', default: 0)
			));
		}
		return frames;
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

	local Function of String is formatSpecVariable(DapVariable is v, Int is frameId){
		local String is kind: SpecValueFormatter:shared:specKindForType(typeName: v:typeName);
		if { kind == '' } then { return v:value; }
		if { kind == 'Function' } then { return '<closure>'; }
		if { kind == 'String' } then {
			local String is strEval: evaluate(expr: "(char*)(((SpecBuf*){{v:name}})->data)", frameId: frameId);
			if { strEval != '' } then { return SpecValueFormatter:shared:extractGdbString(evalResult: strEval); }
			return v:value;
		}
		if { kind == 'Array' } then {
			local String is lenStr: evaluate(expr: "((SpecArray*){{v:name}})->length", frameId: frameId);
			if { lenStr != '' } then { return "Array[len={{lenStr}}]"; }
			return 'Array';
		}
		if { kind == 'Map' } then {
			local String is lenStr: evaluate(expr: "((SpecMap*){{v:name}})->length", frameId: frameId);
			if { lenStr != '' } then { return "Map{len={{lenStr}}}"; }
			return 'Map';
		}
		return v:value;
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
						local String is rawType: json:getString(obj: vm, key: 'type');
						local String is specKind: SpecValueFormatter:shared:specKindForType(typeName: rawType);
						local DapVariable is dv: (
							name: vName,
							typeName: if({ specKind != '' }, { specKind }, { rawType }),
							value: json:getString(obj: vm, key: 'value'),
							variablesReference: if({ specKind != '' }, { 0 }, { json:getInt(obj: vm, key: 'variablesReference', default: 0) })
						);
						local DapVariable is rawForFmt: (name: vName, typeName: rawType, value: dv:value);
						dv:value: formatSpecVariable(v: rawForFmt, frameId: frameId);
						out:add(item: dv);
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
