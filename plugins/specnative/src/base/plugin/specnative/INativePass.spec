#! Package base:plugin:specnative
#! Pluggable per-function native analysis and optimization pass interface
#! executed by [NativePipeline] in deterministic `(order, name)` order.

Interface is INativePass{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrFunction],
		['base', 'plugin', 'specnative', NativeFnPlan]
	];

	## Unique pass identifier (used as deterministic tie-breaker with [order]).
	Function of String is name();

	## Deterministic pipeline ordering key (lower runs earlier).
	Function of Int is order();

	## Analyzes [fn] and populates fields in [plan]. When [debugMode] is true,
	## passes must preserve exact DWARF stack-slot and stepping semantics.
	Function is runOnFunction(IrFunction is fn, NativeFnPlan is plan, Boolean is debugMode);
}
