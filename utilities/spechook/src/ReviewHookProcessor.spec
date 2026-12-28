#! Package spechook
#! Stateful processor for Antigravity two-tier Spec code review hooks.

## Processes Antigravity lifecycle hook JSON payloads and tracks edited `.spec`
## files per conversation so Tier 1 (`flash_lite`) and Tier 2 (`flash`) review
## nudges fire cleanly without looping.
Class is ReviewHookProcessor{
	replace [String] is namespace: ['spechook'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [JsonBool, JsonError]],
		['base', 'data', as Json()],
		['base', 'struct', [List, Map]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Introspection()],
		['spechook', [HookDiagnostic, HookEvent, SpecFileAnalyzer]]
	];

	## Directory storing per-conversation hook state files.
	String is stateDir: '/tmp/spec-review-hooks';

	## Processes one hook JSON payload from stdin and returns the JSON response.
	Function of String is process(String is payloadJson){
		if { payloadJson == '' } then {
			return '{}';
		}
		local Result[Map of Any, JsonError] is parsed: Json:parseMapResult(text: payloadJson);
		if { !parsed:isOk() } then {
			return '{}';
		}
		local Map of Any is emptyMap: Map();
		local Map of Any is root: parsed:unwrapOr(default: emptyMap);
		local HookEvent is ev: parseEvent(name: Json:getString(obj: root, key: 'hookEventName'));
		local String is convId: sanitizeId(raw: Json:getString(obj: root, key: 'conversationId', default: 'default'));

		return match ev when [
			HookEvent:POST_TOOL_USE: { handlePostToolUse(root: root, convId: convId) },
			HookEvent:POST_INVOCATION: { handlePostInvocation(convId: convId) },
			HookEvent:STOP: { handleStop(root: root, convId: convId) },
			else: { '{}' }
		];
	}

	local Function of HookEvent is parseEvent(String is name){
		return match name when [
			'PostToolUse': { HookEvent:POST_TOOL_USE },
			'PostInvocation': { HookEvent:POST_INVOCATION },
			'Stop': { HookEvent:STOP },
			else: { HookEvent:UNKNOWN }
		];
	}

	local Function of String is sanitizeId(String is raw){
		if { raw == '' } then { return 'default'; }
		local [Byte] is out: [];
		times raw:length() { (Int is i)
			local Int is ch: raw:charCodeAt(index: i);
			local Boolean is alphaNum: (ch >= 48 && ch <= 57) || (ch >= 65 && ch <= 90) || (ch >= 97 && ch <= 122);
			if { alphaNum || ch == 45 || ch == 95 } then {
				out:appendString(value: raw:substring(start: i, end: i + 1));
			}
		}
		if { out:isEmpty() } then { return 'default'; }
		return out:toString();
	}

	local Function of String is idiomPath(String is convId){
		return "{{stateDir}}/{{convId}}.idiom";
	}

	local Function of String is turnPath(String is convId){
		return "{{stateDir}}/{{convId}}.turn";
	}

	local Function of String is checkpointPath(String is convId){
		return "{{stateDir}}/{{convId}}.checkpoint";
	}

	local Function is recordSpecFile(String is convId, String is specPath){
		Dir:makeDirAll(path: stateDir);
		appendUniqueLine(path: idiomPath(convId: convId), line: specPath);
		appendUniqueLine(path: turnPath(convId: convId), line: specPath);
		File:fileRemove(path: checkpointPath(convId: convId));
	}

	local Function is appendUniqueLine(String is path, String is line){
		local [String] is existing: readLines(path: path);
		local Boolean is found: false;
		each existing { (String is item)
			if { item == line } then { found: true; }
		}
		if { !found } then {
			File:fileAppend(path: path, content: "{{line}}\n");
		}
	}

	local Function of [String] is readLines(String is path){
		local [String] is out: [];
		if { !File:fileExists(path: path) } then { return out; }
		local String is raw: File:fileRead(path: path);
		if { raw == '' } then { return out; }
		local Int is start: 0;
		local Int is len: raw:length();
		times len { (Int is i)
			if { raw:charCodeAt(index: i) == 10 } then {
				if { i > start } then {
					out:push(item: raw:substring(start: start, end: i));
				}
				start: i + 1;
			}
		}
		if { start < len } then {
			out:push(item: raw:substring(start: start, end: len));
		}
		return out;
	}

	local Function of String is joinComma([String] is items){
		local [Byte] is out: [];
		local Boolean is first: true;
		each items { (String is item)
			if { !first } then { out:appendString(value: ', '); }
			out:appendString(value: item);
			first: false;
		}
		return out:toString();
	}

	local Function of String is extractSpecFilePath(Map of Any is args){
		local String is p: Json:getString(obj: args, key: 'Path');
		if { p == '' } then { p: Json:getString(obj: args, key: 'TargetFile'); }
		if { p == '' } then { p: Json:getString(obj: args, key: 'path'); }
		if { p == '' } then { p: Json:getString(obj: args, key: 'file_path'); }
		if { p:endsWith(suffix: '.spec') } then { return p; }
		return '';
	}

	local Function of Boolean is hasToolError(Map of Any is root){
		if { !root:has(key: 'error') } then { return false; }
		local Any is val: root:get(key: 'error', default: '');
		if { Json:isNull(value: val) } then { return false; }
		local String is t: Introspection:typeIdentity(obj: val);
		if { t == 'String' } then { return Json:toStr(val: val) != ''; }
		if { t == 'base:data:JsonBool' || t == 'JsonBool' } then {
			local JsonBool is b: val as JsonBool;
			return b:value();
		}
		return true;
	}

	local Function of String is handlePostToolUse(Map of Any is root, String is convId){
		if { hasToolError(root: root) } then {
			return '{}';
		}
		local Map of Any is toolCall: Json:getObject(obj: root, key: 'toolCall');
		local String is toolName: Json:getString(obj: toolCall, key: 'name');
		local Map of Any is args: Json:getObject(obj: toolCall, key: 'args');

		if { toolName == 'invoke_subagent' || toolName == 'send_message' } then {
			local String is typeName: Json:getString(obj: args, key: 'TypeName');
			local String is role: Json:getString(obj: args, key: 'Role');
			local String is msg: Json:getString(obj: args, key: 'Message');
			if { typeName == 'spec-idiom-reviewer' || role == 'Spec Idiom Reviewer' || msg:contains(needle: 'spec-idiom-reviewer') } then {
				File:fileRemove(path: idiomPath(convId: convId));
			}
			if { typeName == 'spec-checkpoint-reviewer' || role == 'Spec Checkpoint Reviewer' || msg:contains(needle: 'spec-checkpoint-reviewer') } then {
				File:fileRemove(path: turnPath(convId: convId));
				Dir:makeDirAll(path: stateDir);
				File:fileWrite(path: checkpointPath(convId: convId), content: 'done');
			}
			return '{}';
		}

		local String is specPath: extractSpecFilePath(args: args);
		if { specPath != '' } then {
			recordSpecFile(convId: convId, specPath: specPath);
		}
		return '{}';
	}

	local Function of String is buildDiagnosticBlock([String] is files){
		local SpecFileAnalyzer is analyzer: ();
		local [HookDiagnostic] is diags: analyzer:analyze(paths: files);
		if { diags:isEmpty() } then {
			return ' In-process speclint + AST checks: CLEAN (0 issues).';
		}
		local String is summary: analyzer:formatSummary(diagnostics: diags);
		return "\nIn-process speclint + AST findings ({{diags:length()}}):\n{{summary}}";
	}

	local Function of String is handlePostInvocation(String is convId){
		local String is p: idiomPath(convId: convId);
		local [String] is files: readLines(path: p);
		if { files:isEmpty() } then {
			return '{}';
		}
		File:fileRemove(path: p);
		local String is joined: joinComma(items: files);
		local String is diagBlock: buildDiagnosticBlock(files: files);
		local [Byte] is msgBuf: [];
		msgBuf:appendString(value: "[spec-arch-review] Spec files were edited ({{joined}}). ");
		msgBuf:appendString(value: 'Activate the spec-arch-review skill and run the Tier 1 flash_lite reviewer ');
		msgBuf:appendString(value: '(spec-idiom-reviewer) on these files for CIMV architecture, stdlib widget reuse, ');
		msgBuf:appendString(value: 'and Spec idioms. Skip only if you just applied a trivial fix from this reviewer ');
		msgBuf:appendString(value: 'and are moving directly to Tier 2.');
		msgBuf:appendString(value: diagBlock);
		local String is esc: Json:escapeString(str: msgBuf:toString());
		return "{\"injectSteps\":[{\"systemMessage\":{\"systemMessage\":\"{{esc}}\"}}]}";
	}

	local Function of String is handleStop(Map of Any is root, String is convId){
		local String is reason: Json:getString(obj: root, key: 'terminationReason');
		if { reason != 'NO_TOOL_CALL' || Json:getBool(obj: root, key: 'continuationActive') } then {
			return '{}';
		}
		local String is ckpt: checkpointPath(convId: convId);
		if { File:fileExists(path: ckpt) } then {
			return '{}';
		}
		local String is p: turnPath(convId: convId);
		local [String] is files: readLines(path: p);
		if { files:isEmpty() } then {
			return '{}';
		}
		File:fileRemove(path: p);
		Dir:makeDirAll(path: stateDir);
		File:fileWrite(path: ckpt, content: 'done');
		local String is joined: joinComma(items: files);
		local String is diagBlock: buildDiagnosticBlock(files: files);
		local [Byte] is msgBuf: [];
		msgBuf:appendString(value: '[spec-arch-review] Before finishing, run the Tier 2 flash checkpoint reviewer ');
		msgBuf:appendString(value: "(spec-checkpoint-reviewer) from the spec-arch-review skill on ({{joined}}) ");
		msgBuf:appendString(value: 'to verify architecture, idioms, speclint cleanliness, resource/memory leaks, ');
		msgBuf:appendString(value: 'and edge-case bugs.');
		msgBuf:appendString(value: diagBlock);
		local String is esc: Json:escapeString(str: msgBuf:toString());
		return "{\"decision\":\"continue\",\"reason\":\"{{esc}}\"}";
	}
}
