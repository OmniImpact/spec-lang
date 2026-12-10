#! Package base:sys:thread
#! Worker contract for a long-running background service managed by [ThreadScope].

Interface is ServiceWorker{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	replace [[String]] is using: [
		['base', 'sys', 'thread', ThreadControl]
	];

	## Runs the service loop until [ctrl:isCancelled()] becomes true.
	Function is run(ThreadControl is ctrl);
}
