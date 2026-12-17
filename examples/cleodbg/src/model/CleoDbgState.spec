#! Package cleodbg:model
#! Pure debugger session state for CleoDbg with zero UI or transport dependencies.

## Pure domain state for an active or completed CleoDbg debugging session.
Class is CleoDbgState{
	replace [String] is namespace: ['cleodbg', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	held Int is DEFAULT_TIMEOUT_MS: 10000;
	held String is EMPTY_BACKTRACE: '(no stack frames)';
	held String is EMPTY_LOCALS: '(no Spec locals in scope)';
	held String is EMPTY_OUTPUT: '(no program output)';

	## Target program path being debugged.
	String is programPath: '';

	## Stop-event wait timeout in milliseconds.
	Int is timeoutMs: CleoDbgState:DEFAULT_TIMEOUT_MS;

	## Currently active DAP thread identifier, or `-1` before the first stop.
	Int is activeThreadId: -1;

	## Zero-based index of the currently selected stack frame.
	Int is selectedFrameIdx: 0;

	## Whether the target is currently paused at a stop event.
	Boolean is stopped: false;

	## Whether the debugging session has ended or been quit.
	Boolean is finished: false;

	## Current one-line session status summary.
	String is statusText: 'Idle';

	## Output produced by the most recent interactive command.
	String is cmdResult: '';

	## Formatted stack frame lines for display.
	Array of String is frames: Array([CleoDbgState:EMPTY_BACKTRACE]);

	## Formatted local variable lines for the selected frame.
	Array of String is locals: Array([CleoDbgState:EMPTY_LOCALS]);

	## Captured target stdout/stderr lines.
	Array of String is outputLines: Array([CleoDbgState:EMPTY_OUTPUT]);

	## Resets session state for a new launch of [program] with [timeout].
	##
	## @param program: Path to the target binary.
	## @param timeout: Stop-event wait timeout in milliseconds.
	Function is resetSession(String is program, Int is timeout){
		programPath: program;
		timeoutMs: timeout;
		activeThreadId: -1;
		selectedFrameIdx: 0;
		stopped: false;
		finished: false;
		statusText: 'Idle';
		cmdResult: '';
		frames: Array([CleoDbgState:EMPTY_BACKTRACE]);
		locals: Array([CleoDbgState:EMPTY_LOCALS]);
		outputLines: Array([CleoDbgState:EMPTY_OUTPUT]);
	}

	## Records a fatal session startup or initialization failure with [message].
	##
	## @param message: Human-readable failure summary.
	Function is markFailed(String is message){
		statusText: message;
		stopped: false;
		finished: true;
	}

	## Updates state when the target exits with [reason] and [exitCode].
	##
	## @param reason: Exit or termination reason reported by DAP.
	## @param exitCode: Process exit code.
	Function is markExited(String is reason, Int is exitCode){
		statusText: "EXITED  reason={{reason}}  code={{exitCode}}";
		stopped: false;
		finished: true;
		frames: Array([CleoDbgState:EMPTY_BACKTRACE]);
		locals: Array([CleoDbgState:EMPTY_LOCALS]);
	}

	## Updates state when waiting for a stop event times out.
	Function is markTimedOut(){
		statusText: 'TIMEOUT  no stop event received';
		stopped: false;
		finished: true;
	}

	## Updates state when the target pauses at a stop event.
	##
	## @param threadId: Active stopped thread identifier.
	## @param reason: Stop reason reported by DAP.
	## @param description: Optional stop description text.
	Function is markStopped(Int is threadId, String is reason, String is description){
		activeThreadId: threadId;
		selectedFrameIdx: 0;
		stopped: true;
		statusText: "STOPPED  reason={{reason}}  thread={{threadId}}  {{description}}";
	}
}
