#! Package base:wardrobe:terminal
#! Narrow session contract consumed by [TerminalView] for buffer state, palette,
#! font sizing, resize notifications, and outgoing keyboard/mouse input.

Interface is ITerminalSession{
	replace [String] is namespace: ['base', 'wardrobe', 'terminal'];

	merge [[String]] is using: [
		['base', 'wardrobe', 'terminal', [TerminalBuffer, TerminalPalette]]
	];

	## Returns the active [TerminalBuffer] holding screen and scrollback cells.
	Function of TerminalBuffer is getBuffer();

	## Returns the active [TerminalPalette].
	Function of TerminalPalette is getPalette();

	## Returns the current terminal font size in points.
	Function of Float is getFontPt();

	## Sends keyboard or mouse escape input [text] to the backing terminal session.
	Function is sendInput(String is text);

	## Resizes the terminal session to [cols] columns by [rows] rows.
	Function is resize(Int is cols, Int is rows);
}
