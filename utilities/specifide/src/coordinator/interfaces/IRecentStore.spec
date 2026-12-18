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
}

## In-memory [IRecentStore] implementation for headless tests.
Class of IRecentStore is InMemoryRecentStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IRecentStore]
	];

	Array of String is stored: Array();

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
}
