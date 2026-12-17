#! Package cleopi
#! Composition root for CleoPi: Monte Carlo Pi benchmark with live Cleo CIMV dashboard.

## Entry point wiring CLI argument parsing, [CleoPiCoordinator], and [CleoDashboard].
Class is CleoPi{
	replace [String] is namespace: ['cleopi'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['cleopi', 'coordinator', CleoPiCoordinator],
		['cleopi', 'util', CleoPiConstants],
		['cleopi', 'view', CleoDashboard]
	];

	## Parses CLI flags (`threads`, `points`, `refresh`), initializes the coordinator
	## and dashboard, and executes the parallel Monte Carlo benchmark.
	##
	## @param args: Raw process argument map (parsed via [Cli]).
	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();
		local CleoPiCoordinator is coord: (
			threads: cli:getInt(name: 'threads', default: CleoPiConstants:DEFAULT_THREADS),
			points: cli:getInt(name: 'points', default: CleoPiConstants:DEFAULT_POINTS),
			refreshMs: cli:getInt(name: 'refresh', default: CleoPiConstants:DEFAULT_REFRESH_MS)
		);
		local CleoDashboard is dashboard: (coord: coord);
		coord:run(
			onStart: dashboard:start,
			onTick: dashboard:sync,
			onFinish: dashboard:finish
		);
	}
}
