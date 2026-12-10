#! Package base:suit
#! Narrow contract for application menu bars integrated with [SuitApp].

Interface is ISuitMenuBar{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', SuitWindow]
	];

	## Updates the menu bar's viewport dimensions in pixels.
	Function is setViewportSize(Int is width, Int is height);

	## Returns `true` (and resets the flag) if a shortcut was already handled during normal event dispatch.
	Function of Boolean is consumeHandledInOnEvent();

	## Dispatches a global keyboard shortcut ([key], [mods]); returns `true` when handled.
	Function of Boolean is handleShortcut(Int is key, Int is mods);

	## Synchronizes this menu bar into the host OS menu bar for [win].
	Function is syncToOsMenuBar(SuitWindow is win, String is appTitle);

	## Handles an OS menu bar action identified by [uid]; returns `true` when handled.
	Function of Boolean is handleOsMenuAction(Int is uid);

	## Synchronizes enabled/checked/label states to the host OS menu bar for [win].
	Function is syncOsMenuStates(SuitWindow is win, String is appTitle);
}
