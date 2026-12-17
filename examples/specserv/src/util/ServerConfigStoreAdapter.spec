#! Package specserv:util
#! Concrete [IServerConfigStore] adapter persisting [ServerConfig] via [base:sys:File].

## Filesystem-backed [IServerConfigStore] adapter.
Class of IServerConfigStore is ServerConfigStoreAdapter{
	replace [String] is namespace: ['specserv', 'util'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['specserv', 'coordinator', 'interfaces', IServerConfigStore],
		['specserv', 'model', ServerConfig]
	];

	replace Function of Boolean is exists(String is path){
		return fileExists(path: path);
	}

	replace Function of ServerConfig is load(String is path){
		if { !fileExists(path: path) } then {
			return ServerConfig();
		}
		local String is text: fileReadResult(path: path):unwrapOr(default: '');
		if { text:trim() == '' } then {
			return ServerConfig();
		}
		return ServerConfig():loadFromJson(jsonText: text);
	}

	replace Function of Boolean is save(ServerConfig is config, String is path){
		return fileWriteResult(path: path, content: "{{config:toJsonString()}}\n"):isOk();
	}
}
