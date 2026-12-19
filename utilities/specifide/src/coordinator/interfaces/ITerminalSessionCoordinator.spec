#! Package specifide:coordinator:interfaces
#! Session interface extending [base:wardrobe:terminal:ITerminalSession] for a single IDE terminal tab.

## Controls a single live terminal session inside `TerminalsView`.
Interface of ITerminalSession is ITerminalSessionCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'wardrobe', 'terminal', ITerminalSession]
	];

	## Spawns [command] (or default shell when empty) in [cwd]. Returns `true` on success.
	Function of Boolean is start(String is command: '', String is cwd: '');

	## Writes [text] (e.g. a build/run command line) directly to the live shell stdin.
	Function is sendLine(String is text);

	## Drains queued PTY output chunks into the buffer (bounded budget); returns `true` if updated.
	Function of Boolean is poll();

	## Returns `true` when the scroll view should snap to bottom for [atBottom] and [scrollLocked].
	Function of Boolean is shouldSnapToBottom(Boolean is atBottom, Boolean is scrollLocked);

	## Stops the reader and closes the underlying PTY.
	Function is shutdown();
}
