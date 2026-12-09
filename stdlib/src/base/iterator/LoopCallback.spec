#! Package base:iterator
#! Decoupled, stateful iteration abstractions and execution runners.

## Callback interface invoked when a [Loop] finishes execution via [LoopControl].

Interface is LoopCallback{
	replace [String] is namespace: ['base', 'iterator'];

	replace [[String]] is using: [
		['base', 'iterator', LoopControl]
	];

	## Invoked when the associated loop completes.
	##
	## @param control: The [LoopControl] coordinator for the finished loop.
	Function is onComplete(LoopControl is control);
}
