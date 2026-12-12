#! Package specdraw:coordinator:interfaces
#! Outbound port interface for persisting recent drawing file paths.

## Persistence port for the recent files list.
Interface is IRecentStore{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Loads saved recent file paths, pruning any missing files.
	Function of Array of String is loadRecent();

	## Saves [paths] to persistent recent-files storage.
	Function is saveRecent(Array of String is paths);
}
