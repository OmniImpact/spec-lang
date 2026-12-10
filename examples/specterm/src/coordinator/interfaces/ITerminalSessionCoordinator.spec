#! Package specterm:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [TerminalView] and [TermTab].

Interface is ITerminalSessionCoordinator{
	replace [String] is namespace: ['specterm', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['specterm', 'model', [TerminalBuffer, TerminalPalette]]
	];

	## Returns the active [TerminalBuffer] holding screen and scrollback cells.
	Function of TerminalBuffer is getBuffer();

	## Returns the active [TerminalPalette].
	Function of TerminalPalette is getPalette();

	## Returns the active Suit [Theme].
	Function of Theme is getTheme();

	## Returns the current terminal font size in points.
	Function of Float is getFontPt();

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

	## Sends keyboard input [text] to the PTY and snaps viewport to live bottom.
	Function is sendInput(String is text);

	## Resizes both the terminal buffer and underlying PTY.
	Function is resize(Int is cols, Int is rows);

	## Stops the reader thread and closes the PTY.
	Function is shutdown();
}
