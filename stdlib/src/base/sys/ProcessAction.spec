#! Package base:sys
#! Cross-platform process-control actions backed by [ProcessAbi].

## Actions that can be sent to an OS process when supported by the host platform.
Enum of Int is ProcessAction{
	replace [String] is namespace: ['base', 'sys'];

	TERMINATE: 1,
	KILL: 2,
	PAUSE: 4,
	RESUME: 8,
	INTERRUPT: 16,
	HANGUP: 32
}
