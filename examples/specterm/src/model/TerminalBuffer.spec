#! Package specterm:model
#! Stateful character-cell screen grid and scrollback buffer for [SpecTerm].

Class is TerminalBuffer{
	replace [String] is namespace: ['specterm', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specterm', 'model', TerminalCell]
	];

	held Int is MAX_SCROLLBACK: 1000;
	held Int is TAB_WIDTH: 8;

	Int is cols: 80;
	Int is rows: 24;
	Int is cursorRow: 0;
	Int is cursorCol: 0;
	Boolean is cursorVisible: true;
	Boolean is insertMode: false;
	Boolean is mouseTracking: false;
	Boolean is mouseAnyEvent: false;
	Boolean is mouseSgr: false;
	Int is kittyKeyboardFlags: 0;
	String is title: 'SpecTerm';

	Boolean is curHasFg: false;
	Boolean is curHasBg: false;
	Int is curFg: 0;
	Int is curBg: 0;
	Boolean is curBold: false;
	Boolean is curDim: false;
	Boolean is curInverse: false;

	Int is savedCursorRow: 0;
	Int is savedCursorCol: 0;
	Boolean is inAltScreen: false;
	Array of Array of TerminalCell is savedMainScreen: Array();
	Int is savedMainRow: 0;
	Int is savedMainCol: 0;

	Array of Array of TerminalCell is screen: Array();
	Array of Array of TerminalCell is scrollback: Array();
	Int is scrollOffset: 0;

	## Initializes a [cols]x[rows] terminal screen grid.
	replace Function is init(Int is cols: 80, Int is rows: 24){
		:cols: if({ cols > 0 }, { cols }, { 80 });
		:rows: if({ rows > 0 }, { rows }, { 24 });
		screen: Array();
		scrollback: Array();
		local Int is r: 0;
		while({ r < :rows }, {
			screen:add(item: makeBlankRow(width: :cols));
			r: r + 1;
		});
	}

	local Function of Array of TerminalCell is makeBlankRow(Int is width){
		local Array of TerminalCell is line: Array();
		local Int is c: 0;
		while({ c < width }, {
			line:add(item: TerminalCell(hasCustomFg: curHasFg, hasCustomBg: curHasBg, fgArgb: curFg, bgArgb: curBg));
			c: c + 1;
		});
		return line;
	}

	local Function is clearCell(TerminalCell is cell){
		cell:ch: ' ';
		cell:hasCustomFg: curHasFg;
		cell:hasCustomBg: curHasBg;
		cell:fgArgb: curFg;
		cell:bgArgb: curBg;
		cell:bold: false;
		cell:dim: false;
		cell:inverse: false;
	}

	local Function is copyCell(TerminalCell is dst, TerminalCell is src){
		dst:ch: src:ch;
		dst:hasCustomFg: src:hasCustomFg;
		dst:hasCustomBg: src:hasCustomBg;
		dst:fgArgb: src:fgArgb;
		dst:bgArgb: src:bgArgb;
		dst:bold: src:bold;
		dst:dim: src:dim;
		dst:inverse: src:inverse;
	}

	## Resets SGR text attributes to defaults.
	Function is resetAttributes(){
		curHasFg: false;
		curHasBg: false;
		curFg: 0;
		curBg: 0;
		curBold: false;
		curDim: false;
		curInverse: false;
	}

	## Saves the current cursor position (DECSC / CSI s).
	Function is saveCursor(){
		savedCursorRow: cursorRow;
		savedCursorCol: cursorCol;
	}

	## Restores the previously saved cursor position (DECRC / CSI u).
	Function is restoreCursor(){
		moveCursor(row: savedCursorRow, col: savedCursorCol);
	}

	## Switches to the alternate screen buffer (?1049h), preserving the main screen and cursor.
	Function is enterAltScreen(){
		if({ inAltScreen }, { return; });
		savedMainScreen: screen;
		savedMainRow: cursorRow;
		savedMainCol: cursorCol;
		inAltScreen: true;
		screen: Array();
		local Int is r: 0;
		while({ r < rows }, {
			screen:add(item: makeBlankRow(width: cols));
			r: r + 1;
		});
		cursorRow: 0;
		cursorCol: 0;
		scrollOffset: 0;
	}

	## Leaves the alternate screen buffer (?1049l), restoring the main screen and cursor.
	Function is leaveAltScreen(){
		if({ !inAltScreen }, { return; });
		inAltScreen: false;
		if({ savedMainScreen:length() > 0 }, {
			screen: savedMainScreen;
			savedMainScreen: Array();
			# Match current terminal dimensions if resized while in alt screen
			if({ screen:length() != rows || (screen:length() > 0 && screen:get(index: 0):length() != cols) }, {
				local Int is curCols: cols;
				local Int is curRows: rows;
				cols: if({ screen:length() > 0 }, { screen:get(index: 0):length() }, { curCols });
				rows: screen:length();
				resize(newCols: curCols, newRows: curRows);
			});
		});
		moveCursor(row: savedMainRow, col: savedMainCol);
		scrollOffset: 0;
	}

	## Writes a single printable glyph [ch] at the cursor and advances it, inserting when [insertMode] is active.
	Function is putChar(String is ch){
		if({ cursorCol >= cols }, {
			cursorCol: 0;
			newline();
		});
		if({ insertMode }, {
			insertChars(count: 1);
		});
		if({ cursorRow >= 0 && cursorRow < rows && cursorCol >= 0 && cursorCol < cols }, {
			local TerminalCell is cell: screen:get(index: cursorRow):get(index: cursorCol);
			cell:ch: ch;
			cell:hasCustomFg: curHasFg;
			cell:hasCustomBg: curHasBg;
			cell:fgArgb: curFg;
			cell:bgArgb: curBg;
			cell:bold: curBold;
			cell:dim: curDim;
			cell:inverse: curInverse;
		});
		cursorCol: cursorCol + 1;
		scrollOffset: 0;
	}

	## Inserts [count] blank characters at the cursor, shifting existing cells in the row right (CSI @ / ICH).
	Function is insertChars(Int is count){
		if({ count <= 0 || cursorRow < 0 || cursorRow >= rows || cursorCol < 0 || cursorCol >= cols }, { return; });
		local Int is n: if({ count > cols - cursorCol }, { cols - cursorCol }, { count });
		local Array of TerminalCell is rowArr: screen:get(index: cursorRow);
		local Int is c: cols - 1;
		while({ c >= cursorCol + n }, {
			copyCell(dst: rowArr:get(index: c), src: rowArr:get(index: c - n));
			c: c - 1;
		});
		c: cursorCol;
		while({ c < cursorCol + n }, {
			clearCell(cell: rowArr:get(index: c));
			c: c + 1;
		});
	}

	## Deletes [count] characters at the cursor, shifting remaining cells in the row left (CSI P / DCH).
	Function is deleteChars(Int is count){
		if({ count <= 0 || cursorRow < 0 || cursorRow >= rows || cursorCol < 0 || cursorCol >= cols }, { return; });
		local Int is n: if({ count > cols - cursorCol }, { cols - cursorCol }, { count });
		local Array of TerminalCell is rowArr: screen:get(index: cursorRow);
		local Int is c: cursorCol;
		while({ c < cols - n }, {
			copyCell(dst: rowArr:get(index: c), src: rowArr:get(index: c + n));
			c: c + 1;
		});
		while({ c < cols }, {
			clearCell(cell: rowArr:get(index: c));
			c: c + 1;
		});
	}

	## Erases [count] characters starting at the cursor without moving the cursor (CSI X / ECH).
	Function is eraseChars(Int is count){
		if({ count <= 0 || cursorRow < 0 || cursorRow >= rows || cursorCol < 0 || cursorCol >= cols }, { return; });
		local Int is endC: cursorCol + count;
		if({ endC > cols }, { endC: cols; });
		local Array of TerminalCell is rowArr: screen:get(index: cursorRow);
		local Int is c: cursorCol;
		while({ c < endC }, {
			clearCell(cell: rowArr:get(index: c));
			c: c + 1;
		});
	}

	## Inserts [count] blank lines at [cursorRow], shifting lower lines down (CSI L / IL).
	Function is insertLines(Int is count){
		if({ count <= 0 || cursorRow < 0 || cursorRow >= rows }, { return; });
		local Int is n: if({ count > rows - cursorRow }, { rows - cursorRow }, { count });
		local Int is r: rows - 1;
		while({ r >= cursorRow + n }, {
			screen:set(index: r, item: screen:get(index: r - n));
			r: r - 1;
		});
		r: cursorRow;
		while({ r < cursorRow + n }, {
			screen:set(index: r, item: makeBlankRow(width: cols));
			r: r + 1;
		});
	}

	## Deletes [count] lines at [cursorRow], shifting lower lines up (CSI M / DL).
	Function is deleteLines(Int is count){
		if({ count <= 0 || cursorRow < 0 || cursorRow >= rows }, { return; });
		local Int is n: if({ count > rows - cursorRow }, { rows - cursorRow }, { count });
		local Int is i: 0;
		while({ i < n }, {
			screen:removeAt(index: cursorRow);
			screen:add(item: makeBlankRow(width: cols));
			i: i + 1;
		});
	}

	## Moves cursor to column 0.
	Function is carriageReturn(){
		cursorCol: 0;
	}

	## Advances cursor down one row, scrolling the screen up if at the bottom row.
	Function is newline(){
		if({ cursorRow + 1 < rows }, {
			cursorRow: cursorRow + 1;
		}, {
			scrollUp();
		});
		scrollOffset: 0;
	}

	## Moves cursor back one column if not at column 0.
	Function is backspace(){
		if({ cursorCol > 0 }, {
			cursorCol: cursorCol - 1;
		});
	}

	## Advances cursor to the next tab stop.
	Function is tab(){
		local Int is nextStop: ((cursorCol / TerminalBuffer:TAB_WIDTH) + 1) * TerminalBuffer:TAB_WIDTH;
		cursorCol: if({ nextStop < cols }, { nextStop }, { cols - 1 });
	}

	## Scrolls the active screen up by one line, pushing the top line into [scrollback] when on main screen.
	Function is scrollUp(){
		if({ screen:length() == 0 }, { return; });
		local Array of TerminalCell is topLine: screen:get(index: 0);
		screen:removeAt(index: 0);
		if({ !inAltScreen }, {
			scrollback:add(item: topLine);
			if({ scrollback:length() > TerminalBuffer:MAX_SCROLLBACK }, {
				scrollback:removeAt(index: 0);
			});
		});
		screen:add(item: makeBlankRow(width: cols));
	}

	## Moves the cursor to 0-based ([row], [col]), clamped to the screen bounds.
	Function is moveCursor(Int is row, Int is col){
		cursorRow: if({ row < 0 }, { 0 }, { if({ row >= rows }, { rows - 1 }, { row }) });
		cursorCol: if({ col < 0 }, { 0 }, { if({ col >= cols }, { cols - 1 }, { col }) });
	}

	## Moves the cursor relative to its current position by ([dRow], [dCol]).
	Function is moveCursorRel(Int is dRow, Int is dCol){
		moveCursor(row: cursorRow + dRow, col: cursorCol + dCol);
	}

	## Erases cells in the display (`0` = cursor to end, `1` = start to cursor, `2`/`3` = entire screen).
	Function is eraseDisplay(Int is mode){
		if({ mode == 2 || mode == 3 }, {
			local Int is r: 0;
			while({ r < rows }, {
				screen:set(index: r, item: makeBlankRow(width: cols));
				r: r + 1;
			});
			return;
		});
		if({ mode == 0 }, {
			eraseLine(mode: 0);
			local Int is r: cursorRow + 1;
			while({ r < rows }, {
				screen:set(index: r, item: makeBlankRow(width: cols));
				r: r + 1;
			});
			return;
		});
		if({ mode == 1 }, {
			local Int is r: 0;
			while({ r < cursorRow }, {
				screen:set(index: r, item: makeBlankRow(width: cols));
				r: r + 1;
			});
			eraseLine(mode: 1);
		});
	}

	## Erases cells in the current line (`0` = cursor to end, `1` = start to cursor, `2` = whole line).
	Function is eraseLine(Int is mode){
		if({ cursorRow < 0 || cursorRow >= rows }, { return; });
		local Array of TerminalCell is rowArr: screen:get(index: cursorRow);
		local Int is startC: if({ mode == 0 }, { cursorCol }, { 0 });
		local Int is endC: if({ mode == 1 }, { cursorCol + 1 }, { cols });
		if({ startC < 0 }, { startC: 0; });
		if({ endC > cols }, { endC: cols; });
		local Int is c: startC;
		while({ c < endC }, {
			clearCell(cell: rowArr:get(index: c));
			c: c + 1;
		});
	}

	## Resizes the screen grid to [newCols]x[newRows], preserving existing cell content.
	Function is resize(Int is newCols, Int is newRows){
		local Int is nc: if({ newCols > 1 }, { newCols }, { 2 });
		local Int is nr: if({ newRows > 1 }, { newRows }, { 2 });
		if({ nc == cols && nr == rows }, { return; });

		local Array of Array of TerminalCell is nextScreen: Array();
		local Int is r: 0;
		while({ r < nr }, {
			local Array of TerminalCell is newRow: makeBlankRow(width: nc);
			if({ r < screen:length() }, {
				local Array of TerminalCell is oldRow: screen:get(index: r);
				local Int is copyW: if({ oldRow:length() < nc }, { oldRow:length() }, { nc });
				local Int is c: 0;
				while({ c < copyW }, {
					newRow:set(index: c, item: oldRow:get(index: c));
					c: c + 1;
				});
			});
			nextScreen:add(item: newRow);
			r: r + 1;
		});
		screen: nextScreen;
		cols: nc;
		rows: nr;
		moveCursor(row: cursorRow, col: cursorCol);
	}

	## Scrolls the viewport by [deltaLines] (`>0` scrolls up into scrollback, `<0` scrolls back toward live bottom).
	Function is scrollViewBy(Int is deltaLines){
		scrollOffset: scrollOffset + deltaLines;
		if({ scrollOffset < 0 }, { scrollOffset: 0; });
		if({ scrollOffset > scrollback:length() }, { scrollOffset: scrollback:length(); });
	}

	## Returns the total number of scrollable lines (`scrollback + rows` on main screen, `rows` on alt screen).
	Function of Int is totalLines(){
		if({ inAltScreen }, { return rows; });
		return scrollback:length() + rows;
	}

	## Returns the row at global index [globalRow] (`0..totalLines()-1`).
	Function of Array of TerminalCell is lineAt(Int is globalRow){
		if({ inAltScreen }, {
			if({ globalRow >= 0 && globalRow < screen:length() }, {
				return screen:get(index: globalRow);
			});
			return makeBlankRow(width: cols);
		});
		local Int is sbLen: scrollback:length();
		if({ globalRow >= 0 && globalRow < sbLen }, {
			return scrollback:get(index: globalRow);
		});
		local Int is screenIdx: globalRow - sbLen;
		if({ screenIdx >= 0 && screenIdx < screen:length() }, {
			return screen:get(index: screenIdx);
		});
		return makeBlankRow(width: cols);
	}

	## Returns the row at visible index [viewRow] (`0..rows-1`), accounting for [scrollOffset].
	Function of Array of TerminalCell is visibleRow(Int is viewRow){
		if({ inAltScreen }, {
			if({ viewRow >= 0 && viewRow < screen:length() }, {
				return screen:get(index: viewRow);
			});
			return makeBlankRow(width: cols);
		});
		local Int is sbLen: scrollback:length();
		local Int is globalIdx: sbLen - scrollOffset + viewRow;
		if({ globalIdx >= 0 && globalIdx < sbLen }, {
			return scrollback:get(index: globalIdx);
		});
		local Int is screenIdx: globalIdx - sbLen;
		if({ screenIdx >= 0 && screenIdx < screen:length() }, {
			return screen:get(index: screenIdx);
		});
		return makeBlankRow(width: cols);
	}

	## Returns plain trimmed text of screen row [rowIdx] (useful for tests and copy/paste).
	Function of String is rowText(Int is rowIdx){
		if({ rowIdx < 0 || rowIdx >= screen:length() }, { return ''; });
		local Array of TerminalCell is rowArr: screen:get(index: rowIdx);
		local String is out: '';
		local Int is c: 0;
		while({ c < rowArr:length() }, {
			out: "{{out}}{{rowArr:get(index: c):ch}}";
			c: c + 1;
		});
		return out:trim();
	}
}
