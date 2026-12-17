#! Package cleodbg:util
#! Concrete adapter wrapping [DapClient] behind [IDapClient].

## Adapts [base:tooling:debug:DapClient] to the [IDapClient] outbound port.
Class of IDapClient is DapClientAdapter{
	replace [String] is namespace: ['cleodbg', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapVariable]],
		['cleodbg', 'coordinator', 'interfaces', IDapClient]
	];

	local DapClient is client: ();

	replace Function of Boolean is start(String is gdbPath){
		return client:start(gdbPath: gdbPath);
	}

	replace Function of Boolean is initialize(){
		return client:initialize();
	}

	replace Function of Boolean is launch(String is program, Array of String is args, Boolean is stopAtEntry){
		return client:launch(program: program, args: args, stopAtEntry: stopAtEntry);
	}

	replace Function of Array of Int is setBreakpoints(String is file, Array of Int is lines){
		return client:setBreakpoints(file: file, lines: lines);
	}

	replace Function of Array of String is setFunctionBreakpoints(Array of String is names){
		return client:setFunctionBreakpoints(names: names);
	}

	replace Function of Boolean is configurationDone(){
		return client:configurationDone();
	}

	replace Function of DapStopEvent is waitForStop(Int is timeoutMs){
		return client:waitForStop(timeoutMs: timeoutMs);
	}

	replace Function of Array of DapFrame is stackTrace(Int is threadId){
		return client:stackTrace(threadId: threadId);
	}

	replace Function of Array of DapVariable is locals(Int is frameId){
		return client:locals(frameId: frameId);
	}

	replace Function of String is evaluate(String is expr, Int is frameId){
		return client:evaluate(expr: expr, frameId: frameId);
	}

	replace Function of Boolean is continueExec(Int is threadId){
		return client:continueExec(threadId: threadId);
	}

	replace Function of Boolean is next(Int is threadId){
		return client:next(threadId: threadId);
	}

	replace Function of Boolean is stepIn(Int is threadId){
		return client:stepIn(threadId: threadId);
	}

	replace Function of Boolean is stepOut(Int is threadId){
		return client:stepOut(threadId: threadId);
	}

	replace Function of String is lastError(){
		return client:lastError;
	}

	replace Function of String is lastOutput(){
		return client:lastOutput;
	}

	replace Function is close(){
		client:close();
	}
}
