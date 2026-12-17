#! Package specserv:util
#! Concrete [IServerControlPort] adapter wrapping [ServerControlClient] and [base:sys:Dir].

## Subprocess, control-socket, and directory-probe adapter for [SpecServCoordinator].
Class of IServerControlPort is ServerControlAdapter{
	replace [String] is namespace: ['specserv', 'util'];

	merge [[String]] is using: [
		['base', 'sys', as Dir()],
		['specserv', 'coordinator', 'interfaces', IServerControlPort],
		['specserv', 'model', ServerConfig],
		['specserv', 'util', ServerControlClient]
	];

	ServerControlClient is client: ();

	replace Function of Boolean is hasFilesInDir(String is path){
		return dirList(path: path):length() > 0;
	}

	replace Function of Boolean is probeExisting(Int is port, Function(String) is onLog){
		return client:probeExisting(port: port, onLog: onLog);
	}

	replace Function of String is spawn(ServerConfig is config, String is configPath, String is logFilePath, Boolean is allowThreads){
		return client:spawn(config: config, configPath: configPath, logFilePath: logFilePath, allowThreads: allowThreads);
	}

	replace Function is stop(Boolean is allowThreads, Boolean is attachedExternal){
		client:stop(allowThreads: allowThreads, attachedExternal: attachedExternal);
	}

	replace Function is reset(){
		client:reset();
	}

	replace Function of Boolean is pollLogs(Function(String) is onLog){
		return client:pollLogs(onLog: onLog);
	}

	replace Function of Int is pollExitCode(){
		return client:pollExitCode();
	}

	replace Function of String is formatStatsTitle(){
		return client:formatStatsTitle();
	}

	replace Function of Int is memKb(){
		return client:memKb;
	}

	replace Function of Int is reqLast60s(){
		return client:reqLast60s;
	}
}
