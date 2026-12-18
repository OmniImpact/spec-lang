#! Package specifide:coordinator:interfaces
#! Outbound persistence port for recent project paths.

## Outbound port for loading and saving recent Spec project paths.
Interface is IRecentStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Loads persisted recent project directory paths.
	Function of Array of String is loadRecent();

	## Persists [paths] as the recent project directory list.
	Function is saveRecent(Array of String is paths);

	## Loads persisted dockable toolbar layout JSON (or `''` if none).
	Function of String is loadToolbarLayout();

	## Persists dockable toolbar layout [json].
	Function is saveToolbarLayout(String is json);

	## Loads persisted visibility for the `Project Properties` tool window (defaults to `true`).
	Function of Boolean is loadProjectPropsVisible();

	## Persists visibility for the `Project Properties` tool window.
	Function is saveProjectPropsVisible(Boolean is visible);
}

## In-memory [IRecentStore] implementation for headless tests.
Class of IRecentStore is InMemoryRecentStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IRecentStore]
	];

	Array of String is stored: Array();
	String is storedLayout: '';
	Boolean is storedProjPropsVisible: true;

	replace Function of Array of String is loadRecent(){
		local Array of String is out: Array();
		times stored:length() { (Int is i)
			out:add(item: stored:get(index: i));
		}
		return out;
	}

	replace Function is saveRecent(Array of String is paths){
		stored: Array();
		times paths:length() { (Int is i)
			stored:add(item: paths:get(index: i));
		}
	}

	replace Function of String is loadToolbarLayout(){ return storedLayout; }
	replace Function is saveToolbarLayout(String is json){ storedLayout: json; }
	replace Function of Boolean is loadProjectPropsVisible(){ return storedProjPropsVisible; }
	replace Function is saveProjectPropsVisible(Boolean is visible){ storedProjPropsVisible: visible; }
}
