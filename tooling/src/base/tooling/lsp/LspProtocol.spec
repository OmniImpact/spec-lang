#! Package base:tooling:lsp
#! JSON-RPC 2.0 `Content-Length` stdio transport and LSP JSON formatting helpers.
##
## Example:
## ```spec
## local LspProtocol is proto: LspProtocol();
## local String is body: proto:readMessage();
## proto:sendResponse(reqId: 1, result: [:]);
## ```

Class is LspProtocol{
	replace [String] is namespace: ['base', 'tooling', 'lsp'];

	merge [[String]] is using: [
		['base', 'data', [JsonBool, JsonNumber]],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['base', 'sys', as Uri()]
	];

	## Reads one `Content-Length`-framed JSON-RPC payload from stdin, or `''` on EOF.
	Function of String is readMessage(){
		local Int is contentLength: -1;
		local Boolean is eof: false;
		forever(worker: {
			local Boolean is gotLine: false;
			local String is line: '';
			Input:readLine(onLine: local Function(String is t){
				gotLine: true;
				line: t;
			});
			if({ !gotLine }, {
				eof: true;
				return false;
			});
			local String is trimmed: line:trim();
			if({ trimmed == '' }, { return false; });
			local Int is colonIdx: trimmed:indexOf(search: ':');
			if({ colonIdx > 0 }, {
				local String is hName: trimmed:substring(start: 0, end: colonIdx):toLower();
				if({ hName == 'content-length' }, {
					contentLength: trimmed:substring(start: colonIdx + 1, end: trimmed:length()):trim():parseInt(default: -1);
				});
			});
			return true;
		});
		if({ eof || contentLength <= 0 }, { return ''; });
		return Input:readBytes(count: contentLength);
	}

	## Writes a raw JSON-RPC [body] framed with its `Content-Length` header to stdout.
	Function is sendRawMessage(String is body){
		Output:consOut(text: "Content-Length: {{body:byteLength()}}\r\n\r\n{{body}}");
	}

	## Serializes [msg] to JSON and sends it over stdout.
	Function is sendMessage(Map of String to Any is msg){
		sendRawMessage(body: Json:stringify(value: msg));
	}

	## Sends a JSON-RPC success response for [reqId] carrying [result].
	Function is sendResponse(Any is reqId, Any is result){
		local Map of String to Any is resp: [:];
		resp['jsonrpc']: '2.0';
		resp['id']: reqId;
		resp['result']: result;
		sendMessage(msg: resp);
	}

	## Sends a JSON-RPC error response for [reqId] with [code] and [message].
	Function is sendError(Any is reqId, Int is code, String is message){
		local Map of String to Any is errObj: [:];
		errObj['code']: jInt(n: code);
		errObj['message']: message;
		local Map of String to Any is resp: [:];
		resp['jsonrpc']: '2.0';
		resp['id']: reqId;
		resp['error']: errObj;
		sendMessage(msg: resp);
	}

	## Sends a JSON-RPC notification [method] with pre-encoded [paramsJson].
	Function is sendNotificationRaw(String is method, String is paramsJson){
		sendRawMessage(body: "{\"jsonrpc\":\"2.0\",\"method\":{{Json:stringify(value: method)}},\"params\":{{paramsJson}}}");
	}

	## Wraps integer [n] as a [JsonNumber].
	Function of JsonNumber is jInt(Int is n){
		return JsonNumber(rawText: n as String, isFloating: false);
	}

	## Wraps boolean [b] as a [JsonBool].
	Function of JsonBool is jBool(Boolean is b){
		return JsonBool(value: b);
	}

	## Formats a 1-based ([line1Based], [col1Based], [length]) span as an LSP 0-based Range JSON object.
	Function of String is makeRangeJson(Int is line1Based, Int is col1Based, Int is length){
		local Int is l0: if({ line1Based > 0 }, { line1Based - 1 }, { 0 });
		local Int is c0: if({ col1Based > 0 }, { col1Based - 1 }, { 0 });
		local Int is endC: if({ length > 0 }, { c0 + length }, { c0 + 1 });
		return "{\"start\":{\"line\":{{l0}},\"character\":{{c0}}},\"end\":{\"line\":{{l0}},\"character\":{{endC}}}}";
	}

	## Formats a single LSP Diagnostic JSON object.
	Function of String is makeDiagnosticJson(Int is line, Int is col, Int is length, String is message, Int is severity){
		return "{\"range\":{{makeRangeJson(line1Based: line, col1Based: col, length: length)}},\"severity\":{{severity}},\"source\":\"speclsp\",\"message\":{{Json:stringify(value: message)}}}";
	}

	## Formats a single LSP CompletionItem JSON object.
	Function of String is makeCompletionItemJson(String is label, Int is kind, String is detail){
		local String is detailPart: if({ detail != '' }, { ",\"detail\":{{Json:stringify(value: detail)}}" }, { '' });
		return "{\"label\":{{Json:stringify(value: label)}},\"kind\":{{kind}}{{detailPart}}}";
	}

	## Publishes an array of encoded LSP diagnostics for [uri].
	Function is publishDiagnostics(String is uri, Array of String is diags){
		sendNotificationRaw(
			method: 'textDocument/publishDiagnostics',
			paramsJson: "{\"uri\":{{Json:stringify(value: uri)}},\"diagnostics\":[{{diags:join(separator: ',')}}]}"
		);
	}

	## Converts a `file://` [uri] to a local filesystem path.
	Function of String is uriToPath(String is uri){
		if({ uri:startsWith(prefix: 'file://') }, { return Uri:parse(text: uri):toFilePath(); });
		return uri;
	}

	## Converts a local [filePath] to a `file://` URI string.
	Function of String is pathToUri(String is filePath){
		return Uri:fromFilePath(filePath: filePath):toString();
	}
}
