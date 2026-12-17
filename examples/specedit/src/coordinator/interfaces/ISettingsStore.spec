#! Package specedit:coordinator:interfaces
#! Outbound port interface for loading and saving serialized [SettingsModel] JSON text.

## Port contract abstracting user-settings persistence for [SettingsCoordinator].
Interface is ISettingsStore{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	## Loads persisted settings JSON text, or `''` when no config file exists.
	Function of String is loadText();

	## Persists serialized settings JSON [content].
	Function is saveText(String is content);

	## Returns the resolved config file path.
	Function of String is path();
}

## No-op [ISettingsStore] implementation for headless/isolated unit testing.
Class of ISettingsStore is NoOpSettingsStore{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	replace Function of String is loadText(){
		return '';
	}

	replace Function is saveText(String is _content){}

	replace Function of String is path(){
		return '';
	}
}
