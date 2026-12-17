#! specunit: helper
#! Headless mock implementation of [IDapClient] for fast [CleoDbgCoordinator] unit tests.

## Scriptable in-memory [IDapClient] double for headless coordinator testing.
Class of IDapClient is MockDapClient{
	replace [String] is namespace: ['cleodbg', 'tests'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'debug', [DapFrame, DapStopEvent, DapVariable]],
		['cleodbg', 'coordinator', 'interfaces', IDapClient]
	];

	Boolean is startOk: true;
	Boolean is initOk: true;
	String is errText: '';
	String is outText: '';
	Boolean is closed: false;
	Array of DapStopEvent is stopEvents: Array();
	Array of DapFrame is mockFrames: Array();
	Array of DapVariable is mockLocals: Array();
	String is evalResult: '42';
	Array of String is recordedOps: Array();
	Array of String is recordedBpFiles: Array();
	Array of String is recordedFnBps: Array();

	replace Function of Boolean is start(String is gdbPath){
		recordedOps:add(item: "start:{{gdbPath}}");
		return startOk;
	}

	replace Function of Boolean is initialize(){
		recordedOps:add(item: 'initialize');
		return initOk;
	}

	replace Function of Boolean is launch(String is program, Array of String is args, Boolean is stopAtEntry){
		recordedOps:add(item: "launch:{{program}}");
		return true;
	}

	replace Function of Array of Int is setBreakpoints(String is file, Array of Int is lines){
		recordedBpFiles:add(item: file);
		return lines;
	}

	replace Function of Array of String is setFunctionBreakpoints(Array of String is names){
		times names:length() { (Int is i)
			recordedFnBps:add(item: names:get(index: i));
		}
		return names;
	}

	replace Function of Boolean is configurationDone(){
		recordedOps:add(item: 'configurationDone');
		return true;
	}

	replace Function of DapStopEvent is waitForStop(Int is timeoutMs){
		if { stopEvents:length() == 0 } then {
			return DapStopEvent();
		}
		local DapStopEvent is ev: stopEvents:get(index: 0);
		stopEvents:removeAt(index: 0);
		return ev;
	}

	replace Function of Array of DapFrame is stackTrace(Int is threadId){
		return mockFrames;
	}

	replace Function of Array of DapVariable is locals(Int is frameId){
		return mockLocals;
	}

	replace Function of String is evaluate(String is expr, Int is frameId){
		recordedOps:add(item: "eval:{{expr}}@{{frameId}}");
		return evalResult;
	}

	replace Function of Boolean is continueExec(Int is threadId){
		recordedOps:add(item: "continue:{{threadId}}");
		return true;
	}

	replace Function of Boolean is next(Int is threadId){
		recordedOps:add(item: "next:{{threadId}}");
		return true;
	}

	replace Function of Boolean is stepIn(Int is threadId){
		recordedOps:add(item: "stepIn:{{threadId}}");
		return true;
	}

	replace Function of Boolean is stepOut(Int is threadId){
		recordedOps:add(item: "stepOut:{{threadId}}");
		return true;
	}

	replace Function of String is lastError(){
		return errText;
	}

	replace Function of String is lastOutput(){
		return outText;
	}

	replace Function is close(){
		closed: true;
	}
}
