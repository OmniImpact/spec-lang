#! Package base:sys
#! Immutable per-core cumulative CPU tick counter snapshot from [SystemStats].

## Cumulative total and idle tick arrays per logical CPU core.
Class is CoreCpuStats{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Cumulative total CPU ticks per logical core.
	Array of Int is coreTotals: Array();
	## Cumulative idle CPU ticks per logical core.
	Array of Int is coreIdles: Array();
}
