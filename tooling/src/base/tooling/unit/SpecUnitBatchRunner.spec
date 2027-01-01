#! Package base:tooling:unit
#! Reusable non-CLI discovery and execution library for running SpecUnit test suites,
#! negative compile-must-fail fixtures, and `run-fail` cases from IDE/GUI hosts.

Class is SpecUnitBatchRunner{
	replace [String] is namespace: ['base', 'tooling', 'unit'];

	merge [[String]] is using: [
		['base', 'data', Json],
		['base', 'sys', [ProcessPipe, SpinLock]],
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Path()],
		['base', 'sys', as Uri()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'struct', [Array, Map]],
		['base', 'tooling', 'unit', [SpecUnitBatchListener, SpecUnitCaseResult, SpecUnitProtocol, SpecUnitReadyRun, SpecUnitSuiteOutcome, SpecUnitSuiteWork]]
	];

	local String is timeoutTool: '';
	local Boolean is timeoutProbed: false;

	local Function is ensureTimeoutTool(){
		if { timeoutProbed } then { return; }
		timeoutProbed: true;
		if { Process:osName() == 'windows' } then {
			timeoutTool: '';
			return;
		}
		if { Process:execute(command: 'sh', args: Array(['-c', 'command -v timeout >/dev/null 2>&1'])) == 0 } then {
			timeoutTool: 'timeout';
			return;
		}
		if { Process:execute(command: 'sh', args: Array(['-c', 'command -v gtimeout >/dev/null 2>&1'])) == 0 } then {
			timeoutTool: 'gtimeout';
			return;
		}
		timeoutTool: '';
	}

	local Function of String is withTimeout(String is cmd, Int is timeoutSec){
		ensureTimeoutTool();
		if { timeoutTool == '' } then { return cmd; }
		return "{{timeoutTool}} --kill-after=5 {{timeoutSec}}s {{cmd}}";
	}

	local Function of String is resolveItemPath(String is root, String is relOrAbs){
		if { relOrAbs:startsWith(prefix: '/') || (relOrAbs:length() >= 2 && relOrAbs:substring(start: 1, end: 2) == ':') } then {
			return relOrAbs;
		}
		if { root == '.' || root == '' } then { return relOrAbs; }
		if { root:endsWith(suffix: '/') } then { return "{{root}}{{relOrAbs}}"; }
		return "{{root}}/{{relOrAbs}}";
	}

	local Function of String is fileStem(String is path){
		local Array of String is parts: path:split(delimiter: '/');
		local String is base: if({ parts:length() > 0 }, { parts:get(index: parts:length() - 1) }, { path });
		local Int is dot: base:indexOf(search: '.');
		return if({ dot > 0 }, { base:substring(start: 0, end: dot) }, { base });
	}

	local Function of String is workPath(String is suffix, Int is idx, String is stem){
		return "{{Uri:systemTempDir()}}/specrun_ui_{{Process:getPid()}}_{{idx}}_{{stem}}{{suffix}}";
	}

	local Function is safeRemove(String is path){
		if { path == '' || !File:fileExists(path: path) } then { return; }
		fileRemove(path: path);
	}

	## Resolves the `spec` compiler binary path for [root].
	Function of String is resolveSpecBin(String is root){
		local String is localBin: "{{root}}/bin/spec";
		if { File:fileExists(path: localBin) } then { return localBin; }
		local String is siblingBin: "{{Dir:exeDir()}}/spec";
		if { File:fileExists(path: siblingBin) } then { return Path:normalize(path: siblingBin); }
		local String is parentBin: "{{root}}/../bin/spec";
		if { File:fileExists(path: parentBin) } then { return Path:normalize(path: parentBin); }
		return 'spec';
	}

	local Function is addFirstExisting(Array of String is dirs, Array of String is candidates, String is marker){
		local Int is i: 0;
		while { i < candidates:length() } {
			local String is cand: Path:normalize(path: candidates:get(index: i));
			if { File:fileExists(path: "{{cand}}/{{marker}}") } then {
				dirs:add(item: cand);
				return;
			}
			i: i + 1;
		}
	}

	## Resolves the standard Spec and SpecUnit source directories for [root].
	Function of Array of String is resolveSourceDirs(String is root){
		local Array of String is dirs: Array();
		local String is exeParent: Path:normalize(path: "{{Dir:exeDir()}}/..");
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/compiler/src", "{{exeParent}}/compiler/src"]), marker: 'base/compiler/driver/Driver.spec');
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/plugins/specobj/src", "{{exeParent}}/plugins/specobj/src"]), marker: 'base/plugin/specobj/SpecObjPlugin.spec');
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/plugins/specstruct/src", "{{exeParent}}/plugins/specstruct/src"]), marker: 'base/plugin/specstruct/SpecStructPlugin.spec');
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/plugins/specllvm/src", "{{exeParent}}/plugins/specllvm/src"]), marker: 'base/plugin/specllvm/SpecLlvmPlugin.spec');
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/plugins/specnative/src", "{{exeParent}}/plugins/specnative/src"]), marker: 'base/plugin/specnative/SpecNativePlugin.spec');
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/stdlib/src", "{{exeParent}}/stdlib/src"]), marker: 'base/core/Any.spec');
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/tooling/src", "{{exeParent}}/tooling/src"]), marker: 'base/tooling/build/BuildManifest.spec');
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/utilities/specunit/src", "{{root}}/../utilities/specunit/src", "{{exeParent}}/utilities/specunit/src"]), marker: 'SpecUnitTest.spec');
		addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/utilities/specbuild/src", "{{root}}/../utilities/specbuild/src", "{{exeParent}}/utilities/specbuild/src"]), marker: 'SpecBuild.spec');
		return dirs;
	}

	local Function of String is buildSourceDirFlags(Array of String is dirs){
		local String is flags: '';
		local Int is i: 0;
		while { i < dirs:length() } {
			local String is d: dirs:get(index: i);
			if { d != '' } then {
				flags: "{{flags}} -s \"{{d}}\"";
			}
			i: i + 1;
		}
		return flags;
	}

	local Function of String is joinSourceDirsEnv(Array of String is dirs){
		local String is sep: if(check: { Process:osName() == 'windows' }, then: { ';' }, else: { ':' });
		return dirs:join(separator: sep);
	}

	local Function of String is unescapeReportField(String is s){
		local String is out: '';
		local Int is i: 0;
		local Int is n: s:length();
		while { i < n } {
			local String is ch: s:substring(start: i, end: i + 1);
			if { ch == '\\' && i + 1 < n } then {
				local String is nxt: s:substring(start: i + 1, end: i + 2);
				if { nxt == 'n' } then { out: out . "\n"; i: i + 2; } else {
					if { nxt == 'r' } then { out: out . "\r"; i: i + 2; } else {
						if { nxt == 't' } then { out: out . "\t"; i: i + 2; } else {
							if { nxt == '\\' } then { out: out . '\\'; i: i + 2; } else {
								out: out . ch;
								i: i + 1;
							}
						}
					}
				}
			} else {
				out: out . ch;
				i: i + 1;
			}
		}
		return out;
	}

	Function of Array of SpecUnitCaseResult is parseStructuredReport(String is reportText, SpecUnitSuiteOutcome is outcome){
		local Array of SpecUnitCaseResult is cases: Array();
		local Int is tp: 0;
		local Int is tf: 0;
		local String is casePrefix: "{{SpecUnitProtocol:RECORD_CASE}}\t";
		local Array of String is lines: reportText:split(delimiter: "\n");
		local Int is li: 0;
		while { li < lines:length() } {
			local String is rawLine: lines:get(index: li);
			local String is ln: if({ rawLine:endsWith(suffix: "\r") }, { rawLine:substring(start: 0, end: rawLine:length() - 1) }, { rawLine });
			if { ln:startsWith(prefix: casePrefix) } then {
				local Array of String is cols: ln:split(delimiter: "\t");
				if { cols:length() >= 5 } then {
					local Boolean is ok: cols:get(index: 1) == SpecUnitProtocol:FLAG_PASS;
					local String is cName: unescapeReportField(s: cols:get(index: 3));
					local String is cMsg: unescapeReportField(s: cols:get(index: 4)):trim();
					if { ok } then { tp: tp + 1; } else { tf: tf + 1; }
					cases:add(item: SpecUnitCaseResult(name: cName, passed: ok, output: cMsg));
				}
			}
			li: li + 1;
		}
		outcome:testsPassed: tp;
		outcome:testsFailed: tf;
		return cases;
	}

	local Function of String is firstLine(String is text){
		local Int is idx: text:indexOf(search: "\n");
		local String is line0: if({ idx >= 0 }, { text:substring(start: 0, end: idx) }, { text });
		return line0:trim();
	}

	local Function of Boolean is allPresent(String is text, [String] is expect){
		local Boolean is ok: true;
		each expect { (String is needle)
			if { !text:contains(needle: needle) } then { ok: false; }
		}
		return ok;
	}

	local Function of Int is estimateTestCount(String is content){
		local Int is count: 0;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is t: segRaw:trim();
			if { t:startsWith(prefix: 'Function is test') && t:contains(needle: '(') } then {
				count: count + 1;
			}
		});
		return if({ count > 0 }, { count }, { 1 });
	}

	local Function is enqueueNegativeSuite(Array of SpecUnitSuiteWork is out, String is relPath, String is content, Int is prio){
		local String is curCase: '';
		local [String] is curExpect: [];
		local String is curSrc: '';
		local Int is casePrefixLen: SpecUnitProtocol:DIRECTIVE_CASE:length();
		local Int is expectPrefixLen: SpecUnitProtocol:DIRECTIVE_EXPECT:length();
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is seg: if({ segRaw:endsWith(suffix: "\r") }, { segRaw:substring(start: 0, end: segRaw:length() - 1) }, { segRaw });
			if { seg:startsWith(prefix: SpecUnitProtocol:DIRECTIVE_CASE) } then {
				if { curCase != '' } then {
					out:add(item: SpecUnitSuiteWork(
						path: "{{relPath}}#{{curCase}}",
						kind: SpecUnitProtocol:KIND_NEGATIVE_CASE,
						expect: curExpect,
						inlineSource: curSrc,
						expectedTests: 1,
						priorityPosition: prio
					));
				}
				curCase: seg:substring(start: casePrefixLen, end: seg:length()):trim();
				curExpect: [];
				curSrc: '';
			} else {
				if { curCase != '' } then {
					if { seg:startsWith(prefix: SpecUnitProtocol:DIRECTIVE_EXPECT) } then {
						curExpect:push(item: seg:substring(start: expectPrefixLen, end: seg:length()));
					} else {
						curSrc: "{{curSrc}}{{seg}}\n";
					}
				}
			}
		});
		if { curCase != '' } then {
			out:add(item: SpecUnitSuiteWork(
				path: "{{relPath}}#{{curCase}}",
				kind: SpecUnitProtocol:KIND_NEGATIVE_CASE,
				expect: curExpect,
				inlineSource: curSrc,
				expectedTests: 1,
				priorityPosition: prio
			));
		}
	}

	local Function of Boolean is isSuiteClassSource(String is content){
		local Boolean is found: false;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			if { found } then { return; }
			local String is trimmed: segRaw:trim();
			if { trimmed:startsWith(prefix: 'Class of ') && trimmed:contains(needle: 'SpecUnitTest') } then {
				found: true;
			}
		});
		return found;
	}

	local Function is enqueueFile(Array of SpecUnitSuiteWork is out, String is root, String is relPath){
		local String is absPath: resolveItemPath(root: root, relOrAbs: relPath);
		local String is content: fileRead(path: absPath, default: '');
		if { content == '' || !isSuiteClassSource(content: content) } then { return; }
		local Int is prio: 0;
		local Int is prioLen: SpecUnitProtocol:DIRECTIVE_PRIORITY:length();
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is seg: if({ segRaw:endsWith(suffix: "\r") }, { segRaw:substring(start: 0, end: segRaw:length() - 1) }, { segRaw });
			if { seg:startsWith(prefix: SpecUnitProtocol:DIRECTIVE_PRIORITY) } then {
				prio: seg:substring(start: prioLen, end: seg:length()):trim():parseInt(default: 0);
			}
		});
		local Int is estTests: estimateTestCount(content: content);
		out:add(item: SpecUnitSuiteWork(
			path: relPath,
			kind: SpecUnitProtocol:KIND_SUITE,
			expect: [],
			inlineSource: '',
			expectedTests: estTests,
			priorityPosition: prio
		));
	}

	local Function is enqueueTree(Array of SpecUnitSuiteWork is out, String is root, String is absDir, String is relDir){
		Dir:dirList(path: absDir):each(action: local Function(String is name){
			if { name:startsWith(prefix: '.') } then { return; }
			local String is childAbs: "{{absDir}}/{{name}}";
			local String is childRel: "{{relDir}}{{name}}";
			local Array of String is children: Dir:dirList(path: childAbs);
			if { children:length() > 0 } then {
				enqueueTree(out: out, root: root, absDir: childAbs, relDir: "{{childRel}}/");
			} else {
				if { name:endsWith(suffix: '.spec') } then {
					enqueueFile(out: out, root: root, relPath: childRel);
				}
			}
		});
	}

	## Discovers runnable SpecUnit work items across comma-separated [dirsRaw] under [root].
	Function of Array of SpecUnitSuiteWork is discover(String is root, String is dirsRaw){
		local Array of SpecUnitSuiteWork is out: Array();
		dirsRaw:split(delimiter: ','):each(action: local Function(String is raw){
			local String is d: raw:trim();
			if { d == '' } then { return; }
			local String is absDir: resolveItemPath(root: root, relOrAbs: d);
			if { Dir:dirList(path: absDir):length() > 0 } then {
				local String is prefix: if({ d:endsWith(suffix: '/') }, { d }, { "{{d}}/" });
				enqueueTree(out: out, root: root, absDir: absDir, relDir: prefix);
			} else {
				if { d:endsWith(suffix: '.spec') } then {
					enqueueFile(out: out, root: root, relPath: d);
				}
			}
		});
		# Stable insertion sort by priorityPosition ascending
		local Int is n: out:length();
		range 1 n { (Int is i)
			local SpecUnitSuiteWork is keyItem: out:get(index: i);
			local Int is keyPrio: keyItem:priorityPosition;
			local Int is j: i - 1;
			while { j >= 0 && out:get(index: j):priorityPosition > keyPrio } {
				out:set(index: j + 1, item: out:get(index: j));
				j: j - 1;
			}
			out:set(index: j + 1, item: keyItem);
		}
		return out;
	}

	## Discovers runnable SpecUnit suites in the standard test directories under [root].
	Function of Array of SpecUnitSuiteWork is discoverDefaultDirs(String is root){
		local Array of String is candDirs: Array();
		local Array of String is defaults: SpecUnitProtocol:defaultTestDirs();
		local Int is di: 0;
		while { di < defaults:length() } {
			local String is sub: defaults:get(index: di);
			local String is fullSub: "{{root}}/{{sub}}";
			if { Dir:dirList(path: fullSub):length() > 0 } then {
				candDirs:add(item: sub);
			}
			di: di + 1;
		}
		local String is dirsArg: if({ candDirs:length() > 0 }, { candDirs:join(separator: ',') }, { '.' });
		return discover(root: root, dirsRaw: dirsArg);
	}

	## Compiles one [SpecUnitSuiteWork] item. Negative items and compile failures finish immediately (`hasOutcome: true`);
	## runnable items return a [SpecUnitReadyRun] with `binPath` ready for [executeStep].
	local Function of Int is compileWithJsonProgress(
		String is specBin,
		Array of String is effectiveDirs,
		String is src,
		String is bin,
		String is root,
		Int is idx,
		SpecUnitBatchListener is listener,
		String is compileOut
	){
		local Array of String is args: Array(['--output-format', 'json', '--threads', '1', '--plugin', 'specobj', '--plugin', 'specstruct']);
		times effectiveDirs:length() { (Int is di)
			args:add(item: '-s');
			args:add(item: effectiveDirs:get(index: di));
		}
		args:add(item: '-i');
		args:add(item: src);
		args:add(item: '-o');
		args:add(item: bin);

		local ProcessPipe is pipe: ();
		if { !pipe:spawn(command: specBin, args: args, cwd: root) } then {
			return -1;
		}
		local Json is j: ();
		local String is outBuf: '';
		local String is errBuf: '';
		local Int is stageN: 1;
		local Int is stageTotal: 6;
		local Float is maxFrac: 0.02;
		listener:onCompileProgress(idx: idx, fraction: 0.02, label: 'loading packages');

		while { pipe:isAlive() } {
			if { listener:isCancelled() } then {
				pipe:write(text: "{\"cmd\":\"cancel\"}\n");
				pipe:close();
				return SpecUnitProtocol:EXIT_TIMEOUT_TERM;
			}
			local String is oc: pipe:readChunk(maxBytes: 8192);
			local String is ec: pipe:readErrChunk(maxBytes: 4096);
			if { ec != '' } then { errBuf: "{{errBuf}}{{ec}}"; }
			if { oc != '' } then {
				outBuf: "{{outBuf}}{{oc}}";
				local Int is nl: outBuf:indexOf(search: "\n");
				while { nl >= 0 } {
					local String is ln: outBuf:substring(start: 0, end: nl):trim();
					outBuf: outBuf:substring(start: nl + 1, end: outBuf:length());
					if { ln:startsWith(prefix: '{') } then {
						local Array of Int is stRef: Array([stageN, stageTotal]);
						local Array of Float is fracRef: Array([maxFrac]);
						local String is diagOut: handleCompileJsonLine(
							j: j, ln: ln, idx: idx, stRef: stRef, fracRef: fracRef, listener: listener
						);
						stageN: stRef:get(index: 0, default: stageN);
						stageTotal: stRef:get(index: 1, default: stageTotal);
						maxFrac: fracRef:get(index: 0, default: maxFrac);
						if { diagOut != '' } then { errBuf: "{{errBuf}}{{diagOut}}\n"; }
					}
					nl: outBuf:indexOf(search: "\n");
				}
			}
			if { oc == '' && ec == '' } then { Process:sleep(milliseconds: 10); }
		}
		local String is remE: pipe:readErrChunk(maxBytes: 16384);
		if { remE != '' } then { errBuf: "{{errBuf}}{{remE}}"; }
		local Int is rc: pipe:exitCode();
		pipe:close();
		if { rc != 0 && errBuf != '' } then {
			local Boolean is _wrote: fileWriteResult(path: compileOut, content: errBuf):isOk();
		}
		return if({ rc >= 0 }, { rc }, { 1 });
	}

	local Function of String is handleCompileJsonLine(
		Json is j,
		String is ln,
		Int is idx,
		Array of Int is stRef,
		Array of Float is fracRef,
		SpecUnitBatchListener is listener
	){
		local Map of Any is obj: j:parseObjectText(text: ln);
		local String is evType: j:getString(obj: obj, key: 'type');
		local Int is stageN: stRef:get(index: 0, default: 0);
		local Int is stageTotal: stRef:get(index: 1, default: 6);
		local Float is maxFrac: fracRef:get(index: 0, default: 0.0);
		local Float is nextFrac: maxFrac;
		local String is nextLbl: '';
		local String is diagOut: '';
		if { evType == 'stage_start' } then {
			local Int is n: j:getInt(obj: obj, key: 'n', default: 0);
			local Int is tot: j:getInt(obj: obj, key: 'total', default: 6);
			if { tot > 0 && n > 0 } then {
				stageN: n;
				stageTotal: tot;
				nextFrac: ((n - 1) as Float) / (tot as Float);
			}
			nextLbl: j:getString(obj: obj, key: 'label');
		} else if { evType == 'stage_done' } then {
			local Int is n2: j:getInt(obj: obj, key: 'n', default: 0);
			local Int is tot2: j:getInt(obj: obj, key: 'total', default: 6);
			if { tot2 > 0 && n2 > 0 } then {
				stageN: n2;
				stageTotal: tot2;
				nextFrac: (n2 as Float) / (tot2 as Float);
			}
			nextLbl: j:getString(obj: obj, key: 'label');
		} else if { evType == 'item' || evType == 'pass_done' || evType == 'shard' } then {
			local Int is ix: j:getInt(obj: obj, key: 'index', default: 0);
			local Int is tot3: j:getInt(obj: obj, key: 'total', default: 0);
			if { tot3 > 0 && stageTotal > 0 && stageN > 0 } then {
				local Float is base: ((stageN - 1) as Float) / (stageTotal as Float);
				local Float is span: 1.0 / (stageTotal as Float);
				nextFrac: base + ((ix as Float) / (tot3 as Float)) * span;
			}
			nextLbl: j:getString(obj: obj, key: 'name');
		} else if { evType == 'diagnostic' } then {
			diagOut: j:getString(obj: obj, key: 'formatted');
		}
		if { nextFrac > 1.0 } then { nextFrac: 1.0; }
		if { nextFrac > maxFrac || nextLbl != '' } then {
			if { nextFrac > maxFrac } then { maxFrac: nextFrac; }
			listener:onCompileProgress(idx: idx, fraction: maxFrac, label: nextLbl);
		}
		stRef:set(index: 0, item: stageN);
		stRef:set(index: 1, item: stageTotal);
		fracRef:set(index: 0, item: maxFrac);
		return diagOut;
	}

	Function of SpecUnitReadyRun is compileStep(
		SpecUnitSuiteWork is item,
		Int is idx,
		String is root,
		String is specBin: '',
		Int is compileTimeoutSec: 300,
		Boolean is streamCompileProgress: false,
		SpecUnitBatchListener is listener: ()
	){
		local String is effectiveSpecBin: if({ specBin != '' }, { specBin }, { resolveSpecBin(root: root) });
		local Array of String is effectiveDirs: resolveSourceDirs(root: root);
		local String is srcDirFlags: buildSourceDirFlags(dirs: effectiveDirs);
		local SpecUnitSuiteOutcome is outcome: (path: item:path, kind: item:kind);

		if { item:kind == SpecUnitProtocol:KIND_NEGATIVE || item:kind == SpecUnitProtocol:KIND_NEGATIVE_CASE } then {
			local String is src: '';
			local Boolean is tempSrc: false;
			if { item:kind == SpecUnitProtocol:KIND_NEGATIVE_CASE } then {
				src: workPath(suffix: '.spec', idx: idx, stem: 'negcase');
				if { !fileWriteResult(path: src, content: item:inlineSource):isOk() } then {
					outcome:passed: false;
					outcome:note: "Failed to write temp source '{{src}}'";
					return SpecUnitReadyRun(hasOutcome: true, outcome: outcome);
				}
				tempSrc: true;
			} else {
				src: item:path;
			}
			local String is bin: workPath(suffix: '.neg', idx: idx, stem: 'neg');
			local String is outPath: "{{bin}}.out";
			local String is cmd: withTimeout(cmd: "\"{{effectiveSpecBin}}\" --quiet --threads 1 --plugin specobj --plugin specstruct{{srcDirFlags}} -i \"{{src}}\" -o \"{{bin}}\"", timeoutSec: compileTimeoutSec);
			local Map of String is res: Process:measure(command: 'sh', args: Array(['-c', "cd \"{{root}}\" && {{cmd}} > \"{{outPath}}\" 2>&1"]));
			local Int is status: res:getInt(key: 'exit', default: -1);
			local String is diag: fileRead(path: outPath, default: '');
			safeRemove(path: outPath);
			safeRemove(path: bin);
			if { tempSrc } then { safeRemove(path: src); }
			if { status == SpecUnitProtocol:EXIT_TIMEOUT_TERM || status == SpecUnitProtocol:EXIT_TIMEOUT_KILL } then {
				outcome:passed: false;
				outcome:note: "timed out after {{compileTimeoutSec}}s (killed)";
			} else {
				if { status == 0 } then {
					outcome:passed: false;
					outcome:note: 'compiled without error (expected failure)';
				} else {
					if { !allPresent(text: diag, expect: item:expect) } then {
						outcome:passed: false;
						outcome:note: 'missing expected diagnostic';
					}
				}
			}
			outcome:rawOutput: diag;
			outcome:testsPassed: if({ outcome:passed }, { 1 }, { 0 });
			outcome:testsFailed: if({ outcome:passed }, { 0 }, { 1 });
			outcome:cases: Array([SpecUnitCaseResult(name: item:path, passed: outcome:passed, output: diag:trim())]);
			return SpecUnitReadyRun(idx: idx, item: item, hasOutcome: true, outcome: outcome);
		}

		local String is src: item:path;
		local String is exeSuffix: if({ Process:osName() == 'windows' }, { '.exe' }, { '.bin' });
		local String is bin: workPath(suffix: exeSuffix, idx: idx, stem: fileStem(path: item:path));
		local String is compileOut: "{{bin}}.compile";
		local Int is cStatus: 0;
		if { streamCompileProgress } then {
			cStatus: compileWithJsonProgress(
				specBin: effectiveSpecBin,
				effectiveDirs: effectiveDirs,
				src: src,
				bin: bin,
				root: root,
				idx: idx,
				listener: listener,
				compileOut: compileOut
			);
		} else {
			local String is compileCmd: withTimeout(cmd: "\"{{effectiveSpecBin}}\" --quiet --threads 1 --plugin specobj --plugin specstruct{{srcDirFlags}} -i \"{{src}}\" -o \"{{bin}}\"", timeoutSec: compileTimeoutSec);
			local Map of String is cRes: Process:measure(command: 'sh', args: Array(['-c', "cd \"{{root}}\" && {{compileCmd}} > \"{{compileOut}}\" 2>&1"]));
			cStatus: cRes:getInt(key: 'exit', default: -1);
		}
		if { cStatus != 0 } then {
			local String is diag: fileRead(path: compileOut, default: '');
			outcome:passed: false;
			outcome:note: if({ cStatus == SpecUnitProtocol:EXIT_TIMEOUT_TERM || cStatus == SpecUnitProtocol:EXIT_TIMEOUT_KILL }, { "compilation timed out after {{compileTimeoutSec}}s (killed)" }, { "compilation failed: {{firstLine(text: diag)}}" });
			outcome:rawOutput: diag;
			outcome:testsPassed: 0;
			outcome:testsFailed: item:expectedTests;
			safeRemove(path: compileOut);
			safeRemove(path: bin);
			outcome:cases: Array([SpecUnitCaseResult(name: item:path, passed: false, output: diag:trim())]);
			return SpecUnitReadyRun(idx: idx, item: item, hasOutcome: true, outcome: outcome);
		}
		safeRemove(path: compileOut);
		return SpecUnitReadyRun(idx: idx, item: item, binPath: bin, hasOutcome: false);
	}

	## Executes a previously compiled [SpecUnitReadyRun] binary under timeout and cleans up temporary files.
	Function of SpecUnitSuiteOutcome is executeStep(
		SpecUnitReadyRun is ready,
		String is root,
		String is specBin: '',
		Int is runTimeoutSec: 120
	){
		if { ready:hasOutcome } then { return ready:outcome; }
		local String is effectiveSpecBin: if({ specBin != '' }, { specBin }, { resolveSpecBin(root: root) });
		local Array of String is effectiveDirs: resolveSourceDirs(root: root);
		local String is srcDirsEnv: joinSourceDirsEnv(dirs: effectiveDirs);
		local SpecUnitSuiteWork is item: ready:item;
		local SpecUnitSuiteOutcome is outcome: (path: item:path, kind: item:kind);
		local String is bin: ready:binPath;
		local String is runOut: "{{bin}}.out";
		local String is reportPath: "{{bin}}.report";
		local String is runCmd: withTimeout(cmd: "\"{{bin}}\"", timeoutSec: runTimeoutSec);
		local String is envCmd: "export {{SpecUnitProtocol:ENV_SPEC_BIN}}=\"{{effectiveSpecBin}}\" && export {{SpecUnitProtocol:ENV_SOURCE_DIRS}}=\"{{srcDirsEnv}}\" && export {{SpecUnitProtocol:ENV_REPORT_PATH}}=\"{{reportPath}}\"";
		local Map of String is rRes: Process:measure(command: 'sh', args: Array(['-c', "cd \"{{root}}\" && {{envCmd}} && {{runCmd}} < /dev/null > \"{{runOut}}\" 2>&1"]));
		local Int is rStatus: rRes:getInt(key: 'exit', default: -1);
		local String is out: fileRead(path: runOut, default: '');
		local String is reportText: fileRead(path: reportPath, default: '');
		local Boolean is timedOut: rStatus == SpecUnitProtocol:EXIT_TIMEOUT_TERM || rStatus == SpecUnitProtocol:EXIT_TIMEOUT_KILL;
		safeRemove(path: bin);
		safeRemove(path: runOut);
		safeRemove(path: reportPath);

		outcome:rawOutput: out;
		if { item:kind == SpecUnitProtocol:KIND_RUN_FAIL } then {
			if { timedOut } then {
				outcome:passed: false;
				outcome:note: "timed out after {{runTimeoutSec}}s (killed)";
			} else {
				if { rStatus == 0 } then {
					outcome:passed: false;
					outcome:note: 'exited 0 but must fail';
				} else {
					if { !allPresent(text: out, expect: item:expect) } then {
						outcome:passed: false;
						outcome:note: 'missing expected run diagnostic';
					}
				}
			}
			outcome:testsPassed: if({ outcome:passed }, { 1 }, { 0 });
			outcome:testsFailed: if({ outcome:passed }, { 0 }, { 1 });
			outcome:cases: Array([SpecUnitCaseResult(name: item:path, passed: outcome:passed, output: out:trim())]);
			return outcome;
		}

		outcome:passed: rStatus == 0;
		if { timedOut } then {
			outcome:passed: false;
			outcome:note: "timed out after {{runTimeoutSec}}s (killed)";
		}
		if { reportText:trim() != '' } then {
			outcome:cases: parseStructuredReport(reportText: reportText, outcome: outcome);
			if { !outcome:passed && outcome:note == '' } then {
				outcome:note: "exit {{rStatus}}";
			}
		} else {
			if { outcome:passed } then {
				outcome:passed: false;
				outcome:note: 'exited 0 but produced no SpecUnit report';
			}
			if { !outcome:passed && outcome:note == '' } then {
				outcome:note: "exit {{rStatus}} — {{firstLine(text: out)}}";
			}
			outcome:testsPassed: 0;
			outcome:testsFailed: item:expectedTests;
			outcome:cases: Array([SpecUnitCaseResult(name: item:path, passed: false, output: if({ out:trim() != '' }, { out:trim() }, { outcome:note }))]);
		}
		return outcome;
	}

	## Compiles and runs a single [SpecUnitSuiteWork] item, invoking [onCompiling] and [onRunning] phase callbacks.
	Function of SpecUnitSuiteOutcome is runSuite(
		SpecUnitSuiteWork is item,
		Int is idx,
		String is root,
		String is specBin: '',
		Int is compileTimeoutSec: 300,
		Int is runTimeoutSec: 120,
		Function is onCompiling: local Function(){},
		Function is onRunning: local Function(Int is _done, Int is _total, Int is _passed, Int is _failed){}
	){
		onCompiling();
		local SpecUnitReadyRun is ready: compileStep(
			item: item,
			idx: idx,
			root: root,
			specBin: specBin,
			compileTimeoutSec: compileTimeoutSec
		);
		if { ready:hasOutcome } then { return ready:outcome; }
		onRunning(0, item:expectedTests, 0, 0);
		return executeStep(ready: ready, root: root, specBin: specBin, runTimeoutSec: runTimeoutSec);
	}

	## Runs [suites] under [root] in parallel using the standard SpecUnit worker pool
	## (executing ready binaries takes priority over compiling new suites), reporting
	## lifecycle progress to [listener].
	Function is runBatchParallel(
		String is root,
		Array of SpecUnitSuiteWork is suites,
		SpecUnitBatchListener is listener,
		Boolean is streamCompileProgress: false
	){
		local Int is total: suites:length();
		if { total <= 0 } then { return; }

		local Int is cores: Process:threadCount();
		local Int is threads: cores - 2;
		if { threads < 1 } then { threads: 1; }
		if { threads > total } then { threads: total; }

		local SpinLock is qLock: ();
		local Array of SpecUnitReadyRun is readyRuns: Array();
		local |Int| is nextIdx: 0;
		local |Int| is active: 0;

		local >>Array of SpecUnitSuiteWork<< is suitesQ: ();
		local >>SpecUnitBatchListener<< is listenerQ: ();
		local >>SpinLock<< is lockQ: ();
		local >>Array of SpecUnitReadyRun<< is readyQ: ();
		times threads { (Int is _pi)
			suitesQ:push(item: suites);
			listenerQ:push(item: listener);
			lockQ:push(item: qLock);
			readyQ:push(item: readyRuns);
		}

		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is runScope){
				local Array of Task is workers: Array();
				times threads { (Int is _ti)
					local Task is wt: runScope:spawn(task: local Function(){
						local SpecUnitBatchRunner is wRunner: ();
						local Array of SpecUnitSuiteWork is wSuites: suitesQ:pop(default: Array());
						local SpecUnitBatchListener is wListener: listenerQ:pop(default: SpecUnitBatchListener());
						local SpinLock is ql: lockQ:pop(default: SpinLock());
						local Array of SpecUnitReadyRun is rr: readyQ:pop(default: Array());
						local Boolean is wKeep: true;
						while { wKeep } {
							if { wListener:isCancelled() } then {
								wKeep: false;
							} else {
								local SpecUnitReadyRun is rItem: ();
								local Int is cIdx: -1;
								local Boolean is waitPending: false;

								ql:lock();
								if { rr:length() > 0 } then {
									rItem: rr:get(index: 0);
									rr:removeAt(index: 0);
									active:add(delta: 1);
								} else {
									local Int is nextI: nextIdx:get();
									if { nextI < wSuites:length() } then {
										cIdx: nextI;
										nextIdx:set(value: nextI + 1);
										active:add(delta: 1);
									} else {
										if { active:get() > 0 } then {
											waitPending: true;
										} else {
											wKeep: false;
										}
									}
								}
								ql:unlock();

								if { rItem:idx >= 0 } then {
									local SpecUnitSuiteWork is wItem: rItem:item;
									wListener:onRunning(idx: rItem:idx, expectedTests: wItem:expectedTests);
									local SpecUnitSuiteOutcome is out: wRunner:executeStep(ready: rItem, root: root);
									wListener:onCompleted(idx: rItem:idx, expectedTests: wItem:expectedTests, outcome: out);
									ql:lock();
									active:sub(delta: 1);
									ql:unlock();
								} else {
									if { cIdx >= 0 } then {
										local SpecUnitSuiteWork is wItem: wSuites:get(index: cIdx);
										wListener:onCompiling(idx: cIdx);
										local SpecUnitReadyRun is compiled: wRunner:compileStep(
											item: wItem,
											idx: cIdx,
											root: root,
											streamCompileProgress: streamCompileProgress,
											listener: wListener
										);
										if { compiled:hasOutcome } then {
											wListener:onCompleted(idx: cIdx, expectedTests: wItem:expectedTests, outcome: compiled:outcome);
											ql:lock();
											active:sub(delta: 1);
											ql:unlock();
										} else {
											ql:lock();
											rr:add(item: compiled);
											active:sub(delta: 1);
											ql:unlock();
										}
									} else {
										if { waitPending } then {
											Process:sleep(milliseconds: 10);
										}
									}
								}
							}
						}
					});
					workers:add(item: wt);
				}
				runScope:awaitAll(group: workers);
			}
		);
	}
}
