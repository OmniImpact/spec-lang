#! Package specserv:coordinator:interfaces
#! Outbound port interface for daemon subprocess control, control-port IPC, and site directory probing.

## Port contract abstracting [ServerControlClient] and directory checks for [SpecServCoordinator].
Interface is IServerControlPort{
	replace [String] is namespace: ['specserv', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specserv', 'model', ServerConfig]
	];

	## Returns `true` when [path] is a non-empty directory.
	Function of Boolean is hasFilesInDir(String is path);

	## Probes [port] for an already-running SpecServ instance, delivering initial log lines to [onLog].
	Function of Boolean is probeExisting(Int is port, Function(String) is onLog);

	## Spawns the SpecServ daemon and returns the resolved binary path.
	Function of String is spawn(ServerConfig is config, String is configPath, String is logFilePath, Boolean is allowThreads);

	## Sends `STOP` to the running daemon and resets connection and telemetry state.
	Function is stop(Boolean is allowThreads, Boolean is attachedExternal);

	## Resets control port and cached resource stats.
	Function is reset();

	## Polls incremental logs and stats from the daemon, invoking [onLog] for each new line.
	Function of Boolean is pollLogs(Function(String) is onLog);

	## Non-blocking check for child process exit; returns `-9999` while still running.
	Function of Int is pollExitCode();

	## Formats the CPU, memory, and request-rate title banner for the log panel.
	Function of String is formatStatsTitle();

	## Returns the latest daemon resident memory usage in KB.
	Function of Int is memKb();

	## Returns the number of requests served in the last 60 seconds.
	Function of Int is reqLast60s();
}

## No-op [IServerControlPort] implementation for headless/isolated unit testing.
Class of IServerControlPort is NoOpServerControlPort{
	replace [String] is namespace: ['specserv', 'coordinator', 'interfaces'];

	replace Function of Boolean is hasFilesInDir(String is _path){
		return false;
	}

	replace Function of Boolean is probeExisting(Int is _port, Function(String) is _onLog){
		return false;
	}

	replace Function of String is spawn(ServerConfig is _config, String is _configPath, String is _logFilePath, Boolean is _allowThreads){
		return 'specserv';
	}

	replace Function is stop(Boolean is _allowThreads, Boolean is _attachedExternal){}

	replace Function is reset(){}

	replace Function of Boolean is pollLogs(Function(String) is _onLog){
		return false;
	}

	replace Function of Int is pollExitCode(){
		return -9999;
	}

	replace Function of String is formatStatsTitle(){
		return ' Logs ';
	}

	replace Function of Int is memKb(){
		return 0;
	}

	replace Function of Int is reqLast60s(){
		return 0;
	}
}
