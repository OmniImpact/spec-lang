#! Package specifide:coordinator:interfaces
#! Outbound port for launching GUI apps via [ProcessPipe] and monitoring child PID CPU/memory/threads.

## Outbound port driving the `Run` tool tab's launched process and live resource monitor.
Interface is IAppRunnerPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', BuildEvent]
	];

	## Launches [binaryPath] with [args] in [cwd] via pipes, capturing stdout/stderr and PID metrics.
	Function of Boolean is launchGui(String is binaryPath, Array of String is args, String is cwd);

	## Attaches live CPU/memory/thread monitoring to an external/PTY child [pid].
	Function is attachPid(Int is pid);

	## Terminates the launched GUI child (or detaches an attached PID).
	Function is stopApp();

	## Returns `true` while the monitored process is still running.
	Function of Boolean is isRunning();

	## Drains newly captured stdout/stderr lines from a GUI launch.
	Function of Array of String is drainLogs();

	## Samples current CPU%, memory KB, peak memory KB, thread count, alive status, and exit code.
	Function of BuildEvent is pollMetrics();

	## Shuts down any active runner process cleanly.
	Function is stop();
}

## No-op / mockable [IAppRunnerPort] for headless unit tests.
Class of IAppRunnerPort is NoOpAppRunnerPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IAppRunnerPort]
	];

	Boolean is running: false;
	String is lastBinary: '';
	Array of String is lastArgs: Array();
	String is lastCwd: '';
	Int is attachedPid: 0;
	Array of String is queuedLogs: Array();
	BuildEvent is mockMetrics: (eventType: 'metrics', ok: true, exitCode: -1);

	replace Function of Boolean is launchGui(String is binaryPath, Array of String is args, String is cwd){
		lastBinary: binaryPath;
		lastArgs: args;
		lastCwd: cwd;
		attachedPid: 0;
		running: true;
		return true;
	}

	replace Function is attachPid(Int is pid){
		attachedPid: pid;
		running: pid > 0;
	}

	replace Function is stopApp(){
		running: false;
		attachedPid: 0;
	}

	replace Function of Boolean is isRunning(){ running }

	replace Function of Array of String is drainLogs(){
		local Array of String is out: Array();
		times queuedLogs:length() { (Int is i)
			out:add(item: queuedLogs:get(index: i));
		}
		queuedLogs:clear();
		return out;
	}

	replace Function of BuildEvent is pollMetrics(){ mockMetrics }

	replace Function is stop(){
		running: false;
	}
}
