#! Package specifide:model
#! Per-configuration launch target override for `Run` actions.

## Controls how a built application is launched after compilation succeeds.
Enum is LaunchMode{
	replace [String] is namespace: ['specifide', 'model'];

	AUTO,
	GUI,
	TERMINAL_WINDOW,
	TERMINAL_TAB
}
