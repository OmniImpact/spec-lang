#! Package specterm:view
#! Bottom status [Bar] for [SpecTerm] displaying active terminal dimensions,
#! cursor position, and toggle buttons for Scroll Lock and Insert/Overwrite mode.

Class is TermStatusBar{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node],
		['base', 'scrap', [Bar, Button]],
		['specterm', 'model', TerminalBuffer],
		['specterm', 'util', TermStrings]
	];

	Bar is bar: Bar();
	Button is scrollLockBtn: Button();
	Button is insertModeBtn: Button();

	## Builds a [TermStatusBar] wired to [onToggleScrollLock] and [onToggleInsertMode].
	held Function of TermStatusBar is build(
		Function is onToggleScrollLock,
		Function is onToggleInsertMode
	){
		local TermStatusBar is out: TermStatusBar();
		out:scrollLockBtn: Button(
			label: TermStrings:STATUS_SCROLL_LOCK,
			compact: true,
			selected: false,
			onClick: onToggleScrollLock
		);
		out:insertModeBtn: Button(
			label: TermStrings:STATUS_INSERT,
			compact: true,
			selected: false,
			onClick: onToggleInsertMode
		);
		out:bar: Bar(
			drawTopBorder: true,
			drawBottomBorder: false,
			compact: true,
			rightWidgets: Array([
				out:scrollLockBtn as Node,
				out:insertModeBtn as Node
			])
		);
		return out;
	}

	## Refreshes dimensions, 1-based cursor coordinates, and toggle states from [buf], [scrollLocked], and [overwriteMode].
	Function is updateFrom(TerminalBuffer is buf, Boolean is scrollLocked, Boolean is overwriteMode){
		local Int is curRow: buf:cursorRow + 1;
		local Int is curCol: buf:cursorCol + 1;
		bar:setLeftText(next: "Rows: {{buf:rows}}  Cols: {{buf:cols}}   ·   Row {{curRow}}, Col {{curCol}}");
		scrollLockBtn:selected: scrollLocked;
		insertModeBtn:selected: overwriteMode;
		insertModeBtn:label: if({ overwriteMode }, { TermStrings:STATUS_OVERWRITE }, { TermStrings:STATUS_INSERT });
	}
}
