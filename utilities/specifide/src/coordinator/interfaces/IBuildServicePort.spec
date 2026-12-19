#! Package specifide:coordinator:interfaces
#! Outbound port for spawning headless NDJSON `specbuild` / `spec` processes and draining events.

## Outbound port managing an asynchronous headless build subprocess.
Interface is IBuildServicePort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', BuildEvent]
	];

	## Starts a headless build subprocess running [command] with [args] in [cwd].
	Function of Boolean is startBuild(String is command, Array of String is args, String is cwd);

	## Sends an on-demand NDJSON `{"cmd":"status"}` request to the active build subprocess.
	Function is requestStatus();

	## Sends `{"cmd":"cancel"}` and terminates the active build subprocess.
	Function is cancel();

	## Returns `true` while a build subprocess is currently running.
	Function of Boolean is isRunning();

	## Drains all queued [BuildEvent]s received since the previous call.
	Function of Array of BuildEvent is drainEvents();

	## Shuts down any active build subprocess and reader worker cleanly.
	Function is stop();
}

## No-op / mockable [IBuildServicePort] for headless unit tests.
Class of IBuildServicePort is NoOpBuildServicePort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IBuildServicePort]
	];

	Boolean is running: false;
	String is lastCommand: '';
	Array of String is lastArgs: Array();
	String is lastCwd: '';
	Int is statusRequests: 0;
	Int is cancelRequests: 0;
	Array of BuildEvent is queued: Array();

	## Enqueues a synthetic [ev] for the next [drainEvents] call.
	Function is pushEvent(BuildEvent is ev){
		queued:add(item: ev);
	}

	replace Function of Boolean is startBuild(String is command, Array of String is args, String is cwd){
		lastCommand: command;
		lastArgs: args;
		lastCwd: cwd;
		running: true;
		return true;
	}

	replace Function is requestStatus(){
		statusRequests: statusRequests + 1;
	}

	replace Function is cancel(){
		cancelRequests: cancelRequests + 1;
		running: false;
	}

	replace Function of Boolean is isRunning(){ running }

	replace Function of Array of BuildEvent is drainEvents(){
		local Array of BuildEvent is out: Array();
		times queued:length() { (Int is i)
			out:add(item: queued:get(index: i));
		}
		queued:clear();
		return out;
	}

	replace Function is stop(){
		running: false;
	}
}
