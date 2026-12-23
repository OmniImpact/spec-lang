#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the Run-mode controllable text input window.

## Capability contract for the Run-mode controller window.
Interface is IRunnerControllerCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]]
	];

	## Revision counter incremented when external state closes or refreshes.
	Function of IntEmitter is revision();

	## Reactive list of controllable key names (emits only when the key set changes).
	Function of StringListEmitter is keysEmitter();

	## Whether at least one controllable key exists.
	Function of BoolEmitter is hasControlKeys();

	## Whether no controllable keys exist.
	Function of BoolEmitter is hasNoControlKeys();

	## Ordered list of controllable text keys.
	Function of Array of String is controlKeys();

	## Current value for controllable [key].
	Function of String is valueForKey(String is key);

	## Updates controllable [key] to [value] and syncs IPC state.
	Function is setValue(String is key, String is value);

	## Closes both Run windows.
	Function is closeRun();

	## Polls IPC state; returns `false` when the Run session has ended.
	Function of Boolean is pollActive();
}
