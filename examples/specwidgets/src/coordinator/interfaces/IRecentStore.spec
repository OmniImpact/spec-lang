#! Package specwidgets:coordinator:interfaces
#! Outbound port for loading and saving recent widget file paths.

## Port interface for persisting the Open Recent file list.
Interface is IRecentStore{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Loads saved recent file paths.
	Function of Array of String is loadRecent();

	## Persists [paths] as the recent file list.
	Function is saveRecent(Array of String is paths);
}
