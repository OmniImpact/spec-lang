#! Package base:compiler:ast
#! Control-flow form resolved for a call, stamped during type inference.
##
## Stamped at the inference sites that already identify intrinsic branch
## calls, so downstream passes (currently return-flow analysis) dispatch
## on this value instead of matching raw call-name literals. Consumers
## dispatch exhaustively on purpose: adding a member makes every unhandled
## arm a compile error.

Enum is ControlKind {
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	## Ordinary call; no intrinsic branch semantics.
	NONE,
	## `if` branch call (`cond`, `then`, optional `else`/`finally`).
	BRANCH_IF,
	## `try` branch call (`body`, `guard`).
	BRANCH_TRY,
	## `match` branch call (subject, arms literal, optional default).
	BRANCH_MATCH,
	## Never-returning intrinsic call (e.g. `raiseError`, `exit`).
	NORETURN
}
