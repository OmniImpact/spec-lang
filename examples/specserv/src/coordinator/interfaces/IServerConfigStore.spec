#! Package specserv:coordinator:interfaces
#! Outbound port interface for loading and saving [ServerConfig] JSON files.

## Port contract abstracting filesystem persistence of [ServerConfig].
Interface is IServerConfigStore{
	replace [String] is namespace: ['specserv', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specserv', 'model', ServerConfig]
	];

	## Returns `true` when a config file exists at [path].
	Function of Boolean is exists(String is path);

	## Loads a [ServerConfig] from [path], returning an empty config when missing or invalid.
	Function of ServerConfig is load(String is path);

	## Saves [config] as pretty-printed JSON to [path]; returns `true` on success.
	Function of Boolean is save(ServerConfig is config, String is path);
}

## No-op [IServerConfigStore] implementation for headless/isolated unit testing.
Class of IServerConfigStore is NoOpServerConfigStore{
	replace [String] is namespace: ['specserv', 'coordinator', 'interfaces'];

	replace Function of Boolean is exists(String is _path){
		return false;
	}

	replace Function of ServerConfig is load(String is _path){
		return ServerConfig();
	}

	replace Function of Boolean is save(ServerConfig is _config, String is _path){
		return true;
	}
}
