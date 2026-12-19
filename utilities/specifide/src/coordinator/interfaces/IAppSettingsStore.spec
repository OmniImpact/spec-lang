#! Package specifide:coordinator:interfaces
#! Persistence port for user-level [AppSettings] JSON text.

## Abstracts reading and writing user-level IDE settings JSON.
Interface is IAppSettingsStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	## Loads persisted settings JSON, or `''` if missing.
	Function of String is loadText();

	## Persists settings JSON [content].
	Function is saveText(String is content);
}

## In-memory [IAppSettingsStore] implementation for headless tests.
Class of IAppSettingsStore is InMemoryAppSettingsStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IAppSettingsStore]
	];

	String is stored: '';

	replace Function of String is loadText(){ return stored; }
	replace Function is saveText(String is content){ stored: content; }
}
