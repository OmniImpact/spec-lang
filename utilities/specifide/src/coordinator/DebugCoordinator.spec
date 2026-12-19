#! Package specifide:coordinator
#! Feature coordinator driving the split-pane `Debug` tab: stack, expandable variables, breakpoints, watches, and logs.

## Implements [IDebugCoordinator] over [IDebugSessionPort] and [IIdeHost].
Class of IDebugCoordinator is DebugCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'tooling', 'debug', [DapFrame, DapVariable]],
		['specifide', 'coordinator', 'interfaces', [
			IDebugCoordinator, IDebugSessionPort, IIdeHost, NoOpDebugSessionPort, NoOpIdeHost
		]],
		['specifide', 'model', [BuildLaunchPlan, DebugSnapshot]],
		['specifide', 'util', [IdePaths, IdeStrings]]
	];

	local IDebugSessionPort is session: NoOpDebugSessionPort();
	local IIdeHost is host: NoOpIdeHost();
	local Function(String, Int) is onJumpToLocationCb: local Function(String is _file, Int is _line){};
	local Function() is onClearHighlightCb: local Function(){};
	local Function() is onBreakpointsChangedCb: local Function(){};
	local Function() is onDebugStateChangedCb: local Function(){};

	local Map of Array of Int is breakpoints: Map();
	local Map of Array of Int is verifiedBps: Map();
	local Array of String is bpFiles: Array();
	local Array of Int is bpLines: Array();
	local Int is selBpIdx: -1;

	local Array of DapFrame is curFrames: Array();
	local Array of DapVariable is rootVars: Array();
	local Map of Array of DapVariable is expandedMap: Map();
	local Array of String is varRowExprs: Array();
	local Array of Int is varRowRefs: Array();

	local Array of String is watches: Array();
	local Array of String is watchValues: Array();
	local Int is selWatchIdx: -1;

	local String is activeFile: '';
	local Int is activeLine: 0;
	local String is evalExpr: '';

	local BoolEmitter is runningEm: (initial: false);
	local BoolEmitter is pausedEm: (initial: false);
	local TextEmitter is statusEm: (initial: IdeStrings:DEBUG_STATUS_IDLE);
	local TextEmitter is locationEm: (initial: '');
	local ListEmitter of Array of String is stackRowsEm: (initial: []);
	local IntEmitter is activeFrameIdxEm: (initial: 0);
	local ListEmitter of Array of String is varRowsEm: (initial: []);
	local ListEmitter of Array of String is bpRowsEm: (initial: []);
	local BoolEmitter is hasBpEm: (initial: false);
	local ListEmitter of Array of String is watchRowsEm: (initial: []);
	local TextEmitter is consoleEm: (initial: '');
	local TextEmitter is adapterLogEm: (initial: '');
	local TextEmitter is evalExprEm: (initial: '');
	local TextEmitter is evalResultEm: (initial: '');

	## Initializes [DebugCoordinator] with [session], [host], and editor synchronization callbacks.
	replace Function is init(
		IDebugSessionPort is session: NoOpDebugSessionPort(),
		IIdeHost is host: NoOpIdeHost(),
		Function(String, Int) is onJumpToLocation: local Function(String is _file, Int is _line){},
		Function() is onClearHighlight: local Function(){},
		Function() is onBreakpointsChanged: local Function(){},
		Function() is onDebugStateChanged: local Function(){}
	){
		:session: session;
		:host: host;
		onJumpToLocationCb: onJumpToLocation;
		onClearHighlightCb: onClearHighlight;
		onBreakpointsChangedCb: onBreakpointsChanged;
		onDebugStateChangedCb: onDebugStateChanged;
	}

	## Stops any active session and releases callbacks during teardown.
	Function is destroy(){
		session:stop();
		host: NoOpIdeHost();
		onJumpToLocationCb: local Function(String is _file, Int is _line){};
		onClearHighlightCb: local Function(){};
		onBreakpointsChangedCb: local Function(){};
		onDebugStateChangedCb: local Function(){};
	}

	local Function of Int is lastColonIndex(String is s){
		local Int is last: -1;
		times s:length() { (Int is idx)
			if { s:substring(start: idx, end: idx + 1) == ':' } then { last: idx; }
		}
		return last;
	}

	## Loads persisted `<file>:<line>` breakpoints and watch expressions for the opened project.
	Function is loadPersistedState(Array of String is bpSpecs, Array of String is savedWatches){
		breakpoints: Map();
		verifiedBps: Map();
		times bpSpecs:length() { (Int is i)
			local String is spec: bpSpecs:get(index: i):trim();
			local Int is colon: lastColonIndex(s: spec);
			if { colon > 0 && colon + 1 < spec:length() } then {
				local String is f: spec:substring(start: 0, end: colon);
				local Int is ln: spec:substring(start: colon + 1, end: spec:length()):parseInt(default: 0);
				if { ln > 0 } then {
					if { !breakpoints:has(key: f) } then {
						breakpoints:set(key: f, value: Array([ln]));
					} else {
						breakpoints:get(key: f, default: Array()):add(item: ln);
					}
				}
			}
		}
		watches: Array();
		watchValues: Array();
		times savedWatches:length() { (Int is i)
			local String is w: savedWatches:get(index: i):trim();
			if { w != '' } then {
				watches:add(item: w);
				watchValues:add(item: '—');
			}
		}
		rebuildBreakpointLists();
		rebuildWatchRows();
		onBreakpointsChangedCb();
	}

	## Exports current breakpoints as `<file>:<line>` strings for persistence.
	Function of Array of String is exportBreakpointSpecs(){
		local Array of String is out: Array();
		times bpFiles:length() { (Int is i)
			out:add(item: "{{bpFiles:get(index: i)}}:{{bpLines:get(index: i)}}");
		}
		return out;
	}

	## Exports current watch expressions for persistence.
	Function of Array of String is exportWatches(){
		local Array of String is out: Array();
		times watches:length() { (Int is i)
			out:add(item: watches:get(index: i));
		}
		return out;
	}

	replace Function of BoolEmitter is running(){ runningEm }
	replace Function of BoolEmitter is paused(){ pausedEm }
	replace Function of TextEmitter is statusText(){ statusEm }
	replace Function of TextEmitter is locationText(){ locationEm }
	replace Function of ListEmitter of Array of String is stackRows(){ stackRowsEm }
	replace Function of IntEmitter is activeFrameIndex(){ activeFrameIdxEm }
	replace Function of ListEmitter of Array of String is varRows(){ varRowsEm }
	replace Function of ListEmitter of Array of String is bpRows(){ bpRowsEm }
	replace Function of BoolEmitter is hasBreakpoints(){ hasBpEm }
	replace Function of ListEmitter of Array of String is watchRows(){ watchRowsEm }
	replace Function of TextEmitter is consoleText(){ consoleEm }
	replace Function of TextEmitter is adapterLogText(){ adapterLogEm }
	replace Function of TextEmitter is evalExprText(){ evalExprEm }
	replace Function of TextEmitter is evalResultText(){ evalResultEm }

	## Formats a C-mangled Spec symbol (e.g. `Foo_bar` -> `Foo:bar()`).
	held local Function of String is formatFrameSymbol(String is raw){
		if { raw == '' } then { return '<unknown>'; }
		if { raw == 'main' || raw:contains(needle: ':') } then { return raw; }
		local Int is us: raw:indexOf(search: '_');
		if { us > 0 && us + 1 < raw:length() && !raw:startsWith(prefix: '_') } then {
			return "{{raw:substring(start: 0, end: us)}}:{{raw:substring(start: us + 1, end: raw:length())}}()";
		}
		return raw;
	}

	held local Function of String is formatShortLoc(String is file, Int is line){
		if { file == '' } then { return ''; }
		local String is base: IdePaths:baseName(path: file);
		if { line > 0 } then { return "{{base}}:{{line}}"; }
		return base;
	}

	local Function of Boolean is isAdapterNoise(String is line){
		local String is t: line:trim();
		return t:startsWith(prefix: '[New Thread ')
			|| t:startsWith(prefix: '[Thread ')
			|| t:startsWith(prefix: 'Breakpoint ')
			|| t:startsWith(prefix: 'No source file named ')
			|| t:startsWith(prefix: 'Make breakpoint pending');
	}

	local Function is splitAndEmitOutput(String is rawOutput){
		if { rawOutput == '' } then { return; }
		local Array of String is appLines: Array();
		local Array of String is gdbLines: Array();
		local Array of String is rawLines: rawOutput:lines();
		times rawLines:length() { (Int is i)
			local String is ln: rawLines:get(index: i);
			if { isAdapterNoise(line: ln) } then {
				gdbLines:add(item: ln);
			} else if { ln:trim() != '' } then {
				appLines:add(item: ln);
			}
		}
		consoleEm:emit(value: appLines:join(separator: "\n"));
		adapterLogEm:emit(value: gdbLines:join(separator: "\n"));
	}

	local Function of Boolean is isBpVerified(String is file, Int is line){
		if { !verifiedBps:has(key: file) } then { return false; }
		local Array of Int is arr: verifiedBps:get(key: file, default: Array());
		times arr:length() { (Int is i)
			if { arr:get(index: i) == line } then { return true; }
		}
		return false;
	}

	## Returns the active source line breakpoints for [file] (1-based line numbers).
	Function of Array of Int is breakpointsForFile(String is file){
		if { file == '' || !breakpoints:has(key: file) } then { return Array(); }
		return breakpoints:get(key: file, default: Array());
	}

	## Marks the debug status as building with `--debug` before launching the adapter.
	Function is markBuilding(){
		statusEm:emit(value: IdeStrings:DEBUG_STATUS_BUILDING);
		host:requestUiRedraw();
	}

	## Starts a DAP debugging session for the built binary described by [plan].
	Function is startPlan(BuildLaunchPlan is plan){
		if { plan:binaryPath:trim() == '' } then {
			statusEm:emit(value: 'No debug binary available to launch.');
			runningEm:emit(value: false);
			pausedEm:emit(value: false);
			host:requestUiRedraw();
			return;
		}
		curFrames: Array();
		rootVars: Array();
		expandedMap: Map();
		verifiedBps: Map();
		consoleEm:emit(value: '');
		adapterLogEm:emit(value: '');
		evalResultEm:emit(value: '');
		stackRowsEm:emit(value: []);
		varRowsEm:emit(value: []);
		locationEm:emit(value: '');
		statusEm:emit(value: IdeStrings:DEBUG_STATUS_STARTING);
		pausedEm:emit(value: false);
		rebuildBreakpointLists();

		local Boolean is ok: session:startSession(
			program: plan:binaryPath,
			args: plan:programArgs,
			cwd: plan:workingDir,
			breakpoints: breakpoints,
			stopAtEntry: bpFiles:length() == 0
		);
		runningEm:emit(value: ok);
		if { ok && watches:length() > 0 } then {
			session:syncWatches(watches: watches);
		}
		if { !ok } then {
			statusEm:emit(value: 'Failed to launch debug session.');
		}
		host:requestUiRedraw();
	}

	local Function is rebuildBreakpointLists(){
		bpFiles: Array();
		bpLines: Array();
		local [Array of String] is rows: [];
		local Array of String is files: breakpoints:keys();
		times files:length() { (Int is fi)
			local String is f: files:get(index: fi);
			local Array of Int is arr: breakpoints:get(key: f, default: Array());
			times arr:length() { (Int is li)
				local Int is ln: arr:get(index: li);
				bpFiles:add(item: f);
				bpLines:add(item: ln);
				local String is stateTxt: if({ !runningEm:current() }, { 'Set' }, {
					if({ isBpVerified(file: f, line: ln) }, { '● Verified' }, { '○ Pending' })
				});
				rows:push(item: Array([stateTxt, DebugCoordinator:formatShortLoc(file: f, line: ln)]));
			}
		}
		bpRowsEm:emit(value: rows);
		hasBpEm:emit(value: bpFiles:length() > 0);
	}

	local Function is rebuildWatchRows(){
		local [Array of String] is rows: [];
		times watches:length() { (Int is i)
			local String is expr: watches:get(index: i);
			local String is val: if({ i < watchValues:length() }, { watchValues:get(index: i) }, { '—' });
			rows:push(item: Array([expr, val]));
		}
		watchRowsEm:emit(value: rows);
	}

	local Function is appendVarRows([Array of String] is rows, Array of DapVariable is vars, String is indent, String is parentExpr){
		times vars:length() { (Int is i)
			local DapVariable is v: vars:get(index: i);
			local String is key: "{{v:variablesReference}}";
			local Boolean is isExp: v:variablesReference > 0 && expandedMap:has(key: key);
			local String is marker: if({ v:variablesReference > 0 }, { if({ isExp }, { '▾ ' }, { '▸ ' }) }, { '  ' });
			local String is expr: if({ parentExpr != '' }, { "{{parentExpr}}->{{v:name}}" }, { v:name });
			rows:push(item: Array(["{{indent}}{{marker}}{{v:name}}", v:typeName, v:value]));
			varRowExprs:add(item: expr);
			varRowRefs:add(item: v:variablesReference);
			if { isExp } then {
				local Array of DapVariable is children: expandedMap:get(key: key, default: Array());
				appendVarRows(rows: rows, vars: children, indent: "{{indent}}  ", parentExpr: expr);
			}
		}
	}

	local Function is rebuildVarRows(){
		local [Array of String] is rows: [];
		varRowExprs: Array();
		varRowRefs: Array();
		appendVarRows(rows: rows, vars: rootVars, indent: '', parentExpr: '');
		varRowsEm:emit(value: rows);
	}

	## Toggles a 1-based line breakpoint on [file]:[line] and syncs to any active session.
	Function is toggleBreakpoint(String is file, Int is line){
		if { file == '' || line <= 0 } then { return; }
		if { !breakpoints:has(key: file) } then {
			breakpoints:set(key: file, value: Array([line]));
		} else {
			local Array of Int is arr: breakpoints:get(key: file, default: Array());
			local Int is found: -1;
			times arr:length() { (Int is i)
				if { arr:get(index: i) == line } then { found: i; }
			}
			if { found >= 0 } then {
				arr:removeAt(index: found);
				if { arr:length() == 0 } then {
					breakpoints:remove(key: file);
				}
			} else {
				arr:add(item: line);
			}
		}
		rebuildBreakpointLists();
		if { runningEm:current() } then {
			session:syncBreakpoints(breakpoints: breakpoints);
		}
		onBreakpointsChangedCb();
		onDebugStateChangedCb();
		host:requestUiRedraw();
	}

	replace Function is selectBreakpointAt(Int is index){
		if { index < 0 || index >= bpFiles:length() } then { return; }
		selBpIdx: index;
		onJumpToLocationCb(bpFiles:get(index: index), bpLines:get(index: index));
		host:requestUiRedraw();
	}

	replace Function is markSelectedBreakpoint(Int is index){
		selBpIdx: index;
	}

	replace Function is removeSelectedBreakpoint(){
		if { selBpIdx < 0 || selBpIdx >= bpFiles:length() } then { return; }
		local Int is target: selBpIdx;
		selBpIdx: -1;
		toggleBreakpoint(file: bpFiles:get(index: target), line: bpLines:get(index: target));
	}

	replace Function is clearBreakpoints(){
		breakpoints: Map();
		verifiedBps: Map();
		selBpIdx: -1;
		rebuildBreakpointLists();
		if { runningEm:current() } then {
			session:syncBreakpoints(breakpoints: breakpoints);
		}
		onBreakpointsChangedCb();
		onDebugStateChangedCb();
		host:requestUiRedraw();
	}

	replace Function is continueExec(){
		if { !runningEm:current() } then { return; }
		pausedEm:emit(value: false);
		statusEm:emit(value: IdeStrings:DEBUG_STATUS_RUNNING);
		onClearHighlightCb();
		session:continueExec();
		host:requestUiRedraw();
	}

	replace Function is stepOver(){
		if { !runningEm:current() } then { return; }
		pausedEm:emit(value: false);
		statusEm:emit(value: IdeStrings:DEBUG_STATUS_RUNNING);
		session:stepOver();
		host:requestUiRedraw();
	}

	replace Function is stepIn(){
		if { !runningEm:current() } then { return; }
		pausedEm:emit(value: false);
		statusEm:emit(value: IdeStrings:DEBUG_STATUS_RUNNING);
		session:stepIn();
		host:requestUiRedraw();
	}

	replace Function is stepOut(){
		if { !runningEm:current() } then { return; }
		pausedEm:emit(value: false);
		statusEm:emit(value: IdeStrings:DEBUG_STATUS_RUNNING);
		session:stepOut();
		host:requestUiRedraw();
	}

	replace Function is stopSession(){
		session:stop();
		runningEm:emit(value: false);
		pausedEm:emit(value: false);
		activeFile: '';
		activeLine: 0;
		locationEm:emit(value: '');
		statusEm:emit(value: IdeStrings:DEBUG_STATUS_STOPPED);
		verifiedBps: Map();
		rebuildBreakpointLists();
		onClearHighlightCb();
		host:requestUiRedraw();
	}

	replace Function is clearOutput(){
		consoleEm:emit(value: '');
		adapterLogEm:emit(value: '');
		host:requestUiRedraw();
	}

	replace Function is selectFrameAt(Int is index){
		if { index < 0 || index >= curFrames:length() } then { return; }
		activeFrameIdxEm:emit(value: index);
		local DapFrame is f: curFrames:get(index: index);
		if { f:file != '' && f:line > 0 } then {
			activeFile: f:file;
			activeLine: f:line;
			locationEm:emit(value: DebugCoordinator:formatShortLoc(file: f:file, line: f:line));
			onJumpToLocationCb(f:file, f:line);
		}
		expandedMap: Map();
		session:selectFrame(index: index);
		host:requestUiRedraw();
	}

	replace Function is toggleVariableAt(Int is index){
		if { index < 0 || index >= varRowRefs:length() } then { return; }
		local Int is ref: varRowRefs:get(index: index);
		if { ref <= 0 } then { return; }
		local String is key: "{{ref}}";
		if { expandedMap:has(key: key) } then {
			expandedMap:remove(key: key);
			rebuildVarRows();
			host:requestUiRedraw();
			return;
		}
		session:expandVariable(variablesReference: ref, parentExpr: varRowExprs:get(index: index));
		host:requestUiRedraw();
	}

	replace Function is setEvalExpr(String is expr){
		evalExpr: expr;
		evalExprEm:emit(value: expr);
	}

	replace Function is evaluateExpr(){
		local String is trimmed: evalExpr:trim();
		if { trimmed == '' || !runningEm:current() } then { return; }
		session:evaluateExpr(expr: trimmed);
		host:requestUiRedraw();
	}

	replace Function is addWatchFromInput(){
		local String is trimmed: evalExpr:trim();
		if { trimmed == '' } then { return; }
		watches:add(item: trimmed);
		watchValues:add(item: '—');
		rebuildWatchRows();
		if { runningEm:current() } then {
			session:syncWatches(watches: watches);
		}
		onDebugStateChangedCb();
		host:requestUiRedraw();
	}

	replace Function is markSelectedWatch(Int is index){
		selWatchIdx: index;
	}

	replace Function is removeSelectedWatch(){
		if { selWatchIdx < 0 || selWatchIdx >= watches:length() } then { return; }
		watches:removeAt(index: selWatchIdx);
		if { selWatchIdx < watchValues:length() } then {
			watchValues:removeAt(index: selWatchIdx);
		}
		selWatchIdx: -1;
		rebuildWatchRows();
		if { runningEm:current() } then {
			session:syncWatches(watches: watches);
		}
		onDebugStateChangedCb();
		host:requestUiRedraw();
	}

	local Function is applyStopSnapshot(DebugSnapshot is snap){
		runningEm:emit(value: true);
		pausedEm:emit(value: true);
		local String is r: if({ snap:reason != '' }, { snap:reason }, { 'paused' });
		statusEm:emit(value: "Paused ({{r}})");
		curFrames: snap:frames;
		local [Array of String] is sRows: [];
		times curFrames:length() { (Int is i)
			local DapFrame is f: curFrames:get(index: i);
			sRows:push(item: Array([
				"#{{i}}",
				DebugCoordinator:formatFrameSymbol(raw: f:name),
				DebugCoordinator:formatShortLoc(file: f:file, line: f:line)
			]));
		}
		stackRowsEm:emit(value: sRows);
		activeFrameIdxEm:emit(value: snap:selectedFrameIdx);

		rootVars: snap:locals;
		expandedMap: Map();
		rebuildVarRows();

		watchValues: snap:watchResults;
		rebuildWatchRows();

		if { snap:activeFile != '' && snap:activeLine > 0 } then {
			activeFile: snap:activeFile;
			activeLine: snap:activeLine;
			locationEm:emit(value: DebugCoordinator:formatShortLoc(file: snap:activeFile, line: snap:activeLine));
			onJumpToLocationCb(snap:activeFile, snap:activeLine);
		}
		splitAndEmitOutput(rawOutput: snap:outputText);
	}

	## Returns the currently paused source file path, or `''` when not paused.
	Function of String is currentActiveFile(){ return activeFile; }

	## Returns the currently paused 1-based line number, or `0` when not paused.
	Function of Int is currentActiveLine(){ return activeLine; }

	## Drains queued [DebugSnapshot]s from the background DAP worker onto the UI thread.
	Function is pollSnapshots(){
		local Array of DebugSnapshot is batch: session:drainSnapshots();
		if { batch:length() == 0 } then { return; }
		times batch:length() { (Int is i)
			local DebugSnapshot is snap: batch:get(index: i);
			if { snap:eventType == 'stopped' } then {
				applyStopSnapshot(snap: snap);
			} else if { snap:eventType == 'breakpoints' } then {
				verifiedBps: snap:verifiedBreakpoints;
				rebuildBreakpointLists();
			} else if { snap:eventType == 'expand' } then {
				expandedMap:set(key: "{{snap:expandedRef}}", value: snap:expandedVars);
				rebuildVarRows();
			} else if { snap:eventType == 'watches' } then {
				watchValues: snap:watchResults;
				rebuildWatchRows();
			} else if { snap:eventType == 'eval' } then {
				evalResultEm:emit(value: snap:evalResult);
			} else if { snap:eventType == 'exited' || snap:eventType == 'error' } then {
				runningEm:emit(value: false);
				pausedEm:emit(value: false);
				activeFile: '';
				activeLine: 0;
				locationEm:emit(value: '');
				verifiedBps: Map();
				rebuildBreakpointLists();
				splitAndEmitOutput(rawOutput: snap:outputText);
				if { snap:eventType == 'error' && snap:error != '' } then {
					statusEm:emit(value: "Debug error: {{snap:error}}");
				} else {
					statusEm:emit(value: "Exited (code {{snap:exitCode}})");
				}
				onClearHighlightCb();
			}
		}
		host:requestUiRedraw();
	}
}
