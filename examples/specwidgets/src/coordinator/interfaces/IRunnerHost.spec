#! Package specwidgets:coordinator:interfaces
#! Outbound port for launching and stopping the two Run-mode windows.

## Port interface for managing the Run-mode controller and widget windows.
Interface is IRunnerHost{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specwidgets', 'model', WidgetDoc]
	];

	## Launches the controller and transparent widget windows for [doc].
	Function of Boolean is startRun(WidgetDoc is doc);

	## Pushes updated [doc] to an active Run session.
	Function is syncDoc(WidgetDoc is doc);

	## Signals active Run windows to close.
	Function is stopRun();

	## Returns `true` while the Run session remains active.
	Function of Boolean is isRunActive();
}
