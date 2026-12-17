#! Package specterm:coordinator:interfaces
#! Outbound host port interface for UI-thread redraw and application lifecycle requests.

Interface is ITermHost{
	replace [String] is namespace: ['specterm', 'coordinator', 'interfaces'];

	## Requests a UI redraw on the host application loop.
	Function is requestUiRedraw();

	## Requests the host application to stop and exit.
	Function is requestStop();
}

## Headless no-op [ITermHost] implementation for unit testing without [SuitApp].
Class of ITermHost is NoOpTermHost{
	replace [String] is namespace: ['specterm', 'coordinator', 'interfaces'];

	replace Function is requestUiRedraw(){}

	replace Function is requestStop(){}
}
