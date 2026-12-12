#! Package specserv:server
#! Compiles, caches, and executes `.spec` pages implementing `base:net:SpecServePage`.

Class is SpecPageRunner{
	replace [String] is namespace: ['specserv', 'server'];

	merge [[String]] is using: [
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Process(), as Time(), as Uri()]]
	];

	Int is statusCode: 200;
	String is contentType: 'text/html; charset=utf-8';
	Map of String is headers: Map();
	String is body: '';
	Boolean is ok: false;
	String is errorMessage: '';

	Function of String is sanitizeKey(String is path){
		local String is out: '';
		local Int is n: path:length();
		times n { (Int is i)
			local String is ch: path:charAt(index: i, default: '');
			if { (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') } then {
				out: out . ch;
			} else {
				out: "{{out}}_";
			}
		}
		return out;
	}

	## Extracts the class name declared with `Class of SpecServePage is <Name>`.
	Function of String is extractPageClass(String is src){
		local Int is idx: src:indexOf(search: 'Class of SpecServePage is ', default: -1);
		if { idx < 0 } then {
			idx: src:indexOf(search: 'Class of base:net:SpecServePage is ', default: -1);
			if { idx < 0 } then { return ''; }
			idx: idx + 35;
		} else {
			idx: idx + 26;
		}
		local String is rest: src:substring(start: idx, end: src:length()):trim();
		local Array of String is nameParts: Array();
		local Int is i: 0;
		while { i < rest:length() } {
			local String is ch: rest:charAt(index: i, default: '');
			if { ch == '{' || ch == ' ' || ch == "\t" || ch == "\n" || ch == "\r" } then {
				return nameParts:join(separator: '');
			}
			nameParts:add(item: ch);
			i++;
		}
		return nameParts:join(separator: '');
	}

	## Extracts the namespace segments from `replace [String] is namespace: [...]`.
	Function of [String] is extractNamespace(String is src){
		local [String] is out: [];
		local Int is idx: src:indexOf(search: 'namespace:', default: -1);
		if { idx < 0 } then { return out; }
		local Int is ob: src:indexOfFrom(search: '[', from: idx, default: -1);
		local Int is cb: src:indexOfFrom(search: ']', from: idx, default: -1);
		if { ob < 0 || cb <= ob } then { return out; }
		local String is inner: src:substring(start: ob + 1, end: cb);
		local Array of String is parts: inner:split(delimiter: ',');
		times parts:length() { (Int is i)
			local String is p: parts:get(index: i, default: ''):trim();
			if { (p:startsWith(prefix: '\'') && p:endsWith(suffix: '\'')) || (p:startsWith(prefix: '"') && p:endsWith(suffix: '"')) } then {
				if { p:length() >= 2 } then {
					out:push(item: p:substring(start: 1, end: p:length() - 1));
				}
			}
		}
		return out;
	}

	Function of String is findSpecCompiler(){
		local String is envBin: getEnv(key: 'SPEC_BIN', default: '');
		if { envBin != '' && fileExists(path: envBin) } then { return envBin; }
		local String is exeDirPath: exeDir();
		if { exeDirPath != '' && fileExists(path: "{{exeDirPath}}/spec.exe") } then {
			return "{{exeDirPath}}/spec.exe";
		}
		if { exeDirPath != '' && fileExists(path: "{{exeDirPath}}/spec") } then {
			return "{{exeDirPath}}/spec";
		}
		if { fileExists(path: 'bin/spec.exe') } then { return 'bin/spec.exe'; }
		if { fileExists(path: 'bin/spec') } then { return 'bin/spec'; }
		return 'spec';
	}

	Function of String is findStdlibDir(){
		if { dirList(path: 'stdlib/src'):length() > 0 } then { return 'stdlib/src'; }
		local String is exeDirPath: exeDir();
		if { exeDirPath != '' && dirList(path: "{{exeDirPath}}/../stdlib/src"):length() > 0 } then {
			return "{{exeDirPath}}/../stdlib/src";
		}
		if { dirList(path: 'spec'):length() > 0 } then { return 'spec'; }
		if { exeDirPath != '' && dirList(path: "{{exeDirPath}}/../spec"):length() > 0 } then {
			return "{{exeDirPath}}/../spec";
		}
		return 'stdlib/src';
	}

	Function of String is shellQuote(String is s){
		local String is escaped: s:replaceAll(search: '\'', replacement: '\'\\\'\'');
		return "'{{escaped}}'";
	}

	Function of String is parentDir(String is path){
		local Int is lastSlash: -1;
		times path:length() { (Int is i)
			if { path:charAt(index: i, default: '') == '/' } then {
				lastSlash: i;
			}
		}
		if { lastSlash > 0 } then { return path:substring(start: 0, end: lastSlash); }
		return '';
	}

	Function of String is serializeStrMap(Map of String is m){
		local Array of String is outParts: Array(['{']);
		local Array of String is ks: m:keys();
		times ks:length() { (Int is i)
			if { i > 0 } then { outParts:add(item: ','); }
			local String is k: ks:get(index: i, default: '');
			local String is v: m:getString(key: k);
			outParts:add(item: "\"{{escapeString(str: k)}}\":\"{{escapeString(str: v)}}\"");
		}
		outParts:add(item: '}');
		return outParts:join(separator: '');
	}

	local Function of String is buildRunnerSource(String is usingEntry, String is clsName){
		return "#! Package specserv:runner\n"
			. "Class is SpecServRunner{\n"
			. "\treplace [String] is namespace: ['specserv', 'runner'];\n"
			. "\tmerge [[String]] is using: [\n"
			. "\t\t['base', 'core', SpecError],\n"
			. "\t\t['base', 'data', as Json()],\n"
			. "\t\t['base', 'net', SpecServePage],\n"
			. "\t\t['base', 'struct', [Array, Map]],\n"
			. "\t\t['base', 'sys', [as File(), as Process()]],\n"
			. "\t\t" . usingEntry . "\n"
			. "\t];\n"
			. "\treplace Function is init(Map of String is args){\n"
			. "\t\tlocal String is reqPath: args:getString(key: 'req');\n"
			. "\t\tlocal String is respPath: args:getString(key: 'resp');\n"
			. "\t\tif({ reqPath == '' }, { reqPath: getEnv(key: 'SPECSERV_REQ', default: ''); });\n"
			. "\t\tif({ respPath == '' }, { respPath: getEnv(key: 'SPECSERV_RESP', default: ''); });\n"
			. "\t\tlocal Map of String is gArgs: Map();\n"
			. "\t\tlocal Map of String is pArgs: Map();\n"
			. "\t\tif({ reqPath != '' && fileExists(path: reqPath) }, {\n"
			. "\t\t\tlocal String is reqTxt: fileReadResult(path: reqPath):unwrapOr(default: '');\n"
			. "\t\t\tlocal Map of Any is root: parseObjectText(text: reqTxt);\n"
			. "\t\t\tif({ root:has(key: 'get') }, {\n"
			. "\t\t\t\tlocal Map of Any is gm: root:get(key: 'get', default: Map()) as Map;\n"
			. "\t\t\t\tlocal Array of String is gks: gm:keys();\n"
			. "\t\t\t\ttimes(count: gks:length(), worker: local Function(Int is i){\n"
			. "\t\t\t\t\tlocal String is k: gks:get(index: i, default: '');\n"
			. "\t\t\t\t\tgArgs:set(key: k, value: getString(obj: gm, key: k));\n"
			. "\t\t\t\t});\n"
			. "\t\t\t});\n"
			. "\t\t\tif({ root:has(key: 'post') }, {\n"
			. "\t\t\t\tlocal Map of Any is pm: root:get(key: 'post', default: Map()) as Map;\n"
			. "\t\t\t\tlocal Array of String is pks: pm:keys();\n"
			. "\t\t\t\ttimes(count: pks:length(), worker: local Function(Int is i){\n"
			. "\t\t\t\t\tlocal String is k: pks:get(index: i, default: '');\n"
			. "\t\t\t\t\tpArgs:set(key: k, value: getString(obj: pm, key: k));\n"
			. "\t\t\t\t});\n"
			. "\t\t\t});\n"
			. "\t\t});\n"
			. "\t\tlocal " . clsName . " is page: " . clsName . "(getArgs: gArgs, postArgs: pArgs);\n"
			. "\t\tlocal String is hdrJson: '{';\n"
			. "\t\tlocal Map of String is ph: page:headers();\n"
			. "\t\tlocal Array of String is hks: ph:keys();\n"
			. "\t\ttimes(count: hks:length(), worker: local Function(Int is i){\n"
			. "\t\t\tif({ i > 0 }, { hdrJson: hdrJson . ','; });\n"
			. "\t\t\tlocal String is k: hks:get(index: i, default: '');\n"
			. "\t\t\thdrJson: hdrJson . '\"' . escapeString(str: k) . '\":\"' . escapeString(str: ph:getString(key: k)) . '\"';\n"
			. "\t\t});\n"
			. "\t\thdrJson: hdrJson . '}';\n"
			. "\t\tlocal String is outJson: '{\"status\":' . (page:statusCode() as String)\n"
			. "\t\t\t. ',\"contentType\":\"' . escapeString(str: page:contentType()) . '\"'\n"
			. "\t\t\t. ',\"headers\":' . hdrJson\n"
			. "\t\t\t. ',\"body\":\"' . escapeString(str: page:body()) . '\"}';\n"
			. "\t\tif({ respPath != '' }, {\n"
			. "\t\t\tfileWriteResult(path: respPath, content: outJson):isOk();\n"
			. "\t\t});\n"
			. "\t}\n"
			. "}\n";
	}

	Function of SpecPageRunner is runPage(String is specPath, String is docRoot, Map of String is getArgs, Map of String is postArgs){
		local SpecPageRunner is res: ();
		local String is src: fileReadResult(path: specPath):unwrapOr(default: '');
		local String is clsName: extractPageClass(src: src);
		if { clsName == '' } then {
			res:statusCode: 403;
			res:errorMessage: 'Spec file does not implement SpecServePage';
			return res;
		}

		local [String] is ns: extractNamespace(src: src);
		local Array of String is usingParts: Array(['[']);
		local Array of String is nsParts: Array();
		times ns:length() { (Int is ni)
			local String is seg: ns:get(index: ni);
			usingParts:add(item: "'{{seg}}', ");
			nsParts:add(item: "/{{seg}}");
		}
		usingParts:add(item: "{{clsName}}]");
		local String is usingEntry: usingParts:join(separator: '');
		local String is nsRelDir: nsParts:join(separator: '');

		local String is cacheDir: "{{Uri:systemTempDir()}}/specserv_cache";
		local String is nsDir: cacheDir . nsRelDir;
		makeDirAll(path: nsDir);
		local String is key: sanitizeKey(path: specPath);
		local String is binExt: if({ osName() == 'windows' }, { '.exe' }, { '.bin' });
		local String is binPath: "{{cacheDir}}/{{key}}{{binExt}}";
		local String is metaPath: "{{cacheDir}}/{{key}}.meta";
		local String is expectedMeta: "{{specPath}}:{{src:length()}}";
		local String is existingMeta: fileReadResult(path: metaPath):unwrapOr(default: '');

		if { existingMeta != expectedMeta || !fileExists(path: binPath) } then {
			local String is stagedPagePath: "{{nsDir}}/{{clsName}}.spec";
			fileWriteResult(path: stagedPagePath, content: src):isOk();
			local String is runnerPath: "{{cacheDir}}/{{key}}_runner.spec";
			local String is runnerSrc: buildRunnerSource(usingEntry: usingEntry, clsName: clsName);
			fileWriteResult(path: runnerPath, content: runnerSrc):isOk();
			local String is compiler: findSpecCompiler();
			local String is stdlib: findStdlibDir();
			local String is pDir: parentDir(path: specPath);
			local String is pageDir: if({ pDir != '' }, { pDir }, { docRoot });
			local Int is code: execute(
				command: compiler,
				args: Array(['--quiet', '-i', runnerPath, '-s', cacheDir, '-s', docRoot, '-s', pageDir, '-s', stdlib, '-o', binPath])
			);
			if { code != 0 } then {
				res:statusCode: 500;
				res:errorMessage: "Failed to compile SpecServePage: {{specPath}}";
				return res;
			}
			fileWriteResult(path: metaPath, content: expectedMeta):isOk();
		}

		local String is seq: monotonicNs() as String;
		local String is reqPath: "{{cacheDir}}/req_{{seq}}.json";
		local String is respPath: "{{cacheDir}}/resp_{{seq}}.json";

		local String is reqJson: "{\"get\":{{serializeStrMap(m: getArgs)}},\"post\":{{serializeStrMap(m: postArgs)}}}";
		fileWriteResult(path: reqPath, content: reqJson):isOk();

		local Int is runCode: -1;
		if { osName() == 'windows' } then {
			local String is winRoot: docRoot:replaceAll(search: '"', replacement: '');
			local String is winBin: binPath:replaceAll(search: '/', replacement: '\\'):replaceAll(search: '"', replacement: '');
			local String is winReq: reqPath:replaceAll(search: '"', replacement: '');
			local String is winResp: respPath:replaceAll(search: '"', replacement: '');
			local String is winCmd: "set SPECSERV_ROOT={{winRoot}}&& {{winBin}} --req={{winReq}} --resp={{winResp}}";
			runCode: execute(command: 'cmd.exe', args: Array(['/c', winCmd]));
		} else {
			local String is shCmd: "SPECSERV_ROOT={{shellQuote(s: docRoot)}} SPECSERV_REQ={{shellQuote(s: reqPath)}} SPECSERV_RESP={{shellQuote(s: respPath)}} {{shellQuote(s: binPath)}}";
			runCode: execute(command: 'sh', args: Array(['-c', shCmd]));
		}
		fileRemove(path: reqPath);

		if { runCode != 0 || !fileExists(path: respPath) } then {
			if { fileExists(path: respPath) } then {
				fileRemove(path: respPath);
			}
			res:statusCode: 500;
			res:errorMessage: 'Error executing SpecServePage';
			return res;
		}

		local String is respTxt: fileReadResult(path: respPath):unwrapOr(default: '');
		fileRemove(path: respPath);

		local Map of Any is ro: parseObjectText(text: respTxt);
		if { !ro:has(key: 'status') } then {
			res:statusCode: 500;
			res:errorMessage: 'Invalid response from SpecServePage';
			return res;
		}
		res:statusCode: getInt(obj: ro, key: 'status', default: 200);
		res:contentType: getString(obj: ro, key: 'contentType', default: 'text/html; charset=utf-8');
		res:body: getString(obj: ro, key: 'body');
		if { ro:has(key: 'headers') } then {
			local Map of Any is hm: ro:get(key: 'headers', default: Map()) as Map;
			local Array of String is hks: hm:keys();
			times hks:length() { (Int is i)
				local String is k: hks:get(index: i, default: '');
				res:headers:set(key: k, value: getString(obj: hm, key: k));
			}
		}
		res:ok: true;
		return res;
	}
}
