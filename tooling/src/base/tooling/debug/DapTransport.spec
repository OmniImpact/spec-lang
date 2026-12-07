#! Package base:tooling:debug
#! DAP (`Content-Length: N\r\n\r\n<JSON>`) framing transport over [base:sys:ProcessPipe].

Class is DapTransport{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'sys', ProcessPipe],
		['base', 'sys', as Process()],
		['base', 'sys', as Time()],
		['base', 'struct', [Array, Map]],
		['base', 'data', Json]
	];

	ProcessPipe is pipe: ProcessPipe();
	Json is json: Json();
	String is rxBuf: '';

	## Spawns the DAP adapter process [command] with [args] in [cwd].
	Function of Boolean is start(String is command, Array of String is args, String is cwd: ''){
		rxBuf: '';
		return pipe:spawn(command: command, args: args, cwd: cwd);
	}

	## Sends a single DAP JSON payload framed with `Content-Length`.
	Function of Boolean is sendJson(String is body){
		local String is frame: "Content-Length: {{body:byteLength()}}\r\n\r\n{{body}}";
		local Int is written: pipe:write(text: frame);
		return written == frame:byteLength();
	}

	## Drains any non-blocking stdout bytes into [rxBuf].
	Function is pump(){
		local Array of String is chunks: Array([rxBuf]);
		forever(worker: {
			local String is ch: pipe:readChunk(maxBytes: 8192);
			if({ ch == '' }, { return false; });
			chunks:add(item: ch);
			return true;
		});
		if({ chunks:length() > 1 }, {
			rxBuf: chunks:join(separator: '');
		});
	}

	## Attempts to extract one complete DAP JSON message from [rxBuf], or returns an empty [Map].
	Function of Map of String to Any is tryPopMessage(){
		local Int is sep: rxBuf:indexOf(search: "\r\n\r\n");
		if({ sep < 0 }, { return Map(); });
		local String is headerBlock: rxBuf:substring(start: 0, end: sep);
		local Int is contentLen: parseContentLength(headerBlock: headerBlock);
		local Int is bodyStart: sep + 4;
		if({ contentLen <= 0 }, {
			rxBuf: rxBuf:substring(start: bodyStart, end: rxBuf:byteLength());
			return Map();
		});
		if({ rxBuf:byteLength() < bodyStart + contentLen }, { return Map(); });
		local String is body: rxBuf:substring(start: bodyStart, end: bodyStart + contentLen);
		rxBuf: rxBuf:substring(start: bodyStart + contentLen, end: rxBuf:byteLength());
		return match(on: json:parseMapResult(text: body), when: [
			Result:Ok: local Function(Map of String to Any is m){ m },
			Result:Err: local Function(Any is _e){ Map() }
		]);
	}

	local Function of Int is parseContentLength(String is headerBlock){
		local Array of String is lines: headerBlock:split(delimiter: "\r\n");
		local Int is found: -1;
		times(count: lines:length(), worker: local Function(Int is i){
			local String is ln: lines:get(index: i);
			local String is low: ln:toLower();
			if({ low:startsWith(prefix: 'content-length:') }, {
				local String is valStr: ln:substring(start: 15, end: ln:length()):trim();
				found: valStr:parseInt(default: -1);
			});
		});
		return found;
	}

	## Waits up to [timeoutMs] milliseconds for the next complete DAP JSON message.
	Function of Map of String to Any is readMessage(Int is timeoutMs: 5000){
		local Int is startMs: Time:monotonicMs();
		local Map of String to Any is result: Map();
		forever(worker: {
			pump();
			local Map of String to Any is msg: tryPopMessage();
			if({ msg:length() > 0 }, {
				result: msg;
				return false;
			});
			if({ !pipe:isAlive() }, { return false; });
			if({ Time:monotonicMs() - startMs >= timeoutMs }, { return false; });
			Process:sleep(milliseconds: 5);
			return true;
		});
		return result;
	}

	## Returns `true` while the adapter process is alive.
	Function of Boolean is isAlive(){
		return pipe:isAlive();
	}

	## Closes the underlying [ProcessPipe] and terminates the adapter.
	Function is close(){
		pipe:close();
		rxBuf: '';
	}
}
