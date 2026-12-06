#! Package base:tooling:lsp
#! JSON-RPC 2.0 LSP server dispatcher wiring [LspProtocol] to [SpecLanguageService].
##
## Example:
## ```spec
## SpecLspServer():runStdio();
## ```

Class is SpecLspServer{
	replace [String] is namespace: ['base', 'tooling', 'lsp'];

	merge [[String]] is using: [
		['base', 'data', JsonNull],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Input()],
		['base', 'sys', as Process()],
		['base', 'tooling', 'lsp', [LspProtocol, SpecLanguageService]]
	];

	LspProtocol is proto: LspProtocol();
	SpecLanguageService is service: SpecLanguageService();
	Boolean is shutdownRequested: false;

	local Function is handleInitialize(Any is reqId, Map of String to Any is params){
		local String is rootUri: Json:getString(obj: params, key: 'rootUri', default: '');
		if({ rootUri != '' }, {
			service:workspaceRoot: proto:uriToPath(uri: rootUri);
		}, {
			local String is rootPath: Json:getString(obj: params, key: 'rootPath', default: '');
			if({ rootPath != '' }, { service:workspaceRoot: rootPath; });
		});

		local Map of String to Any is syncOpts: [:];
		syncOpts['openClose']: proto:jBool(b: true);
		syncOpts['change']: proto:jInt(n: 1);
		syncOpts['save']: proto:jBool(b: true);

		local Map of String to Any is compOpts: [:];
		compOpts['triggerCharacters']: Array([':']);

		local Map of String to Any is caps: [:];
		caps['textDocumentSync']: syncOpts;
		caps['hoverProvider']: proto:jBool(b: true);
		caps['definitionProvider']: proto:jBool(b: true);
		caps['completionProvider']: compOpts;

		local Map of String to Any is info: [:];
		info['name']: 'speclsp';
		info['version']: '0.1.0';

		local Map of String to Any is result: [:];
		result['capabilities']: caps;
		result['serverInfo']: info;
		proto:sendResponse(reqId: reqId, result: result);
	}

	## Dispatches a single decoded JSON-RPC request/notification [req].
	Function is handleRequest(Map of String to Any is req){
		local String is method: Json:getString(obj: req, key: 'method', default: '');
		local Boolean is hasId: req:has(key: 'id');
		local Any is reqId: if({ hasId }, { req['id'] }, { JsonNull() });
		local Map of String to Any is params: Json:getObject(obj: req, key: 'params');

		match(on: method, when: [
			'initialize': { handleInitialize(reqId: reqId, params: params); },
			'initialized': {},
			'shutdown': {
				shutdownRequested: true;
				proto:sendResponse(reqId: reqId, result: JsonNull());
			},
			'exit': { Process:exit(status: if({ shutdownRequested }, { 0 }, { 1 })); },
			'textDocument/didOpen': {
				local Map of String to Any is td: Json:getObject(obj: params, key: 'textDocument');
				local String is uri: Json:getString(obj: td, key: 'uri', default: '');
				local String is text: Json:getString(obj: td, key: 'text', default: '');
				proto:publishDiagnostics(uri: uri, diags: service:openDocument(uri: uri, text: text));
			},
			'textDocument/didChange': {
				local Map of String to Any is td: Json:getObject(obj: params, key: 'textDocument');
				local String is uri: Json:getString(obj: td, key: 'uri', default: '');
				local Array is changes: Json:getArray(obj: params, key: 'contentChanges');
				if({ changes:length() > 0 }, {
					local Map of String to Any is ch: Json:getObjectAt(arr: changes, index: changes:length() - 1);
					local String is text: Json:getString(obj: ch, key: 'text', default: '');
					proto:publishDiagnostics(uri: uri, diags: service:updateDocument(uri: uri, text: text));
				});
			},
			'textDocument/didSave': {
				local Map of String to Any is td: Json:getObject(obj: params, key: 'textDocument');
				local String is uri: Json:getString(obj: td, key: 'uri', default: '');
				proto:publishDiagnostics(uri: uri, diags: service:saveDocument(uri: uri));
			},
			'textDocument/didClose': {
				local Map of String to Any is td: Json:getObject(obj: params, key: 'textDocument');
				local String is uri: Json:getString(obj: td, key: 'uri', default: '');
				service:closeDocument(uri: uri);
				proto:publishDiagnostics(uri: uri, diags: Array());
			},
			'textDocument/hover': {
				local Map of String to Any is td: Json:getObject(obj: params, key: 'textDocument');
				local Map of String to Any is pos: Json:getObject(obj: params, key: 'position');
				local String is md: service:hoverAt(
					uri: Json:getString(obj: td, key: 'uri', default: ''),
					line0: Json:getInt(obj: pos, key: 'line', default: 0),
					char0: Json:getInt(obj: pos, key: 'character', default: 0)
				);
				if({ md == '' }, {
					proto:sendResponse(reqId: reqId, result: JsonNull());
				}, {
					local Map of String to Any is contents: [:];
					contents['kind']: 'markdown';
					contents['value']: md;
					local Map of String to Any is res: [:];
					res['contents']: contents;
					proto:sendResponse(reqId: reqId, result: res);
				});
			},
			'textDocument/definition': {
				local Map of String to Any is td: Json:getObject(obj: params, key: 'textDocument');
				local Map of String to Any is pos: Json:getObject(obj: params, key: 'position');
				local String is locJson: service:definitionJsonAt(
					uri: Json:getString(obj: td, key: 'uri', default: ''),
					line0: Json:getInt(obj: pos, key: 'line', default: 0),
					char0: Json:getInt(obj: pos, key: 'character', default: 0)
				);
				if({ locJson == '' }, {
					proto:sendResponse(reqId: reqId, result: JsonNull());
				}, {
					proto:sendRawMessage(body: "{\"jsonrpc\":\"2.0\",\"id\":{{Json:stringify(value: reqId)}},\"result\":{{locJson}}}");
				});
			},
			'textDocument/completion': {
				local Map of String to Any is td: Json:getObject(obj: params, key: 'textDocument');
				local Map of String to Any is pos: Json:getObject(obj: params, key: 'position');
				local Array of String is items: service:completionsAt(
					uri: Json:getString(obj: td, key: 'uri', default: ''),
					line0: Json:getInt(obj: pos, key: 'line', default: 0),
					char0: Json:getInt(obj: pos, key: 'character', default: 0)
				);
				proto:sendRawMessage(body: "{\"jsonrpc\":\"2.0\",\"id\":{{Json:stringify(value: reqId)}},\"result\":[{{items:join(separator: ',')}}]}");
			},
			else: {
				if({ hasId }, {
					proto:sendError(reqId: reqId, code: -32601, message: "Method not found: {{method}}");
				});
			}
		]);
	}

	## Runs the blocking JSON-RPC 2.0 stdin/stdout server loop until EOF or `exit`.
	Function is runStdio(){
		Input:setBinaryMode();
		forever(worker: {
			local String is payload: proto:readMessage();
			if({ payload == '' }, { return false; });
			local Any is parsed: Json:parse(text: payload);
			handleRequest(req: parsed);
			return true;
		});
	}
}
