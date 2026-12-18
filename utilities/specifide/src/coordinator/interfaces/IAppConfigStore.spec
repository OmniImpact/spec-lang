#! Package specifide:coordinator:interfaces
#! Outbound persistence port for application layout and generic per-tool visibility state.

## Outbound port storing dockable toolbar layout JSON and tool-window visibility flags.
Interface is IAppConfigStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	## Loads persisted dockable toolbar layout JSON (or `''` if none).
	Function of String is loadToolbarLayout();

	## Persists dockable toolbar layout [json].
	Function is saveToolbarLayout(String is json);

	## Loads persisted visibility for [toolId], falling back to [defaultVisible].
	Function of Boolean is loadToolVisible(String is toolId, Boolean is defaultVisible: true);

	## Persists visibility for [toolId].
	Function is saveToolVisible(String is toolId, Boolean is visible);
}

## In-memory [IAppConfigStore] implementation for headless tests.
Class of IAppConfigStore is InMemoryAppConfigStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['specifide', 'coordinator', 'interfaces', IAppConfigStore]
	];

	String is storedLayout: '';
	Map of Boolean is storedTools: Map();

	replace Function of String is loadToolbarLayout(){ return storedLayout; }
	replace Function is saveToolbarLayout(String is json){ storedLayout: json; }

	replace Function of Boolean is loadToolVisible(String is toolId, Boolean is defaultVisible: true){
		return storedTools:get(key: toolId, default: defaultVisible);
	}

	replace Function is saveToolVisible(String is toolId, Boolean is visible){
		storedTools:set(key: toolId, value: visible);
	}
}
