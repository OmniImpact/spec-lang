#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface managing multiple tabs inside the dockable `Terminals` tool window.

## Feature coordinator interface driving `TerminalsView` and Run command launches.
Interface is ITerminalsCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', ITerminalSessionCoordinator]
	];

	## Emits ordered terminal tab titles.
	Function of StringListEmitter is tabTitles();

	## Emits the active terminal tab index.
	Function of IntEmitter is selectedTabIndex();

	## Emits whether at least one terminal tab exists.
	Function of BoolEmitter is hasTabs();

	## Emits whether scroll-lock is enabled on the active tab.
	Function of BoolEmitter is activeScrollLocked();

	## Increments when terminal tab views must reconcile with the model list.
	Function of IntEmitter is revision();

	## Returns the total number of open terminal tabs.
	Function of Int is tabCount();

	## Returns the unique tab ID at [idx], or `-1` if out of range.
	Function of Int is tabIdAt(Int is idx);

	## Returns the session coordinator at [idx].
	Function of ITerminalSessionCoordinator is sessionAt(Int is idx);

	## Returns `true` if the tab at [idx] is scroll-locked.
	Function of Boolean is isScrollLockedAt(Int is idx);

	## Opens a new interactive shell tab in the active project directory (or [cwd]).
	Function is openShellTab(String is cwd: '');

	## Opens a new terminal tab titled [title] in [cwd], spawns the shell, and runs [command].
	Function is openCommandTab(String is title, String is command, String is cwd);

	## Opens a new terminal tab running [binaryPath] directly with [args] in [cwd], returning its child PID.
	Function of Int is openDirectTab(String is title, String is binaryPath, Array of String is args, String is cwd);

	## Selects the terminal tab at [idx].
	Function is selectTab(Int is idx);

	## Moves the terminal tab at [fromIdx] to [toIdx].
	Function is reorderTab(Int is fromIdx, Int is toIdx);

	## Closes and disposes the terminal tab at [idx].
	Function is closeTab(Int is idx);

	## Toggles scroll-lock on the currently active tab.
	Function is toggleActiveScrollLock();

	## Polls all live terminal sessions and returns `true` if any output changed.
	Function of Boolean is pollAll();

	## Closes every live terminal tab while preserving the host binding (used when closing a project).
	Function is closeAllTabs();

	## Closes every live terminal session and releases host references.
	Function is destroy();
}
