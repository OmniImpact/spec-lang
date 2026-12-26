#! Package base:compiler:ast
#! Mutable call-expression payload shared between parser, checker, and codegen.

Class is CallData{
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	replace [[String]] is using: [
		['base', 'compiler', 'ast', [ControlKind, Expression, NamedArg]]
	];

	## Receiver expression.
	Expression is target;

	## Method or function name.
	String is name: '';

	## Call arguments.
	[NamedArg] is args;

	## For a bare (self-receiver) call resolved against the bare scope,
	## the as-imported class providing the member; '' for ordinary dispatch.
	String is bareProvider: '';

	## True when the call was written bare (`foo(...)`) rather than with an
	## explicit receiver (`:foo(...)` or `obj:foo(...)`).
	Boolean is isBareCall: false;

	## True when parsed via `as Function` bare infix notation (`if { ... } { ... }`).
	Boolean is isInfixCall: false;

	## True when parsed as a target-typed shorthand constructor (`()`, `(k: v)`, `(a, b)`).
	Boolean is isImplicitCtor: false;

	## True when an infix call terminated with a `{ ... }` block (so statement
	## termination does not require a trailing `;`).
	Boolean is endedWithBlock: false;

	## True when the scoped-region desugarer appended the remainder as the
	## last argument.
	Boolean is scopedRemainder: false;

	## Checker-selected overload index within the owning class's same-name
	## member group; 0 when unstamped.
	Int is overloadIndex: 0;

	## Control-flow form resolved for this call; stamped during inference at
	## the resolution sites that identify intrinsic branch calls.
	## [ControlKind:NONE] for ordinary calls.
	ControlKind is controlKind: ControlKind:NONE;

	## True when a [ControlKind:BRANCH_MATCH] call's arms provably cover every
	## variant of the subject, so the branch is total even without a default
	## arm. Stamped by the match exhaustiveness check.
	Boolean is isTotalBranch: false;

	## Initializes a call payload.
	replace Function is init(Expression is target, String is name, [NamedArg] is args){
		:target: target;
		:name: name;
		:args: args;
	}
}
