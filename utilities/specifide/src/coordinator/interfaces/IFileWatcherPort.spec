#! Package specifide:coordinator:interfaces
#! Outbound port for watching the active project directory on a background thread.

## Abstracts recursive filesystem watching so coordinators stay testable without OS watchers.
Interface is IFileWatcherPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', FileWatchEvent]
	];

	## Starts watching [rootDir] for filesystem changes.
	Function is start(String is rootDir);

	## Stops watching the active directory and ignores any pending stale events.
	Function is stop();

	## Atomically drains coalesced [FileWatchEvent] items onto the UI thread.
	Function of Array of FileWatchEvent is drainEvents();
}

## No-op [IFileWatcherPort] implementation used by tests and default wiring.
Class of IFileWatcherPort is NoOpFileWatcherPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IFileWatcherPort]
	];

	replace Function is start(String is _rootDir){}
	replace Function is stop(){}
	replace Function of Array of FileWatchEvent is drainEvents(){ return Array(); }
}
