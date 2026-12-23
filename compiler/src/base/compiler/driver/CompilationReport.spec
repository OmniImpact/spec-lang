#! Package base:compiler:driver
#! The friendly compilation output: stage progress, final summary, and headless NDJSON event stream.
##
## The Driver gathers measurements and hands them here; all user-facing formatting
## and machine-readable NDJSON event emission live in this class with zero dependency
## on `base:cli:cleo`.

Class is CompilationReport{
	replace [String] is namespace: ['base', 'compiler', 'driver'];

	merge [[String]] is using: [
		['base', 'data', [as Json()]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Ansi(), DateTime, as Input(), as Output(), as Process(), SpinLock, as Stderr()]],
		['base', 'sys', 'thread', ThreadScope]
	];

	## True when stage lines and the summary are suppressed (text mode).
	local Boolean is quiet: false;
	## True when emitting compact single-line NDJSON events on stdout.
	Boolean is jsonMode: false;
	String is origin: 'spec';
	local Boolean is headerPrinted: false;
	local Int is frameW: 78;

	local SpinLock is emitLock: ();
	local Int is startMs: 0;
	local Int is activeStage: 0;
	local String is activeStageLabel: '';
	local String is activePass: '';
	local String is activeItem: '';
	local Int is activeThreads: 1;
	local Int is maxThreads: 1;
	local Boolean is cancelled: false;
	local Boolean is controlStop: false;
	local Boolean is controlRunning: false;

	replace Function is init(Boolean is quiet: false, Boolean is jsonMode: false){
		:quiet: quiet;
		:jsonMode: jsonMode;
		startMs: Process:clockMs();
	}

	local Function of String is jEsc(String is s){
		return Json:escapeString(str: s);
	}

	local Function is emitJsonLine(String is line){
		emitLock:lock();
		Output:consOut(text: "{{line}}\n");
		emitLock:unlock();
	}

	## Returns `true` if a cancel request has been received.
	Function of Boolean is isCancelled(){
		emitLock:lock();
		local Boolean is c: cancelled;
		emitLock:unlock();
		return c;
	}

	## Marks this compilation session as cancelled.
	Function is requestCancel(){
		emitLock:lock();
		cancelled: true;
		emitLock:unlock();
	}

	## Updates the active worker thread count reported in `metrics` snapshots.
	Function is setActiveThreads(Int is count){
		emitLock:lock();
		activeThreads: if({ count > 0 }, { count }, { 1 });
		emitLock:unlock();
	}

	## Emits the initial `session_start` event (JSON mode only).
	Function is sessionStart(String is command, String is input, String is output, Int is threads){
		emitLock:lock();
		startMs: Process:clockMs();
		maxThreads: if({ threads > 0 }, { threads }, { 1 });
		activeThreads: maxThreads;
		emitLock:unlock();
		if { !jsonMode } then { return; }
		local String is line: "{\"schemaVersion\":1,\"type\":\"session_start\",\"origin\":\"{{jEsc(s: origin)}}\",\"command\":\"{{jEsc(s: command)}}\",\"input\":\"{{jEsc(s: input)}}\",\"output\":\"{{jEsc(s: output)}}\",\"threads\":{{maxThreads}},\"tsMs\":{{startMs}}}";
		emitJsonLine(line: line);
	}

	## Emits a `stage_start` event (JSON mode only).
	Function is stageStart(Int is n, Int is total, String is phase, String is label){
		emitLock:lock();
		activeStage: n;
		activeStageLabel: label;
		emitLock:unlock();
		if { !jsonMode } then { return; }
		local String is line: "{\"type\":\"stage_start\",\"origin\":\"{{jEsc(s: origin)}}\",\"phase\":\"{{jEsc(s: phase)}}\",\"n\":{{n}},\"total\":{{total}},\"label\":\"{{jEsc(s: label)}}\",\"tsMs\":{{Process:clockMs()}}}";
		emitJsonLine(line: line);
	}

	## Emits a fine-grained per-file/class/method `item` event (JSON mode only).
	Function is item(
		String is phase,
		String is kind,
		String is name,
		String is path: '',
		String is status: 'done',
		Int is ms: 0,
		Int is index: 0,
		Int is total: 0
	){
		if { !jsonMode } then { return; }
		emitLock:lock();
		activeItem: name;
		emitLock:unlock();
		local String is line: "{\"type\":\"item\",\"origin\":\"{{jEsc(s: origin)}}\",\"phase\":\"{{jEsc(s: phase)}}\",\"kind\":\"{{jEsc(s: kind)}}\",\"name\":\"{{jEsc(s: name)}}\",\"path\":\"{{jEsc(s: path)}}\",\"status\":\"{{jEsc(s: status)}}\",\"ms\":{{ms}},\"index\":{{index}},\"total\":{{total}}}";
		emitJsonLine(line: line);
	}

	## Emits an optimizer `pass_start` event (JSON mode only).
	Function is passStart(Int is index, Int is total, String is name, Int is order){
		if { !jsonMode } then { return; }
		emitLock:lock();
		activePass: name;
		activeItem: name;
		emitLock:unlock();
		local String is line: "{\"type\":\"pass_start\",\"origin\":\"{{jEsc(s: origin)}}\",\"phase\":\"opt\",\"index\":{{index}},\"total\":{{total}},\"name\":\"{{jEsc(s: name)}}\",\"order\":{{order}},\"tsMs\":{{Process:clockMs()}}}";
		emitJsonLine(line: line);
	}

	## Emits an optimizer `pass_done` event (JSON mode only).
	Function is passDone(Int is index, Int is total, String is name, Int is order, Int is ms, Int is functionsVisited: 0){
		if { !jsonMode } then { return; }
		local String is line: "{\"type\":\"pass_done\",\"origin\":\"{{jEsc(s: origin)}}\",\"phase\":\"opt\",\"index\":{{index}},\"total\":{{total}},\"name\":\"{{jEsc(s: name)}}\",\"order\":{{order}},\"ms\":{{ms}},\"functionsVisited\":{{functionsVisited}}}";
		emitJsonLine(line: line);
	}

	## Emits a per-shard LLVM emit or clang compile event (JSON mode only).
	Function is shard(
		String is phase,
		Int is index,
		Int is total,
		String is path,
		String is status,
		Int is ms: 0,
		Int is irLines: 0
	){
		if { !jsonMode } then { return; }
		local String is line: "{\"type\":\"shard\",\"origin\":\"{{jEsc(s: origin)}}\",\"phase\":\"{{jEsc(s: phase)}}\",\"index\":{{index}},\"total\":{{total}},\"path\":\"{{jEsc(s: path)}}\",\"status\":\"{{jEsc(s: status)}}\",\"ms\":{{ms}},\"irLines\":{{irLines}}}";
		emitJsonLine(line: line);
	}

	## Emits a structured diagnostic (JSON mode) or prints [formatted] to stderr (text mode).
	Function is diagnostic(
		String is severity,
		String is source,
		String is code,
		String is file,
		Int is lineNum,
		Int is col,
		String is message,
		String is formatted
	){
		if { !jsonMode } then {
			if { formatted != '' } then {
				Stderr:line(formatted);
			} else if { message != '' } then {
				Stderr:line(message);
			}
			return;
		}
		local String is line: "{\"type\":\"diagnostic\",\"origin\":\"{{jEsc(s: origin)}}\",\"severity\":\"{{jEsc(s: severity)}}\",\"source\":\"{{jEsc(s: source)}}\",\"code\":\"{{jEsc(s: code)}}\",\"file\":\"{{jEsc(s: file)}}\",\"line\":{{lineNum}},\"col\":{{col}},\"message\":\"{{jEsc(s: message)}}\",\"formatted\":\"{{jEsc(s: formatted)}}\"}";
		emitJsonLine(line: line);
	}

	## Emits a live `metrics` snapshot (periodic or in reply to a `status` request).
	Function is emitMetrics(String is replyTo: ''){
		if { !jsonMode } then { return; }
		emitLock:lock();
		local Int is stg: activeStage;
		local String is pss: activePass;
		local String is itm: activeItem;
		local Int is actThr: activeThreads;
		local Int is maxThr: maxThreads;
		local Int is elapsed: Process:clockMs() - startMs;
		emitLock:unlock();
		local Int is selfPid: Process:getPid();
		local Int is osThreads: Process:pidThreadCount(pid: selfPid);
		if { osThreads > 0 } then { actThr: osThreads; }
		local Int is memKb: Process:currentMemoryKb();
		local Int is avgMem: Process:monitorAvgMemKb();
		local Int is peakMem: Process:monitorPeakMemKb();
		if { peakMem < memKb } then { peakMem: memKb; }
		local Int is avgCpu: Process:monitorAvgCpuPct();
		local Int is peakCpu: Process:monitorPeakCpuPct();
		local String is replyPart: if({ replyTo != '' }, { ",\"replyTo\":\"{{jEsc(s: replyTo)}}\"" }, { '' });
		local String is line: "{\"type\":\"metrics\",\"origin\":\"{{jEsc(s: origin)}}\",\"stage\":{{stg}},\"activePass\":\"{{jEsc(s: pss)}}\",\"activeItem\":\"{{jEsc(s: itm)}}\",\"elapsedMs\":{{elapsed}},\"cpuPct\":{{avgCpu}},\"avgCpuPct\":{{avgCpu}},\"peakCpuPct\":{{peakCpu}},\"memKb\":{{memKb}},\"avgMemKb\":{{avgMem}},\"peakMemKb\":{{peakMem}},\"activeThreads\":{{actThr}},\"maxThreads\":{{maxThr}},\"tsMs\":{{Process:clockMs()}}{{replyPart}}}";
		emitJsonLine(line: line);
	}

	local Function is handleControlLine(String is rawLine){
		local String is trimmed: rawLine:trim();
		if { trimmed == '' || !trimmed:startsWith(prefix: '{') } then { return; }
		local Map of Any is obj: Json:parseObjectText(text: trimmed);
		local String is cmd: Json:getString(obj: obj, key: 'cmd');
		local String is reqId: Json:getString(obj: obj, key: 'id');
		if { cmd == 'status' } then {
			emitMetrics(replyTo: reqId);
		} else if { cmd == 'cancel' } then {
			requestCancel();
		}
	}

	## Starts the background NDJSON stdin control & periodic metrics loop (JSON mode only).
	Function is startControlLoop(ThreadScope is scope){
		if { !jsonMode } then { return; }
		emitLock:lock();
		controlStop: false;
		controlRunning: true;
		emitLock:unlock();
		local CompilationReport is selfRef: :;
		scope:spawn(task: local Function(){
			local String is lineBuf: '';
			local Int is lastMetricMs: Process:clockMs();
			local Boolean is keepGoing: true;
			while { keepGoing } {
				selfRef:emitLock:lock();
				local Boolean is stop: selfRef:controlStop;
				selfRef:emitLock:unlock();
				if { stop } then {
					keepGoing: false;
				} else {
					local Int is b: Input:pollByte(timeoutMs: 50);
					while { b >= 0 } {
						if { b == 10 } then {
							selfRef:handleControlLine(rawLine: lineBuf);
							lineBuf: '';
						} else if { b != 13 && lineBuf:length() < 4096 } then {
							lineBuf: "{{lineBuf}}{{String:fromCodePoint(code: b)}}";
						}
						b: Input:pollByte(timeoutMs: 0);
					}
					local Int is nowMs: Process:clockMs();
					if { nowMs - lastMetricMs >= 250 } then {
						lastMetricMs: nowMs;
						selfRef:emitMetrics();
					}
				}
			}
			selfRef:emitLock:lock();
			selfRef:controlRunning: false;
			selfRef:emitLock:unlock();
		});
	}

	## Stops the background NDJSON control loop and waits briefly for it to exit.
	Function is stopControlLoop(){
		if { !jsonMode } then { return; }
		emitLock:lock();
		controlStop: true;
		emitLock:unlock();
		local Int is waited: 0;
		while { waited < 500 } {
			emitLock:lock();
			local Boolean is still: controlRunning;
			emitLock:unlock();
			if { !still } then { return; }
			Process:sleep(milliseconds: 10);
			waited: waited + 10;
		}
	}

	local Function of String is repeatCh(String is ch, Int is count){
		if { count <= 0 } then { return ''; }
		local Array of String is parts: Array();
		repeat count {
			parts:add(item: ch);
		}
		return parts:join(separator: '');
	}

	local Function of String is ruleLine(String is leftCap, String is rightCap, String is title, Int is fgCode, Int is bgCode, Int is borderCode){
		local Int is innerW: frameW - 4;
		local String is bc: Ansi:fg256(code: borderCode);
		local String is rst: Ansi:reset();
		if { title == '' } then {
			return bc . leftCap . repeatCh(ch: '─', count: innerW + 2) . rightCap . rst;
		}
		local Int is tw: title:runeCount();
		local Int is rem: (innerW + 2) - 1 - tw;
		if { rem < 0 } then { rem: 0; }
		local String is styled: Ansi:bg256(code: bgCode) . Ansi:fg256(code: fgCode) . Ansi:bold() . title . rst;
		return "{{bc}}{{leftCap}}─{{rst}}{{styled}}{{bc}}{{repeatCh(ch: '─', count: rem)}}{{rightCap}}{{rst}}";
	}

	local Function is emitBoxLine(String is text, Int is fgCode, String is rightText: ''){
		local Int is innerW: frameW - 4;
		local String is bc: Ansi:fg256(code: 240);
		local String is rst: Ansi:reset();
		local String is content: text;
		if { rightText != '' } then {
			local Int is gap: innerW - text:runeCount() - rightText:runeCount();
			if { gap >= 1 } then {
				content: text . repeatCh(ch: ' ', count: gap) . rightText;
			} else {
				content: text . ' ' . rightText;
			}
		}
		local Int is pad: innerW - content:runeCount();
		if { pad > 0 } then {
			content: content . repeatCh(ch: ' ', count: pad);
		}
		Output:line(text: "{{bc}}│{{rst}} {{Ansi:fg256(code: fgCode)}}{{content}}{{rst}} {{bc}}│{{rst}}");
	}

	local Function is emitSectionHeader(String is title){
		if { !headerPrinted } then {
			headerPrinted: true;
			local Int is tw: Ansi:terminalWidth();
			frameW: if({ tw >= 40 }, { tw }, { 78 });
			Output:line(text: ruleLine(leftCap: '╭', rightCap: '╮', title: ' spec ', fgCode: 255, bgCode: 236, borderCode: 240));
			return;
		}
		Output:line(text: ruleLine(leftCap: '├', rightCap: '┤', title: title, fgCode: 254, bgCode: 237, borderCode: 237));
	}

	local Function is ensureStarted(){
		if { !headerPrinted } then {
			emitSectionHeader(title: ' Stages ');
		}
	}

	## One stage-progress line, e.g. `[1/6] loading packages · 6 files`.
	Function is stage(Int is n, Int is total, String is label){
		emitLock:lock();
		activeStage: n;
		activeStageLabel: label;
		emitLock:unlock();
		if { jsonMode } then {
			local String is line: "{\"type\":\"stage_done\",\"origin\":\"{{jEsc(s: origin)}}\",\"n\":{{n}},\"total\":{{total}},\"label\":\"{{jEsc(s: label)}}\",\"tsMs\":{{Process:clockMs()}}}";
			emitJsonLine(line: line);
			return;
		}
		if { quiet } then { return; }
		ensureStarted();
		local Int is pct: if({ total > 0 }, { (n * 100) / total }, { 100 });
		emitBoxLine(text: "[{{n}}/{{total}}] {{label}}", fgCode: 250, rightText: "{{pct}}%");
	}

	local Function of String is pad2(Int is v){
		if { v < 10 } then { return "0{{v}}"; }
		return "{{v}}";
	}

	local Function of String is pad3(Int is v){
		if { v < 10 } then { return "00{{v}}"; }
		if { v < 100 } then { return "0{{v}}"; }
		return "{{v}}";
	}

	local Function of String is formatDuration(Int is totalMs){
		local Int is ms: if({ totalMs < 0 }, { 0 }, { totalMs });
		local Int is mins: ms / 60000;
		local Int is secs: (ms / 1000) % 60;
		local Int is remMs: ms % 1000;
		return "{{pad2(v: mins)}}:{{pad2(v: secs)}}.{{pad3(v: remMs)}}s";
	}

	local Function of String is formatCompletedTime(){
		local DateTime is now: DateTime():now();
		return "{{pad2(v: now:getHour())}}:{{pad2(v: now:getMinute())}}:{{pad2(v: now:getSecond())}}.{{pad3(v: now:getMillisecond())}}";
	}

	local Function of String is formatBinarySize(Int is binBytes){
		local Int is kb: binBytes / 1024;
		local Int is tenthsMb: (kb * 10 + 512) / 1024;
		local Int is wholeMb: tenthsMb / 10;
		local Int is fracMb: tenthsMb % 10;
		return "binary: {{kb}} KB (~{{wholeMb}}.{{fracMb}} MB)";
	}

	## Indented sub-step line under the current stage, wrapping long comma/space lists cleanly.
	Function is substep(String is label, String is detail: ''){
		if { jsonMode } then {
			emitLock:lock();
			local Int is stg: activeStage;
			emitLock:unlock();
			local String is line: "{\"type\":\"substep\",\"origin\":\"{{jEsc(s: origin)}}\",\"stage\":{{stg}},\"label\":\"{{jEsc(s: label)}}\",\"detail\":\"{{jEsc(s: detail)}}\"}";
			emitJsonLine(line: line);
			return;
		}
		if { quiet } then { return; }
		ensureStarted();
		local Int is innerW: frameW - 4;
		local String is prefix: '  └─ ';
		local Int is detailReserve: if({ detail != '' }, { detail:runeCount() + 1 }, { 0 });
		if { prefix:runeCount() + label:runeCount() + detailReserve <= innerW } then {
			emitBoxLine(text: "{{prefix}}{{label}}", fgCode: 244, rightText: detail);
			return;
		}
		local String is sep: if({ label:contains(needle: ', ') }, { ', ' }, { ' ' });
		local Array of String is parts: label:split(delimiter: sep);
		local String is contPrefix: '  └─ ... ';
		local String is cur: prefix;
		local Boolean is hasItem: false;
		times parts:length() { (Int is i)
			local String is part: parts:get(index: i);
			local String is cand: if({ hasItem }, { "{{cur}}{{sep}}{{part}}" }, { "{{cur}}{{part}}" });
			if { hasItem && cand:runeCount() > innerW } then {
				emitBoxLine(text: cur, fgCode: 244);
				cur: "{{contPrefix}}{{part}}";
			} else {
				cur: cand;
				hasItem: true;
			}
		}
		if { detail != '' && cur:runeCount() + detail:runeCount() + 1 > innerW } then {
			emitBoxLine(text: cur, fgCode: 244);
			emitBoxLine(text: '  └─ ...', fgCode: 244, rightText: detail);
		} else {
			emitBoxLine(text: cur, fgCode: 244, rightText: detail);
		}
	}

	## One-line progress note inside a stage (no numbering).
	Function is note(String is label){
		if { jsonMode } then {
			substep(label: label);
			return;
		}
		if { quiet } then { return; }
		ensureStarted();
		emitBoxLine(text: label, fgCode: 245);
	}

	## Emits a failure or cancellation `summary` event (JSON mode only).
	Function is summaryFailed(String is inputPath, String is outputPath, Int is exitCode, Int is totalMs, Boolean is isCancelled: false){
		if { !jsonMode } then { return; }
		local String is cancelBool: if({ isCancelled }, { 'true' }, { 'false' });
		local String is line: "{\"type\":\"summary\",\"origin\":\"{{jEsc(s: origin)}}\",\"ok\":false,\"cancelled\":{{cancelBool}},\"exitCode\":{{exitCode}},\"input\":\"{{jEsc(s: inputPath)}}\",\"output\":\"{{jEsc(s: outputPath)}}\",\"totalMs\":{{totalMs}},\"avgMemKb\":{{Process:monitorAvgMemKb()}},\"peakMemKb\":{{Process:monitorPeakMemKb()}},\"avgCpuPct\":{{Process:monitorAvgCpuPct()}},\"peakCpuPct\":{{Process:monitorPeakCpuPct()}}}";
		emitJsonLine(line: line);
	}

	## Prints the end-of-run summary: paths, counts, time breakdown.
	Function is summary(
		String is inputPath,
		String is outputPath,
		Int is classCount,
		Int is methodCount,
		Int is specLines,
		Int is cLines,
		Int is totalMs,
		Int is loadMs,
		Int is checkMs,
		Int is genMs,
		Int is ccMs,
		Int is peakKb,
		Int is avgMemKb,
		Int is avgCpuPct,
		Int is peakCpuPct,
		Int is binKb
	){
		if { jsonMode } then {
			local Int is binKbOut: if({ binKb >= 0 }, { binKb / 1024 }, { -1 });
			local String is line: "{\"type\":\"summary\",\"origin\":\"{{jEsc(s: origin)}}\",\"ok\":true,\"cancelled\":false,\"exitCode\":0,\"input\":\"{{jEsc(s: inputPath)}}\",\"output\":\"{{jEsc(s: outputPath)}}\",\"classes\":{{classCount}},\"methods\":{{methodCount}},\"specLines\":{{specLines}},\"irLines\":{{cLines}},\"totalMs\":{{totalMs}},\"loadMs\":{{loadMs}},\"checkMs\":{{checkMs}},\"genMs\":{{genMs}},\"ccMs\":{{ccMs}},\"binKb\":{{binKbOut}},\"binBytes\":{{binKb}},\"avgMemKb\":{{avgMemKb}},\"peakMemKb\":{{peakKb}},\"avgCpuPct\":{{avgCpuPct}},\"peakCpuPct\":{{peakCpuPct}}}";
			emitJsonLine(line: line);
			return;
		}
		if { quiet } then { return; }
		ensureStarted();
		emitSectionHeader(title: ' Build ');
		emitBoxLine(text: "{{inputPath}} -> {{outputPath}}", fgCode: 252, rightText: '✔ COMPILED');
		emitBoxLine(text: "{{classCount}} classes · {{methodCount}} methods · {{specLines}} lines of spec -> {{cLines}} lines of LLVM IR", fgCode: 250);
		emitSectionHeader(title: ' Metrics ');
		local String is ccPart: if({ ccMs >= 0 }, { " · cc {{ccMs}}" }, { '' });
		local String is timeLine: "time: completed {{formatCompletedTime()}} · {{totalMs}}ms ({{formatDuration(totalMs: totalMs)}})";
		local String is breakdownLine: "load: {{loadMs}} · check {{checkMs}} · gen {{genMs}}{{ccPart}}";
		local Int is avgMb: avgMemKb / 1024;
		local Int is peakMb: peakKb / 1024;
		local String is memLine: "memory: {{avgMb}} MB avg · {{peakMb}} MB peak";
		local String is cpuLine: "cpu: {{avgCpuPct}}% avg · {{peakCpuPct}}% peak";
		emitBoxLine(text: timeLine, fgCode: 250);
		emitBoxLine(text: breakdownLine, fgCode: 250);
		if { binKb >= 0 } then {
			emitBoxLine(text: formatBinarySize(binBytes: binKb), fgCode: 250);
		}
		emitBoxLine(text: memLine, fgCode: 250);
		emitBoxLine(text: cpuLine, fgCode: 250);
		Output:line(text: ruleLine(leftCap: '╰', rightCap: '╯', title: '', fgCode: 240, bgCode: 240, borderCode: 240));
	}
}
