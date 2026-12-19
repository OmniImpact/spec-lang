#! Package specifide:coordinator:interfaces
#! Narrow coordinator contract consumed by the dockable `Run` [SuitView].

## Coordinator interface driving launched GUI/Theo app status, stdout/stderr logs, and live CPU/memory.
Interface is IRunMonitorCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Emits `true` while a launched application is currently running.
	Function of BoolEmitter is running();

	## Emits the launched application's display title.
	Function of TextEmitter is appTitle();

	## Emits runtime status (`Idle`, `Running`, `Exited (code)`).
	Function of TextEmitter is statusText();

	## Emits live CPU%, current/peak memory, and thread count readout.
	Function of TextEmitter is metricsText();

	## Emits captured stdout/stderr console lines for GUI apps.
	Function of TextEmitter is outputText();

	## Emits a short note when monitoring a Theo TUI running in a standalone window or terminal tab.
	Function of TextEmitter is modeHintText();

	## Stops the currently running application.
	Function is stopApp();

	## Restarts the most recently launched application.
	Function is restartApp();

	## Clears captured stdout/stderr log lines.
	Function is clearOutput();
}
