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

	DapTransport is transport: DapTransport();
	Json is json: Json();
	Int is seq: 0;
	Int is lastThreadId: 1;
	String is lastError: '';
	String is lastOutput: '';
	Array of Map of String to Any is eventQueue: Array();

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
		if({ adapterCmd:toLower():contains(needle: 'lldb') }, { return Array(); });
		return Array(['-i', 'dap', '--quiet']);
	}

	## Starts the DAP adapter (defaulting to the host OS adapter) in [cwd].
	Function of Boolean is start(String is gdbPath: '', String is cwd: ''){
		seq: 0;
		lastError: '';
		lastOutput: '';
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
		local String is out: '[';
		times(count: items:length(), worker: local Function(Int is i){
			if({ i > 0 }, { out: "{{out}},"; });
			out: "{{out}}{{jsonEscape(s: items:get(index: i))}}";
		});
		return "{{out}}]";
	}

	local Function is recordEvent(Map of String to Any is msg){
		local String is evName: json:getString(obj: msg, key: 'event', default: '');
		if({ evName == 'output' }, {
			local Map of String to Any is body: json:getObject(obj: msg, key: 'body');
			local String is txt: json:getString(obj: body, key: 'output', default: '');
			if({ txt != '' }, { lastOutput: "{{lastOutput}}{{txt}}"; });
		}, {
			eventQueue:add(item: msg);
		});
	}

	## Sends a DAP request without waiting for its response (used for `launch` before `configurationDone`).
	Function of Int is sendRequestAsync(String is command, String is argsJson: '{}'){
		local Int is reqSeq: nextSeq();
		local String is payload: "{\"seq\":{{reqSeq}},\"type\":\"request\",\"command\":{{jsonEscape(s: command)}},\"arguments\":{{argsJson}}}";
		if({ !transport:sendJson(body: payload) }, {
			lastError: "Failed to write DAP request '{{command}}'";
			return -1;
		});
		return reqSeq;
	}

	## Sends a DAP request and waits up to [timeoutMs] for its matching response, queueing any events.
	Function of Map of String to Any is sendRequest(String is command, String is argsJson: '{}', Int is timeoutMs: 5000){
		local Int is reqSeq: sendRequestAsync(command: command, argsJson: argsJson);
		if({ reqSeq < 0 }, { return Map(); });
		local Map of String to Any is response: Map();
		forever(worker: {
			local Map of String to Any is msg: transport:readMessage(timeoutMs: timeoutMs);
			if({ msg:length() == 0 }, {
				lastError: "Timed out waiting for DAP response to '{{command}}'";
				return false;
			});
			local String is msgType: json:getString(obj: msg, key: 'type', default: '');
			if({ msgType == 'event' }, {
				recordEvent(msg: msg);
				return true;
			});
			if({ msgType == 'response' && json:getInt(obj: msg, key: 'request_seq', default: -1) == reqSeq }, {
				if({ !json:getBool(obj: msg, key: 'success', default: false) }, {
					lastError: json:getString(obj: msg, key: 'message', default: "DAP '{{command}}' failed");
				});
				response: msg;
				return false;
			});
			return true;
		});
		return response;
	}

	## Performs the DAP `initialize` handshake.
	Function of Boolean is initialize(){
		local String is args: '{"adapterID":"gdb","linesStartAt1":true,"columnsStartAt1":true,"pathFormat":"path"}';
		local Map of String to Any is resp: sendRequest(command: 'initialize', argsJson: args);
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
		local String is bps: '[';
		times(count: lines:length(), worker: local Function(Int is i){
			if({ i > 0 }, { bps: "{{bps}},"; });
			bps: "{{bps}}{\"line\":{{lines:get(index: i)}}}";
		});
		bps: "{{bps}}]";
		local String is argsJson: "{\"source\":{\"path\":{{jsonEscape(s: file)}}},\"breakpoints\":{{bps}}}";
		local Map of String to Any is resp: sendRequest(command: 'setBreakpoints', argsJson: argsJson);
		local Array of Int is verified: Array();
		local Map of String to Any is body: json:getObject(obj: resp, key: 'body');
		local Array is arr: json:getArray(obj: body, key: 'breakpoints');
		times(count: arr:length(), worker: local Function(Int is i){
			local Map of String to Any is bp: json:getObjectAt(arr: arr, index: i);
			local Int is bpLine: json:getInt(obj: bp, key: 'line', default: 0);
			if({ json:getBool(obj: bp, key: 'verified', default: false) || json:getInt(obj: bp, key: 'id', default: 0) > 0 }, {
				verified:add(item: if({ bpLine > 0 }, { bpLine }, { lines:get(index: i, default: 0) }));
			});
		});
		return verified;
	}

	## Sends `configurationDone` to start execution of the launched target.
	Function of Boolean is configurationDone(){
		local Map of String to Any is resp: sendRequest(command: 'configurationDone', argsJson: '{}');
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	local Function of DapStopEvent is decodeStopOrExit(Map of String to Any is ev){
		local String is evName: json:getString(obj: ev, key: 'event', default: '');
		local Map of String to Any is body: json:getObject(obj: ev, key: 'body');
		if({ evName == 'stopped' }, {
			local Int is tid: json:getInt(obj: body, key: 'threadId', default: lastThreadId);
			lastThreadId: tid;
			return DapStopEvent(
				stopped: true,
				reason: json:getString(obj: body, key: 'reason', default: 'stopped'),
				threadId: tid,
				description: json:getString(obj: body, key: 'description', default: '')
			);
		});
		if({ evName == 'exited' }, {
			return DapStopEvent(
				exited: true,
				reason: 'exited',
				exitCode: json:getInt(obj: body, key: 'exitCode', default: 0)
			);
		});
		if({ evName == 'terminated' }, {
			return DapStopEvent(exited: true, reason: 'terminated');
		});
		return DapStopEvent();
	}

	## Waits up to [timeoutMs] for the next `stopped`, `exited`, or `terminated` event.
	Function of DapStopEvent is waitForStop(Int is timeoutMs: 8000){
		local DapStopEvent is found: DapStopEvent();
		# Check any already-queued events first
		while({ eventQueue:length() > 0 && !found:stopped && !found:exited }, {
			local Map of String to Any is ev: eventQueue:get(index: 0);
			eventQueue:removeAt(index: 0);
			local DapStopEvent is decoded: decodeStopOrExit(ev: ev);
			if({ decoded:stopped || decoded:exited }, { found: decoded; });
		});
		if({ found:stopped || found:exited }, { return found; });

		forever(worker: {
			local Map of String to Any is msg: transport:readMessage(timeoutMs: timeoutMs);
			if({ msg:length() == 0 }, { return false; });
			local String is msgType: json:getString(obj: msg, key: 'type', default: '');
			if({ msgType == 'event' }, {
				local String is evName: json:getString(obj: msg, key: 'event', default: '');
				if({ evName == 'output' }, {
					recordEvent(msg: msg);
					return true;
				});
				local DapStopEvent is decoded: decodeStopOrExit(ev: msg);
				if({ decoded:stopped || decoded:exited }, {
					found: decoded;
					return false;
				});
			});
			return true;
		});
		return found;
	}

	## Resumes execution of [threadId].
	Function of Boolean is continueExec(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of String to Any is resp: sendRequest(command: 'continue', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Steps over one source line on [threadId].
	Function of Boolean is next(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of String to Any is resp: sendRequest(command: 'next', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Steps into a call on [threadId].
	Function of Boolean is stepIn(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of String to Any is resp: sendRequest(command: 'stepIn', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Steps out of the current function on [threadId].
	Function of Boolean is stepOut(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of String to Any is resp: sendRequest(command: 'stepOut', argsJson: "{\"threadId\":{{tid}}}");
		return json:getBool(obj: resp, key: 'success', default: false);
	}

	## Fetches the call stack for [threadId].
	Function of Array of DapFrame is stackTrace(Int is threadId: -1){
		local Int is tid: if({ threadId > 0 }, { threadId }, { lastThreadId });
		local Map of String to Any is resp: sendRequest(command: 'stackTrace', argsJson: "{\"threadId\":{{tid}},\"startFrame\":0,\"levels\":32}");
		local Array of DapFrame is frames: Array();
		local Map of String to Any is body: json:getObject(obj: resp, key: 'body');
		local Array is arr: json:getArray(obj: body, key: 'stackFrames');
		times(count: arr:length(), worker: local Function(Int is i){
			local Map of String to Any is f: json:getObjectAt(arr: arr, index: i);
			local Map of String to Any is src: json:getObject(obj: f, key: 'source');
			local String is filePath: json:getString(obj: src, key: 'path', default: json:getString(obj: src, key: 'name', default: ''));
			frames:add(item: DapFrame(
				id: json:getInt(obj: f, key: 'id', default: 0),
				name: json:getString(obj: f, key: 'name', default: '<unknown>'),
				file: filePath,
				line: json:getInt(obj: f, key: 'line', default: 0),
				column: json:getInt(obj: f, key: 'column', default: 0)
			));
		});
		return frames;
	}

	## Evaluates [expr] in [frameId] and returns the raw adapter result string.
	Function of String is evaluate(String is expr, Int is frameId: 0){
		local String is argsJson: "{\"expression\":{{jsonEscape(s: expr)}},\"frameId\":{{frameId}},\"context\":\"watch\"}";
		local Map of String to Any is resp: sendRequest(command: 'evaluate', argsJson: argsJson);
		if({ !json:getBool(obj: resp, key: 'success', default: false) }, { return ''; });
		local Map of String to Any is body: json:getObject(obj: resp, key: 'body');
		return json:getString(obj: body, key: 'result', default: '');
	}

	local Function of String is formatSpecVariable(DapVariable is v, Int is frameId){
		local String is kind: SpecValueFormatter:shared:specKindForType(typeName: v:typeName);
		if({ kind == '' }, { return v:value; });
		if({ kind == 'Function' }, { return '<closure>'; });
		if({ kind == 'String' }, {
			local String is strEval: evaluate(expr: "(char*)(((SpecBuf*){{v:name}})->data)", frameId: frameId);
			if({ strEval != '' }, { return SpecValueFormatter:shared:extractGdbString(evalResult: strEval); });
			return v:value;
		});
		if({ kind == 'Array' }, {
			local String is lenStr: evaluate(expr: "((SpecArray*){{v:name}})->length", frameId: frameId);
			if({ lenStr != '' }, { return "Array[len={{lenStr}}]"; });
			return 'Array';
		});
		if({ kind == 'Map' }, {
			local String is lenStr: evaluate(expr: "((SpecMap*){{v:name}})->length", frameId: frameId);
			if({ lenStr != '' }, { return "Map{len={{lenStr}}}"; });
			return 'Map';
		});
		return v:value;
	}

	## Fetches filtered, Spec-formatted local variables for [frameId].
	Function of Array of DapVariable is locals(Int is frameId){
		local Array of DapVariable is out: Array();
		local Map of String to Any is scopesResp: sendRequest(command: 'scopes', argsJson: "{\"frameId\":{{frameId}}}");
		local Map of String to Any is sBody: json:getObject(obj: scopesResp, key: 'body');
		local Array is scopes: json:getArray(obj: sBody, key: 'scopes');
		times(count: scopes:length(), worker: local Function(Int is si){
			local Map of String to Any is sc: json:getObjectAt(arr: scopes, index: si);
			local String is scName: json:getString(obj: sc, key: 'name', default: '');
			local String is hint: json:getString(obj: sc, key: 'presentationHint', default: '');
			local Int is ref: json:getInt(obj: sc, key: 'variablesReference', default: 0);
			if({ ref > 0 && hint != 'registers' && scName != 'Registers' }, {
				local Map of String to Any is vResp: sendRequest(command: 'variables', argsJson: "{\"variablesReference\":{{ref}}}");
				local Map of String to Any is vBody: json:getObject(obj: vResp, key: 'body');
				local Array is vars: json:getArray(obj: vBody, key: 'variables');
				times(count: vars:length(), worker: local Function(Int is vi){
					local Map of String to Any is vm: json:getObjectAt(arr: vars, index: vi);
					local String is vName: json:getString(obj: vm, key: 'name', default: '');
					if({ !SpecValueFormatter:shared:isInternalSymbol(name: vName) }, {
						local String is rawType: json:getString(obj: vm, key: 'type', default: '');
						local String is specKind: SpecValueFormatter:shared:specKindForType(typeName: rawType);
						local DapVariable is dv: DapVariable(
							name: vName,
							typeName: if({ specKind != '' }, { specKind }, { rawType }),
							value: json:getString(obj: vm, key: 'value', default: ''),
							variablesReference: if({ specKind != '' }, { 0 }, { json:getInt(obj: vm, key: 'variablesReference', default: 0) })
						);
						local DapVariable is rawForFmt: DapVariable(name: vName, typeName: rawType, value: dv:value);
						dv:value: formatSpecVariable(v: rawForFmt, frameId: frameId);
						out:add(item: dv);
					});
				});
			});
		});
		return out;
	}

	## Disconnects cleanly from the debug adapter and closes the pipe.
	Function is close(){
		if({ transport:isAlive() }, {
			sendRequestAsync(command: 'disconnect', argsJson: '{"terminateDebuggee":true}');
		});
		transport:close();
	}
}
