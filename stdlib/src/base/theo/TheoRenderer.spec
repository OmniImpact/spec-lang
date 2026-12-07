#! Package base:theo
#! Full-screen synchronized ANSI renderer for [TheoBuffer].

Class is TheoRenderer{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [TheoBuffer, TheoCell, TheoColor]],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()]
	];

	Boolean is cursorVisible: false;
	Int is cursorX: 0;
	Int is cursorY: 0;
	Int is cursorStyle: 0;
	String is cursorColor: '';

	## Initializes a new [TheoRenderer] instance.
	replace Function is init(){
	}

	## Executes enter alt screen mode.
	Function is enterAltScreenMode(){
		Output:consOut(text: "{{enterAltScreen()}}{{clearScreen()}}{{hideCursor()}}{{esc()}}[>11u{{esc()}}[?1003h{{esc()}}[?1006h");
	}

	## Executes exit alt screen mode.
	Function is exitAltScreenMode(){
		Output:consOut(text: "{{esc()}}[?1006l{{esc()}}[?1003l{{esc()}}[<u{{Ansi:cursorStyle(style: 0)}}{{resetCursorColor()}}{{showCursor()}}{{exitAltScreen()}}");
	}

	## Sets cursor using [visible], [x], [y], [style], ....
	Function is setCursor(Boolean is visible, Int is x: 0, Int is y: 0, Int is style: 0, String is color: ''){
		cursorVisible: visible;
		cursorX: x;
		cursorY: y;
		cursorStyle: style;
		cursorColor: color;
	}

	## Renders the full [buffer] inside a synchronized update frame.
	Function is render(TheoBuffer is buffer){
		local Array of String is frameParts: Array();
		frameParts:add(item: beginSyncUpdate());
		frameParts:add(item: hideCursor());
		local Int is y: 0;
		while { y < buffer:height } {
			frameParts:add(item: moveTo(row: y + 1, col: 1));
			local TheoColor is curFg: TheoColor:none();
			local TheoColor is curBg: TheoColor:none();
			local Boolean is curBold: false;
			local Boolean is curUnder: false;
			local Boolean is curRev: false;
			local Int is x: 0;
			while { x < buffer:width } {
				local TheoCell is c: buffer:cellAt(x: x, y: y);
				if { !c:fg:equals(other: curFg) || !c:bg:equals(other: curBg) || c:bold != curBold || c:underline != curUnder || c:reverse != curRev } then {
					frameParts:add(item: reset());
					if { c:bold } then { frameParts:add(item: bold()); }
					if { c:underline } then { frameParts:add(item: "{{esc()}}[4m"); }
					if { c:reverse } then { frameParts:add(item: "{{esc()}}[7m"); }
					if { c:fg:isSet() } then { frameParts:add(item: c:fg:fgSeq()); }
					if { c:bg:isSet() } then { frameParts:add(item: c:bg:bgSeq()); }
					curFg: c:fg;
					curBg: c:bg;
					curBold: c:bold;
					curUnder: c:underline;
					curRev: c:reverse;
				}
				frameParts:add(item: c:ch);
				x: x + 1;
			}
			frameParts:add(item: reset());
			y: y + 1;
		}
		if { cursorVisible } then {
			frameParts:add(item: Ansi:cursorStyle(style: cursorStyle));
			if { cursorColor != '' } then {
				frameParts:add(item: Ansi:cursorColor(color: cursorColor));
			} else {
				frameParts:add(item: resetCursorColor());
			}
			frameParts:add(item: moveTo(row: cursorY + 1, col: cursorX + 1));
			frameParts:add(item: showCursor());
		}
		frameParts:add(item: endSyncUpdate());
		Output:consOut(text: frameParts:join(separator: ''));
	}
}
