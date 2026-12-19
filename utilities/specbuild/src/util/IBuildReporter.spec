#! Package specbuild:util
#! Reporter interface and Cleo/NDJSON implementations for `specbuild`.

## Output boundary separating `specbuild` orchestration from terminal Cleo vs. headless NDJSON reporting.
Interface is IBuildReporter{
	replace [String] is namespace: ['specbuild', 'util'];

	## Returns `true` when emitting machine-readable NDJSON events.
	Function of Boolean is isJsonMode();

	## Emits the start of a `specbuild` session.
	Function is sessionStart(
		String is command,
		String is manifestPath,
		String is name,
		String is version,
		String is source,
		String is output
	);

	## Emits a pre-compile header/command line (e.g. verbose command).
	Function is showCompileCommand(String is commandLine);

	## Emits the start of an orchestrator phase.
	Function is stageStart(String is phase, String is label);

	## Emits the completion of an orchestrator phase.
	Function is stageDone(String is phase, String is label, Int is ms: 0);

	## Emits a substep line under the active phase.
	Function is substep(String is label, String is detail: '');

	## Emits a third-party library build/cache step.
	Function is libStep(String is lib, String is step, String is status, String is message: '');

	## Emits an individual bundled asset entry.
	Function is assetBundled(String is src, String is dest, Int is bytes, Int is index, Int is total);

	## Emits a diagnostic or error message.
	Function is diagnostic(String is severity, String is source, String is message);

	## Forwards a raw NDJSON line emitted by the child `spec` compiler.
	Function is forwardSpecJson(String is rawLine);

	## Emits a live status/metrics reply for `specbuild` (when not inside `spec`).
	Function is emitStatusReply(String is replyTo, String is phase, String is label, Int is elapsedMs);

	## Emits the final `build_done` summary or renders the final Cleo card.
	Function is finished(
		Boolean is ok,
		Boolean is cancelled,
		Int is exitCode,
		String is command,
		String is output,
		String is bundlePath,
		String is error,
		Int is totalMs
	);
}

## Terminal Cleo reporter preserving `specbuild`'s standard interactive CLI output.
Class of IBuildReporter is CleoBuildReporter{
	replace [String] is namespace: ['specbuild', 'util'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoColor, CleoSection]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'sys', [as Output(), as Stderr()]],
		['specbuild', 'util', IBuildReporter]
	];

	local String is appName: '';
	local String is appVersion: '';
	local String is srcPath: '';
	local String is outPath: '';
	local Boolean is hasFinalUi: false;
	local Cleo is finalUi: ();
	local CleoSection is finalSec: ();

	local Function is ensureFinalUi(){
		if { !hasFinalUi } then {
			finalUi: Cleo:toolUi(title: ' specbuild ');
			finalSec: finalUi:addToolSection(title: " Build · {{appName}} v{{appVersion}} ");
			finalSec:addLine(text: "Source: {{srcPath}}", color: CleoColor:ansi(code: 250), rightText: "Output: {{outPath}}");
			hasFinalUi: true;
		}
	}

	replace Function of Boolean is isJsonMode(){ false }

	replace Function is sessionStart(
		String is command,
		String is manifestPath,
		String is name,
		String is version,
		String is source,
		String is output
	){
		appName: name;
		appVersion: version;
		srcPath: source;
		outPath: output;
		hasFinalUi: false;
	}

	replace Function is showCompileCommand(String is commandLine){
		local Cleo is prepUi: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is prepSec: prepUi:addToolSection(title: " Building · {{appName}} v{{appVersion}} ");
		prepSec:addLine(text: "Source: {{srcPath}}", color: CleoColor:ansi(code: 250), rightText: "Output: {{outPath}}");
		if { commandLine != '' } then {
			prepSec:addLine(text: "Command: {{commandLine}}", color: CleoColor:ansi(code: 245));
		}
		prepUi:render();
	}

	replace Function is stageStart(String is phase, String is label){}

	replace Function is stageDone(String is phase, String is label, Int is ms: 0){}

	replace Function is substep(String is label, String is detail: ''){
		ensureFinalUi();
		finalSec:addLine(text: label, color: CleoColor:ansi(code: 250), rightText: detail);
	}

	replace Function is libStep(String is lib, String is step, String is status, String is message: ''){
		if { message != '' } then { Output:line(text: message); }
	}

	replace Function is assetBundled(String is src, String is dest, Int is bytes, Int is index, Int is total){}

	replace Function is diagnostic(String is severity, String is source, String is message){
		if { message != '' } then { Stderr:line(message); }
	}

	replace Function is forwardSpecJson(String is rawLine){}

	replace Function is emitStatusReply(String is replyTo, String is phase, String is label, Int is elapsedMs){}

	replace Function is finished(
		Boolean is ok,
		Boolean is cancelled,
		Int is exitCode,
		String is command,
		String is output,
		String is bundlePath,
		String is error,
		Int is totalMs
	){
		if { command == 'clean' || command == 'lint' || command == 'test' } then { return; }
		ensureFinalUi();
		if { ok } then {
			finalSec:addLine(text: "Build succeeded -> {{output}}", color: CleoColor:ansi(code: 252), rightText: '✔ BUILT');
		} else {
			local String is errLabel: if({ error != '' }, { error }, { "Build failed (exit {{exitCode}})" });
			finalSec:addLine(text: errLabel, color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
		}
		finalUi:render();
	}
}

## Headless NDJSON reporter emitting flushed single-line JSON events tagged with `"origin":"specbuild"`.
Class of IBuildReporter is JsonBuildReporter{
	replace [String] is namespace: ['specbuild', 'util'];

	merge [[String]] is using: [
		['base', 'data', as Json()],
		['base', 'sys', [as Output(), as Process()]],
		['specbuild', 'util', IBuildReporter]
	];

	local Function of String is jEsc(String is s){
		return Json:escapeString(str: s);
	}

	local Function is emit(String is line){
		Output:consOut(text: "{{line}}\n");
	}

	replace Function of Boolean is isJsonMode(){ true }

	replace Function is sessionStart(
		String is command,
		String is manifestPath,
		String is name,
		String is version,
		String is source,
		String is output
	){
		emit(line: "{\"schemaVersion\":1,\"type\":\"session_start\",\"origin\":\"specbuild\",\"command\":\"{{jEsc(s: command)}}\",\"manifest\":\"{{jEsc(s: manifestPath)}}\",\"name\":\"{{jEsc(s: name)}}\",\"version\":\"{{jEsc(s: version)}}\",\"input\":\"{{jEsc(s: source)}}\",\"output\":\"{{jEsc(s: output)}}\",\"tsMs\":{{Process:clockMs()}}}");
	}

	replace Function is showCompileCommand(String is commandLine){
		if { commandLine != '' } then {
			substep(label: "Command: {{commandLine}}", detail: 'compile');
		}
	}

	replace Function is stageStart(String is phase, String is label){
		emit(line: "{\"type\":\"stage_start\",\"origin\":\"specbuild\",\"phase\":\"{{jEsc(s: phase)}}\",\"label\":\"{{jEsc(s: label)}}\",\"tsMs\":{{Process:clockMs()}}}");
	}

	replace Function is stageDone(String is phase, String is label, Int is ms: 0){
		emit(line: "{\"type\":\"stage_done\",\"origin\":\"specbuild\",\"phase\":\"{{jEsc(s: phase)}}\",\"label\":\"{{jEsc(s: label)}}\",\"ms\":{{ms}},\"tsMs\":{{Process:clockMs()}}}");
	}

	replace Function is substep(String is label, String is detail: ''){
		emit(line: "{\"type\":\"substep\",\"origin\":\"specbuild\",\"label\":\"{{jEsc(s: label)}}\",\"detail\":\"{{jEsc(s: detail)}}\"}");
	}

	replace Function is libStep(String is lib, String is step, String is status, String is message: ''){
		emit(line: "{\"type\":\"lib_step\",\"origin\":\"specbuild\",\"lib\":\"{{jEsc(s: lib)}}\",\"step\":\"{{jEsc(s: step)}}\",\"status\":\"{{jEsc(s: status)}}\",\"message\":\"{{jEsc(s: message)}}\"}");
	}

	replace Function is assetBundled(String is src, String is dest, Int is bytes, Int is index, Int is total){
		emit(line: "{\"type\":\"asset_bundled\",\"origin\":\"specbuild\",\"src\":\"{{jEsc(s: src)}}\",\"dest\":\"{{jEsc(s: dest)}}\",\"bytes\":{{bytes}},\"index\":{{index}},\"total\":{{total}}}");
	}

	replace Function is diagnostic(String is severity, String is source, String is message){
		emit(line: "{\"type\":\"diagnostic\",\"origin\":\"specbuild\",\"severity\":\"{{jEsc(s: severity)}}\",\"source\":\"{{jEsc(s: source)}}\",\"code\":\"\",\"file\":\"\",\"line\":0,\"col\":0,\"message\":\"{{jEsc(s: message)}}\",\"formatted\":\"{{jEsc(s: message)}}\"}");
	}

	replace Function is forwardSpecJson(String is rawLine){
		local String is trimmed: rawLine:trim();
		if { trimmed == '' } then { return; }
		if { trimmed:startsWith(prefix: '{') } then {
			emit(line: trimmed);
		} else {
			substep(label: trimmed, detail: 'spec');
		}
	}

	replace Function is emitStatusReply(String is replyTo, String is phase, String is label, Int is elapsedMs){
		local Int is memKb: Process:currentMemoryKb();
		local Int is peakKb: Process:peakMemoryKb();
		local Int is thr: Process:pidThreadCount(pid: Process:getPid());
		local String is replyPart: if({ replyTo != '' }, { ",\"replyTo\":\"{{jEsc(s: replyTo)}}\"" }, { '' });
		emit(line: "{\"type\":\"metrics\",\"origin\":\"specbuild\",\"stage\":0,\"activePass\":\"{{jEsc(s: phase)}}\",\"activeItem\":\"{{jEsc(s: label)}}\",\"elapsedMs\":{{elapsedMs}},\"cpuPct\":0,\"avgCpuPct\":0,\"peakCpuPct\":0,\"memKb\":{{memKb}},\"avgMemKb\":{{memKb}},\"peakMemKb\":{{peakKb}},\"activeThreads\":{{thr}},\"maxThreads\":{{Process:threadCount()}},\"tsMs\":{{Process:clockMs()}}{{replyPart}}}");
	}

	replace Function is finished(
		Boolean is ok,
		Boolean is cancelled,
		Int is exitCode,
		String is command,
		String is output,
		String is bundlePath,
		String is error,
		Int is totalMs
	){
		local String is okStr: if({ ok }, { 'true' }, { 'false' });
		local String is canStr: if({ cancelled }, { 'true' }, { 'false' });
		emit(line: "{\"type\":\"build_done\",\"origin\":\"specbuild\",\"ok\":{{okStr}},\"cancelled\":{{canStr}},\"exitCode\":{{exitCode}},\"command\":\"{{jEsc(s: command)}}\",\"output\":\"{{jEsc(s: output)}}\",\"bundlePath\":\"{{jEsc(s: bundlePath)}}\",\"error\":\"{{jEsc(s: error)}}\",\"totalMs\":{{totalMs}}}");
	}
}
