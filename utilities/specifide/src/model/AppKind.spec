#! Package specifide:model
#! Classification of a runnable Spec entry point for smart post-build launching.

## Detected application runtime kind for a Spec entry point.
Enum is AppKind{
	replace [String] is namespace: ['specifide', 'model'];

	UNKNOWN,
	CLI_TUI,
	THEO_TUI,
	GUI
}
