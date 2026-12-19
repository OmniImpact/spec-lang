#! Package specifide:util
#! Background [IDebugSessionPort] adapter wrapping [base:tooling:debug:DapClient].

## Runs a native DAP session (`gdb -i dap` / `lldb-dap`) off the UI thread with generation-guarded teardown.
Class of IDebugSessionPort is DapSessionAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Defer(), as Process(), SpinLock]],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapVariable]],
		['specifide', 'coordinator', 'interfaces', [IDebugSessionPort, IIdeHost, NoOpIdeHost]],
		['specifide', 'model', DebugSnapshot]
	];

	local Function is spawnTask: local Function(Function is _task){};
	local IIdeHost is host: NoOpIdeHost();
	local Boolean is hasSpawner: false;
	local SpinLock is lock: ();
	local Int is sessionGen: 0;
	local Boolean is active: false;
	local Array of String is cmdQueue: Array();
	local Array of Int is cmdIntQueue: Array();
	local Map of Array of Int is pendingBreakpoints: Map();
	local Boolean is bpDirty: false;
	local Array of String is pendingWatches: Array();
	local Array of DebugSnapshot is snapQueue: Array();

	## Initializes [DapSessionAdapter] with task scheduler [spawnTask], UI [host], and [enableWorker] toggle.
	replace Function is init(
		Function is spawnTask: local Function(Function is _task){},
		IIdeHost is host: NoOpIdeHost(),
		Boolean is enableWorker: false
	){
		:spawnTask: spawnTask;
		:host: host;
		hasSpawner: enableWorker;
	}

	local Function of Map of Array of Int is cloneBpMap(Map of Array of Int is src){
		local Map of Array of Int is out: Map();
		local Array of String is keys: src:keys();
		times keys:length() { (Int is i)
			local String is k: keys:get(index: i);
			local Array of Int is arr: src:get(key: k, default: Array());
			local Array of Int is copy: Array();
			times arr:length() { (Int is j)
				copy:add(item: arr:get(index: j));
			}
			out:set(key: k, value: copy);
		}
		return out;
	}

	local Function of Array of String is cloneStrArray(Array of String is src){
		local Array of String is out: Array();
		times src:length() { (Int is i)
			out:add(item: src:get(index: i));
		}
		return out;
	}

	local Function is enqueueSnap(DebugSnapshot is snap){
		lock:lock();
		snapQueue:add(item: snap);
		lock:unlock();
	}

	local Function is enqueueCmd(String is cmd, Int is arg: 0){
		lock:lock();
		if { active } then {
			cmdQueue:add(item: cmd);
			cmdIntQueue:add(item: arg);
		}
		lock:unlock();
	}

	local Function is applyBreakpoints(DapClient is client, Map of Array of Int is bpMap, IIdeHost is wHost){
		local Map of Array of Int is verifiedMap: Map();
		local Array of String is files: bpMap:keys();
		times files:length() { (Int is i)
			local String is f: files:get(index: i);
			local Array of Int is lines: bpMap:get(key: f, default: Array());
			local Array of Int is verified: client:setBreakpoints(file: f, lines: lines);
			verifiedMap:set(key: f, value: verified);
		}
		enqueueSnap(snap: DebugSnapshot(eventType: 'breakpoints', ok: true, verifiedBreakpoints: verifiedMap));
		wHost:requestUiRedraw();
	}

	local Function of Array of String is evaluateWatches(DapClient is client, Int is frameId){
		lock:lock();
		local Array of String is exprs: cloneStrArray(src: pendingWatches);
		lock:unlock();
		local Array of String is out: Array();
		times exprs:length() { (Int is i)
			local String is expr: exprs:get(index: i);
			local String is res: client:evaluate(expr: expr, frameId: frameId);
			if { res == '' && client:lastError != '' } then {
				out:add(item: "<error: {{client:lastError}}>");
			} else if { res == '' } then {
				out:add(item: '<unavailable>');
			} else {
				out:add(item: res);
			}
		}
		return out;
	}

	local Function of DebugSnapshot is buildStopSnapshot(
		DapClient is client,
		Int is threadId,
		String is reason,
		String is description,
		Int is frameIdx
	){
		local Array of DapFrame is frames: client:stackTrace(threadId: threadId);
		local Int is sel: frameIdx;
		if { sel < 0 || sel >= frames:length() } then { sel: 0; }
		local Array of DapVariable is locals: Array();
		local Array of String is wResults: Array();
		local String is actFile: '';
		local Int is actLine: 0;
		if { frames:length() > 0 } then {
			local DapFrame is f: frames:get(index: sel);
			actFile: f:file;
			actLine: f:line;
			locals: client:locals(frameId: f:id);
			wResults: evaluateWatches(client: client, frameId: f:id);
		}
		return DebugSnapshot(
			eventType: 'stopped',
			ok: true,
			stopped: true,
			threadId: threadId,
			reason: reason,
			description: description,
			selectedFrameIdx: sel,
			activeFile: actFile,
			activeLine: actLine,
			outputText: client:lastOutput,
			frames: frames,
			locals: locals,
			watchResults: wResults
		);
	}

	local Function of String is takeNextCmd(){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		if { cmdQueue:length() == 0 } then { return ''; }
		local String is cmd: cmdQueue:get(index: 0);
		cmdQueue:removeAt(index: 0);
		return cmd;
	}

	local Function of Int is takeNextCmdInt(){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		if { cmdIntQueue:length() == 0 } then { return 0; }
		local Int is val: cmdIntQueue:get(index: 0);
		cmdIntQueue:removeAt(index: 0);
		return val;
	}

	replace Function of Boolean is startSession(
		String is program,
		Array of String is args,
		String is cwd,
		Map of Array of Int is breakpoints,
		Boolean is stopAtEntry: false
	){
		stop();
		lock:lock();
		sessionGen: sessionGen + 1;
		local Int is myGen: sessionGen;
		active: true;
		cmdQueue: Array();
		cmdIntQueue: Array();
		pendingBreakpoints: cloneBpMap(src: breakpoints);
		bpDirty: false;
		lock:unlock();

		if { !hasSpawner } then { return true; }
		local >>DapSessionAdapter<< is selfQ: ();
		selfQ:push(item: :);
		local >>IIdeHost<< is hostQ: ();
		hostQ:push(item: host);
		local Array of String is argsCopy: cloneStrArray(src: args);
		local Map of Array of Int is initBps: cloneBpMap(src: breakpoints);
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local DapSessionAdapter is selfRef: selfQ:pop(default: DapSessionAdapter());
			local IIdeHost is wHost: hostQ:pop(default: NoOpIdeHost());
			selfRef:runWorker(
				myGen: myGen,
				program: program,
				args: argsCopy,
				cwd: cwd,
				initBps: initBps,
				stopAtEntry: stopAtEntry,
				wHost: wHost
			);
		});
		return true;
	}

	local Function is handleStopOrExit(DapClient is client, DapStopEvent is ev, IIdeHost is wHost){
		if { ev:exited } then {
			enqueueSnap(snap: DebugSnapshot(
				eventType: 'exited',
				ok: true,
				exited: true,
				reason: ev:reason,
				exitCode: ev:exitCode,
				outputText: client:lastOutput
			));
			wHost:requestUiRedraw();
			return;
		}
		if { ev:stopped } then {
			local Int is tid: if({ ev:threadId > 0 }, { ev:threadId }, { client:lastThreadId });
			enqueueSnap(snap: buildStopSnapshot(
				client: client,
				threadId: tid,
				reason: ev:reason,
				description: ev:description,
				frameIdx: 0
			));
			wHost:requestUiRedraw();
		}
	}

	local Function of Boolean is handlePausedCmd(
		DapClient is client,
		String is cmd,
		Int is argInt,
		Int is activeTid,
		Int is selFrame,
		IIdeHost is wHost
	){
		if { cmd:startsWith(prefix: 'frame:') } then {
			enqueueSnap(snap: buildStopSnapshot(client: client, threadId: activeTid, reason: 'frame', description: '', frameIdx: argInt));
			wHost:requestUiRedraw();
			return true;
		}
		if { cmd:startsWith(prefix: 'expand:') } then {
			local String is parentExpr: cmd:substring(start: 7, end: cmd:length());
			local Array of DapFrame is frames: client:stackTrace(threadId: activeTid);
			local Int is fIdx: if({ selFrame >= 0 && selFrame < frames:length() }, { selFrame }, { 0 });
			local Int is fid: if({ frames:length() > 0 }, { frames:get(index: fIdx):id }, { -1 });
			local Array of DapVariable is children: client:expandVariable(variablesReference: argInt, frameId: fid, parentExpr: parentExpr);
			enqueueSnap(snap: DebugSnapshot(eventType: 'expand', ok: true, expandedRef: argInt, expandedVars: children));
			wHost:requestUiRedraw();
			return true;
		}
		if { cmd:startsWith(prefix: 'eval:') } then {
			local String is expr: cmd:substring(start: 5, end: cmd:length());
			local Array of DapFrame is frames: client:stackTrace(threadId: activeTid);
			local Int is fIdx: if({ selFrame >= 0 && selFrame < frames:length() }, { selFrame }, { 0 });
			local Int is fid: if({ frames:length() > 0 }, { frames:get(index: fIdx):id }, { 0 });
			local String is res: client:evaluate(expr: expr, frameId: fid);
			if { res == '' && client:lastError != '' } then {
				res: "Error: {{client:lastError}}";
			} else if { res == '' } then {
				res: client:evaluateRepl(expr: expr, frameId: fid);
			}
			enqueueSnap(snap: DebugSnapshot(eventType: 'eval', ok: true, evalResult: res));
			wHost:requestUiRedraw();
			return true;
		}
		if { cmd == 'watches' } then {
			local Array of DapFrame is frames: client:stackTrace(threadId: activeTid);
			local Int is fIdx: if({ selFrame >= 0 && selFrame < frames:length() }, { selFrame }, { 0 });
			local Int is fid: if({ frames:length() > 0 }, { frames:get(index: fIdx):id }, { 0 });
			local Array of String is wr: evaluateWatches(client: client, frameId: fid);
			enqueueSnap(snap: DebugSnapshot(eventType: 'watches', ok: true, watchResults: wr));
			wHost:requestUiRedraw();
			return true;
		}
		if { cmd == 'continue' } then { client:continueExec(threadId: activeTid); return false; }
		if { cmd == 'next' } then { client:next(threadId: activeTid); return false; }
		if { cmd == 'stepIn' } then { client:stepIn(threadId: activeTid); return false; }
		if { cmd == 'stepOut' } then { client:stepOut(threadId: activeTid); return false; }
		return true;
	}

	local Function is runWorker(
		Int is myGen,
		String is program,
		Array of String is args,
		String is cwd,
		Map of Array of Int is initBps,
		Boolean is stopAtEntry,
		IIdeHost is wHost
	){
		local DapClient is client: ();
		if { !client:start(cwd: cwd) } then {
			finishWorker(myGen: myGen, client: client, wHost: wHost, err: "Failed to start DAP adapter ({{client:lastError}}).");
			return;
		}
		if { !client:initialize() } then {
			finishWorker(myGen: myGen, client: client, wHost: wHost, err: "DAP initialize failed: {{client:lastError}}");
			return;
		}
		if { !client:launch(program: program, args: args, cwd: cwd, stopAtEntry: stopAtEntry) } then {
			finishWorker(myGen: myGen, client: client, wHost: wHost, err: "DAP launch failed for '{{program}}'.");
			return;
		}
		applyBreakpoints(client: client, bpMap: initBps, wHost: wHost);
		if { !client:configurationDone() } then {
			finishWorker(myGen: myGen, client: client, wHost: wHost, err: "DAP configurationDone failed: {{client:lastError}}");
			return;
		}

		local Int is activeTid: 1;
		local Int is selFrame: 0;
		local Boolean is isPaused: false;
		local Boolean is keepGoing: true;
		while { keepGoing } {
			lock:lock();
			local Boolean is ours: sessionGen == myGen && active;
			local Boolean is needBp: ours && bpDirty;
			local Map of Array of Int is nextBps: if({ needBp }, { cloneBpMap(src: pendingBreakpoints) }, { Map() });
			if { needBp } then { bpDirty: false; }
			lock:unlock();
			if { !ours } then {
				keepGoing: false;
			} else {
				if { needBp } then { applyBreakpoints(client: client, bpMap: nextBps, wHost: wHost); }
				if { !isPaused } then {
					local DapStopEvent is ev: client:pollStop();
					if { ev:exited } then {
						handleStopOrExit(client: client, ev: ev, wHost: wHost);
						keepGoing: false;
					} else if { ev:stopped } then {
						activeTid: if({ ev:threadId > 0 }, { ev:threadId }, { client:lastThreadId });
						selFrame: 0;
						isPaused: true;
						handleStopOrExit(client: client, ev: ev, wHost: wHost);
					}
				}
				if { keepGoing } then {
					local String is cmd: takeNextCmd();
					if { cmd == '' } then {
						Process:sleep(milliseconds: 15);
					} else {
						local Int is argInt: takeNextCmdInt();
						if { cmd == 'stop' } then {
							keepGoing: false;
						} else if { isPaused } then {
							selFrame: nextFrameForCmd(cmd: cmd, argInt: argInt, curFrame: selFrame);
							isPaused: handlePausedCmd(client: client, cmd: cmd, argInt: argInt, activeTid: activeTid, selFrame: selFrame, wHost: wHost);
						}
					}
				}
			}
		}
		finishWorker(myGen: myGen, client: client, wHost: wHost, err: '');
	}

	local Function of Int is nextFrameForCmd(String is cmd, Int is argInt, Int is curFrame){
		if { cmd:startsWith(prefix: 'frame:') } then { return argInt; }
		return curFrame;
	}

	local Function is finishWorker(Int is myGen, DapClient is client, IIdeHost is wHost, String is err){
		client:close();
		lock:lock();
		if { sessionGen == myGen } then {
			active: false;
		}
		lock:unlock();
		if { err != '' } then {
			enqueueSnap(snap: DebugSnapshot(eventType: 'error', ok: false, exited: true, error: err));
		}
		wHost:requestUiRedraw();
	}

	replace Function is syncBreakpoints(Map of Array of Int is breakpoints){
		lock:lock();
		pendingBreakpoints: cloneBpMap(src: breakpoints);
		bpDirty: true;
		lock:unlock();
	}

	replace Function is syncWatches(Array of String is watches){
		lock:lock();
		pendingWatches: cloneStrArray(src: watches);
		if { active } then {
			cmdQueue:add(item: 'watches');
			cmdIntQueue:add(item: 0);
		}
		lock:unlock();
	}

	replace Function is continueExec(){ enqueueCmd(cmd: 'continue'); }
	replace Function is stepOver(){ enqueueCmd(cmd: 'next'); }
	replace Function is stepIn(){ enqueueCmd(cmd: 'stepIn'); }
	replace Function is stepOut(){ enqueueCmd(cmd: 'stepOut'); }
	replace Function is selectFrame(Int is index){ enqueueCmd(cmd: 'frame:sel', arg: index); }
	replace Function is expandVariable(Int is variablesReference, String is parentExpr){ enqueueCmd(cmd: "expand:{{parentExpr}}", arg: variablesReference); }
	replace Function is evaluateExpr(String is expr){ enqueueCmd(cmd: "eval:{{expr}}"); }

	replace Function is stop(){
		lock:lock();
		sessionGen: sessionGen + 1;
		if { active } then {
			cmdQueue:add(item: 'stop');
			cmdIntQueue:add(item: 0);
			active: false;
		}
		lock:unlock();
	}

	replace Function of Boolean is isActive(){
		lock:lock();
		local Boolean is r: active;
		lock:unlock();
		return r;
	}

	replace Function of Array of DebugSnapshot is drainSnapshots(){
		local Array of DebugSnapshot is out: Array();
		lock:lock();
		times snapQueue:length() { (Int is i)
			out:add(item: snapQueue:get(index: i));
		}
		snapQueue:clear();
		lock:unlock();
		return out;
	}
}
