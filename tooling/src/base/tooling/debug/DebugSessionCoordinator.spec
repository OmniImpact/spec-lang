#! Package base:tooling:debug
#! Non-blocking CIMV coordinator wrapping [DapClient] for GUI/TUI/IDE frontends.
#! Bind `poll` to the UI tick loop (e.g. `onTick: debugSession:poll;`) so target execution
#! never blocks the UI thread while emitting updates onto [DebugSessionState].

Class of IDebugSession is DebugSessionCoordinator{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'debug', [
			DapClient, DapFrame, DapInstruction, DapMemoryBlock,
			DapStopEvent, DapThread, DapVariable, DebugSessionState, IDebugSession
		]]
	];

	local DapClient is client: ();
	local DebugSessionState is sessionState: ();
	local Int is maxFrames: 64;
	local Boolean is active: false;

	replace Function of DebugSessionState is state(){
		return sessionState;
	}

	local Function of [DapFrame] is framesToList(Array of DapFrame is arr){
		local [DapFrame] is out: [];
		times arr:length() { (Int is i)
			out:push(item: arr:get(index: i));
		}
		return out;
	}

	local Function of [DapThread] is threadsToList(Array of DapThread is arr){
		local [DapThread] is out: [];
		times arr:length() { (Int is i)
			out:push(item: arr:get(index: i));
		}
		return out;
	}

	local Function of [DapVariable] is varsToList(Array of DapVariable is arr){
		local [DapVariable] is out: [];
		times arr:length() { (Int is i)
			out:push(item: arr:get(index: i));
		}
		return out;
	}

	local Function of Int is currentFrameId(){
		local [DapFrame] is curFrames: sessionState:frames:current();
		if { curFrames:length() == 0 } then { return -1; }
		local Int is idx: sessionState:selectedFrameIdx:current();
		if { idx < 0 || idx >= curFrames:length() } then { idx: 0; }
		return curFrames:get(index: idx):id;
	}

	local Function of Boolean is publishStopEvent(DapStopEvent is ev){
		if { client:lastOutput != sessionState:programOutput:current() } then {
			sessionState:programOutput:emit(value: client:lastOutput);
		}
		if { ev:exited } then {
			sessionState:running:emit(value: false);
			sessionState:stopped:emit(value: false);
			sessionState:exited:emit(value: true);
			sessionState:stopReason:emit(value: ev:reason);
			sessionState:stopDescription:emit(value: "Exited with code {{ev:exitCode}}");
			sessionState:frames:emit(value: []);
			sessionState:locals:emit(value: []);
			sessionState:threads:emit(value: []);
			return true;
		}
		if { !ev:stopped } then {
			return false;
		}
		sessionState:running:emit(value: false);
		sessionState:exited:emit(value: false);
		sessionState:stopped:emit(value: true);
		sessionState:activeThreadId:emit(value: ev:threadId);
		sessionState:selectedFrameIdx:emit(value: 0);
		sessionState:stopReason:emit(value: ev:reason);
		local Array of DapFrame is stFrames: client:stackTrace(threadId: ev:threadId, levels: maxFrames);
		local Int is topId: if({ stFrames:length() > 0 }, { stFrames:get(index: 0):id }, { -1 });
		sessionState:stopDescription:emit(value: client:describeStop(ev: ev, topFrameId: topId, frames: stFrames));
		sessionState:frames:emit(value: framesToList(arr: stFrames));
		sessionState:threads:emit(value: threadsToList(arr: client:threads()));
		if { topId >= 0 } then {
			sessionState:locals:emit(value: varsToList(arr: client:locals(frameId: topId)));
		} else {
			sessionState:locals:emit(value: []);
		}
		return true;
	}

	local Function is markRunning(){
		sessionState:running:emit(value: true);
		sessionState:stopped:emit(value: false);
	}

	## Starts the adapter, launches [program], and marks the session running for non-blocking [poll].
	replace Function of Boolean is launch(String is program, Array of String is args, String is cwd: '', Boolean is stopAtEntry: false, String is gdbPath: ''){
		close();
		if { !client:start(gdbPath: gdbPath, cwd: cwd) } then {
			sessionState:lastError:emit(value: 'Failed to launch DAP adapter');
			return false;
		}
		if { !client:initialize() } then {
			sessionState:lastError:emit(value: client:lastError);
			client:close();
			return false;
		}
		active: true;
		sessionState:exited:emit(value: false);
		sessionState:lastError:emit(value: '');
		client:launch(program: program, args: args, cwd: cwd, stopAtEntry: stopAtEntry);
		client:configurationDone();
		markRunning();
		return true;
	}

	replace Function of Array of Int is setBreakpoints(String is file, Array of Int is lines, String is condition: ''){
		if { !active } then { return Array(); }
		return client:setBreakpoints(file: file, lines: lines, condition: condition);
	}

	replace Function of Array of String is setFunctionBreakpoints(Array of String is names, String is condition: ''){
		if { !active } then { return Array(); }
		return client:setFunctionBreakpoints(names: names, condition: condition);
	}

	replace Function is continueExec(){
		if { !active } then { return; }
		client:continueExec(threadId: sessionState:activeThreadId:current());
		markRunning();
	}

	replace Function is pause(){
		if { !active } then { return; }
		client:pause(threadId: sessionState:activeThreadId:current());
	}

	replace Function is stepOver(){
		if { !active } then { return; }
		client:next(threadId: sessionState:activeThreadId:current());
		markRunning();
	}

	replace Function is stepIn(){
		if { !active } then { return; }
		client:stepIn(threadId: sessionState:activeThreadId:current());
		markRunning();
	}

	replace Function is stepOut(){
		if { !active } then { return; }
		client:stepOut(threadId: sessionState:activeThreadId:current());
		markRunning();
	}

	replace Function is selectFrame(Int is index){
		local [DapFrame] is curFrames: sessionState:frames:current();
		if { index < 0 || index >= curFrames:length() } then { return; }
		sessionState:selectedFrameIdx:emit(value: index);
		local Int is fid: curFrames:get(index: index):id;
		sessionState:locals:emit(value: varsToList(arr: client:locals(frameId: fid)));
	}

	replace Function is selectThread(Int is threadId){
		if { !active || threadId <= 0 } then { return; }
		sessionState:activeThreadId:emit(value: threadId);
		sessionState:selectedFrameIdx:emit(value: 0);
		local Array of DapFrame is stFrames: client:stackTrace(threadId: threadId, levels: maxFrames);
		sessionState:frames:emit(value: framesToList(arr: stFrames));
		if { stFrames:length() > 0 } then {
			sessionState:locals:emit(value: varsToList(arr: client:locals(frameId: stFrames:get(index: 0):id)));
		} else {
			sessionState:locals:emit(value: []);
		}
	}

	replace Function of Array of DapVariable is expandVariable(Int is variablesReference, String is parentExpr: ''){
		if { !active } then { return Array(); }
		return client:expandVariable(variablesReference: variablesReference, frameId: currentFrameId(), parentExpr: parentExpr);
	}

	replace Function of DapMemoryBlock is readMemory(String is memoryReference, Int is count: 64, Int is offset: 0){
		if { !active } then { return DapMemoryBlock(address: memoryReference, unreadableBytes: count); }
		return client:readMemory(memoryReference: memoryReference, count: count, offset: offset);
	}

	replace Function of Array of DapInstruction is disassemble(String is memoryReference, Int is instructionCount: 16, Int is instructionOffset: 0){
		if { !active } then { return Array(); }
		return client:disassemble(memoryReference: memoryReference, instructionCount: instructionCount, instructionOffset: instructionOffset);
	}

	replace Function of String is evaluate(String is expr){
		if { !active } then { return ''; }
		return client:evaluate(expr: expr, frameId: currentFrameId());
	}

	replace Function of Boolean is poll(){
		if { !active || !sessionState:running:current() } then { return false; }
		return publishStopEvent(ev: client:pollStop());
	}

	replace Function of Boolean is waitForStop(Int is timeoutMs: 8000){
		if { !active } then { return false; }
		return publishStopEvent(ev: client:waitForStop(timeoutMs: timeoutMs));
	}

	replace Function is close(){
		if { active } then {
			active: false;
			client:close();
			sessionState:running:emit(value: false);
			sessionState:stopped:emit(value: false);
		}
	}
}
