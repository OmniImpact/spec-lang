#! Package base:tooling:debug
#! Summary of a DAP execution stop or process termination event.
##
## Example:
## ```spec
## local DapStopEvent is ev: client:waitForStop(timeoutMs: 5000);
## if({ ev:stopped }, { Output:line("Stopped at thread {{ev:threadId}}"); });
## ```

Class is DapStopEvent{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	Boolean is stopped: false;
	Boolean is exited: false;
	String is reason: '';
	Int is threadId: 1;
	String is description: '';
	Int is exitCode: 0;
}
