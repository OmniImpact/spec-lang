#! Package specterm:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [TermTab] extending [ITerminalSession].

Interface of ITerminalSession is ITerminalSessionCoordinator{
	replace [String] is namespace: ['specterm', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'wardrobe', 'terminal', ITerminalSession]
	];

	## Returns the active Suit [Theme].
	Function of Theme is getTheme();

	## Returns the current UI scale multiplier.
	Function of Float is getUiScale();

	## Returns `true` when the dark theme is active.
	Function of Boolean is isDarkTheme();

	## Applies [preset] to the Suit theme and terminal palette and persists it.
	Function is applyThemePreset(ThemePreset is preset);

	## Applies and persists UI [scale].
	Function is applyUiScale(Float is scale);

	## Applies and persists terminal font size [pt].
	Function is applyFontPt(Float is pt);

	## Adjusts terminal font size by [delta] points.
	Function is adjustFontPt(Float is delta);

	## Spawns [command] (or default shell when empty) in a PTY on [scope].
	Function of Boolean is start(
		ThreadScope is scope,
		SuitApp is app,
		String is command: '',
		String is cwd: ''
	);

	## Drains queued PTY output chunks into the buffer on the UI thread; returns `true` if updated.
	Function of Boolean is poll();

	## Stops the reader thread and closes the PTY.
	Function is shutdown();
}
