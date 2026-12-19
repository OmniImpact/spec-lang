#! Package specifide:model
#! Pending action waiting for confirmation in the unsaved-changes dialog.

## Enumerates destructive operations that may prompt to save dirty editor tabs.
Enum is UnsavedActionKind{
	replace [String] is namespace: ['specifide', 'model'];

	NONE,
	CLOSE_TAB,
	CLOSE_OTHERS,
	CLOSE_ALL,
	CLOSE_PROJECT,
	QUIT,
	RUN_COMMAND
}
