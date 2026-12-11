#! specunit: suite

Class of SpecUnitTest is TestTheoBuffer{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'theo', [TheoColor, TheoBuffer, TheoRenderer, KeyEvent, KeyKind, MouseEvent, MouseKind, Panel, TextArea, CodeTextArea, SyntaxTheme, Button, Row, FocusTarget]]
	];

	replace [Str] is testGroup: ['stdlib', 'theo'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testBufferDrawBoxAndClip(){
		local TheoBuffer is buf: (width: 12, height: 4);
		buf:drawBox(x: 0, y: 0, w: 12, h: 4, borderColor: TheoColor:ansi(code: 240));
		buf:setClip(x: 1, y: 1, w: 10, h: 2);
		buf:drawText(x: 1, y: 1, text: 'Hello World!');
		buf:clearClip();

		Assert:areEqualString('╭──────────╮', buf:rowText(y: 0));
		Assert:areEqualString('│Hello Worl│', buf:rowText(y: 1));
		Assert:areEqualString('│          │', buf:rowText(y: 2));
		Assert:areEqualString('╰──────────╯', buf:rowText(y: 3));
	}

	Function is testSetCellRgbDoesNotMutateSharedFillColor(){
		local TheoBuffer is buf: (width: 4, height: 2);
		buf:fillRect(x: 0, y: 0, w: 4, h: 2, fg: TheoColor:rgb(r: 1, g: 2, b: 3), bg: TheoColor:rgb(r: 10, g: 20, b: 30));
		buf:setCellRgb(x: 1, y: 0, ch: '#', fgRgb: 16711680, bgRgb: 65280);

		# The painted cell takes the new colors...
		Assert:areEqualInt(255, buf:cellAt(x: 1, y: 0):fg:c1);
		Assert:areEqualInt(255, buf:cellAt(x: 1, y: 0):bg:c2);
		# ...while every other cell filled from the same shared colors keeps them.
		Assert:areEqualInt(10, buf:cellAt(x: 0, y: 0):bg:c1);
		Assert:areEqualInt(20, buf:cellAt(x: 3, y: 1):bg:c2);
		Assert:areEqualInt(1, buf:cellAt(x: 2, y: 0):fg:c1);
	}

	Function is testSetCellRgbReusesOwnedColorsInPlace(){
		local TheoBuffer is buf: (width: 2, height: 1);
		buf:setCellRgb(x: 0, y: 0, ch: 'a', fgRgb: 1, bgRgb: 2);
		local TheoColor is ownedBg: buf:cellAt(x: 0, y: 0):bg;
		buf:setCellRgb(x: 0, y: 0, ch: 'b', fgRgb: 3, bgRgb: 4);
		Assert:isTrue(buf:cellAt(x: 0, y: 0):bg == ownedBg);
		Assert:areEqualInt(4, ownedBg:c3);

		# After setCell hands the cell a caller-owned color, setCellRgb must replace it, not mutate it.
		local TheoColor is shared: TheoColor:rgb(r: 7, g: 7, b: 7);
		buf:setCell(x: 0, y: 0, ch: 'c', bg: shared);
		buf:setCell(x: 1, y: 0, ch: 'd', bg: shared);
		buf:setCellRgb(x: 0, y: 0, ch: 'e', fgRgb: 0, bgRgb: 9);
		Assert:areEqualInt(7, shared:c3);
		Assert:areEqualInt(7, buf:cellAt(x: 1, y: 0):bg:c3);
		Assert:areEqualInt(9, buf:cellAt(x: 0, y: 0):bg:c3);
	}

	Function is testKeyEventAndRendererTypes(){
		local KeyEvent is ev: (kind: KeyKind:CHAR, key: 'm', ctrl: true);
		Assert:isTrue(ev:isChar());
		Assert:isTrue(ev:ctrl);
		Assert:areEqualString('m', ev:key);

		local TheoRenderer is r: ();
		r:setCursor(visible: true, x: 2, y: 1);
		Assert:isTrue(r:cursorVisible);
	}

	Function is testPanelScrollbarsAndTextAreaCursor(){
		local FocusTarget is ft: (initial: true);
		ft:focused: true;
		local TextArea is ta: (
			value: "line1\nline2\nline3\nline4\nline5\nline6\nline7\nline8",
			focusTarget: ft
		);
		local Panel is panel: (
			border: true,
			padding: 0,
			scrollable: true,
			child: ta
		);
		local TheoBuffer is buf: (width: 12, height: 6);
		local TheoRenderer is renderer: ();
		panel:layout(x: 0, y: 0, w: 12, h: 6);
		panel:paint(buf: buf, renderer: renderer);

		# Cursor in TextArea is blinking thin bar (style 5) in white (#ffffff)
		Assert:isTrue(renderer:cursorVisible);
		Assert:areEqualInt(5, renderer:cursorStyle);
		Assert:areEqualString('#ffffff', renderer:cursorColor);

		# Vertical scrollbar at x=10 (inside right border at x=11), y=1..4
		# 8 lines, viewport 4 -> thumbLen=2, at scrollY=0 thumb is rows 1..2 (light gray 250), track is rows 3..4 (gray 240)
		Assert:areEqualString('▐', buf:cellAt(x: 10, y: 1):ch);
		Assert:areEqualInt(250, buf:cellAt(x: 10, y: 1):fg:c1);
		Assert:areEqualInt(250, buf:cellAt(x: 10, y: 2):fg:c1);
		Assert:areEqualString('▐', buf:cellAt(x: 10, y: 3):ch);
		Assert:areEqualInt(240, buf:cellAt(x: 10, y: 3):fg:c1);
		Assert:areEqualInt(240, buf:cellAt(x: 10, y: 4):fg:c1);

		# Custom ASCII scrollbar chars and colors + horizontal scrollbar
		local TextArea is wideTa: (
			value: "0123456789abcdef\nrow2",
			focusTarget: ft
		);
		local Panel is customPanel: (
			border: false,
			padding: 0,
			scrollable: true,
			scrollTrackChar: '|',
			scrollThumbChar: '#',
			scrollHTrackChar: '-',
			scrollHThumbChar: '=',
			scrollTrackColor: TheoColor:ansi(code: 235),
			scrollThumbColor: TheoColor:ansi(code: 255),
			child: wideTa
		);
		buf:clear();
		customPanel:layout(x: 0, y: 0, w: 10, h: 4);
		customPanel:paint(buf: buf, renderer: renderer);

		# Vertical scrollbar at x=9: 2 lines fit in 3 rows -> full thumb '#'
		Assert:areEqualString('#', buf:cellAt(x: 9, y: 0):ch);
		Assert:areEqualInt(255, buf:cellAt(x: 9, y: 0):fg:c1);
		# Horizontal scrollbar at y=3: 16 chars in 9-col viewport -> thumb '=' and track '-'
		Assert:areEqualString('=', buf:cellAt(x: 0, y: 3):ch);
		Assert:areEqualInt(255, buf:cellAt(x: 0, y: 3):fg:c1);
		Assert:areEqualString('-', buf:cellAt(x: 8, y: 3):ch);
		Assert:areEqualInt(235, buf:cellAt(x: 8, y: 3):fg:c1);
	}

	Function is testMouseClickHoverAndWheel(){
		local FocusTarget is taFocus: (initial: true);
		taFocus:focused: true;
		local FocusTarget is btnFocus: ();
		local Boolean is clicked: false;
		local TextArea is ta: (
			value: "hello\n\tworld\nline3\nline4\nline5\nline6",
			focusTarget: taFocus
		);
		local Button is btn: (
			label: ' Save ',
			focusTarget: btnFocus,
			onClick: { clicked: true; }
		);
		local Row is root: (
			gap: 1,
			children: Array([btn])
		);
		local TheoBuffer is buf: (width: 20, height: 6);
		local TheoRenderer is renderer: ();

		# Test Button hover and click
		root:layout(x: 0, y: 0, w: 20, h: 1);
		Assert:isTrue(root:handleMouse(event: MouseEvent(kind: MouseKind:MOVE, x: 2, y: 0)));
		Assert:isTrue(btn:hovered);
		root:paint(buf: buf, renderer: renderer);
		Assert:areEqualInt(242, buf:cellAt(x: 1, y: 0):bg:c1);

		# Moving mouse outside button clears hover
		Assert:isTrue(root:handleMouse(event: MouseEvent(kind: MouseKind:MOVE, x: 15, y: 0)));
		Assert:isFalse(btn:hovered);
		buf:clear();
		root:paint(buf: buf, renderer: renderer);
		Assert:areEqualInt(237, buf:cellAt(x: 1, y: 0):bg:c1);

		# Clicking button triggers onClick and focuses it
		Assert:isTrue(root:handleMouse(event: MouseEvent(kind: MouseKind:PRESS, x: 2, y: 0, button: 0)));
		Assert:isTrue(clicked);

		# Test TextArea click-to-move-cursor (with tab) and wheel scroll
		ta:layout(x: 0, y: 0, w: 20, h: 3);
		Assert:isTrue(ta:handleMouse(event: MouseEvent(kind: MouseKind:PRESS, x: 6, y: 1, button: 0)));
		Assert:areEqualInt(1, ta:cursorRow);
		Assert:areEqualInt(3, ta:cursorCol);

		Assert:isTrue(ta:handleMouse(event: MouseEvent(kind: MouseKind:WHEEL_DOWN, x: 1, y: 1)));
		Assert:areEqualInt(3, ta:scrollY);
		Assert:isTrue(ta:handleMouse(event: MouseEvent(kind: MouseKind:WHEEL_UP, x: 1, y: 1)));
		Assert:areEqualInt(0, ta:scrollY);
	}

	Function is testCodeTextAreaSyntaxHighlightingAndOffscreenState(){
		local TheoRenderer is renderer: ();
		local TheoBuffer is buf: (width: 40, height: 3);

		# 1. JSON with warm default theme (key=179, string=180, number=215, boolean=202)
		local CodeTextArea is jsonTa: (
			value: "{\"name\": \"theo\", \"n\": 42, \"ok\": true}",
			filePath: 'config.json'
		);
		jsonTa:layout(x: 0, y: 0, w: 40, h: 3);
		jsonTa:paint(buf: buf, renderer: renderer);
		Assert:areEqualInt(179, buf:cellAt(x: 1, y: 0):fg:c1);
		Assert:areEqualInt(180, buf:cellAt(x: 10, y: 0):fg:c1);
		Assert:areEqualInt(215, buf:cellAt(x: 22, y: 0):fg:c1);
		Assert:areEqualInt(202, buf:cellAt(x: 32, y: 0):fg:c1);

		# 2. Spec highlighting (keyword=208, type=214, comment=137)
		buf:clear();
		local CodeTextArea is specTa: (
			value: "Class is Foo\n# comment",
			filePath: 'Foo.spec'
		);
		specTa:layout(x: 0, y: 0, w: 40, h: 3);
		specTa:paint(buf: buf, renderer: renderer);
		Assert:areEqualInt(208, buf:cellAt(x: 0, y: 0):fg:c1);
		Assert:areEqualInt(214, buf:cellAt(x: 9, y: 0):fg:c1);
		Assert:areEqualInt(137, buf:cellAt(x: 0, y: 1):fg:c1);

		# 3. Off-screen C block comment scrolled past line 0, plus custom SyntaxTheme
		buf:clear();
		local SyntaxTheme is customTheme: (comment: TheoColor:ansi(code: 100), keyword: TheoColor:ansi(code: 111));
		local CodeTextArea is cTa: (
			value: "/* start\nstill comment\n*/\nint x = 1;",
			filePath: 'main.c',
			syntaxTheme: customTheme,
			useThemeSyntax: false
		);
		cTa:scrollY: 1;
		cTa:followCursor: false;
		cTa:layout(x: 0, y: 0, w: 40, h: 3);
		cTa:paint(buf: buf, renderer: renderer);
		Assert:areEqualInt(100, buf:cellAt(x: 0, y: 0):fg:c1);
		Assert:areEqualInt(111, buf:cellAt(x: 0, y: 2):fg:c1);

		# 4. Markdown heading and off-screen fenced code block
		buf:clear();
		local CodeTextArea is mdTa: (
			value: "# Title\n```\ncode\n```",
			filePath: 'README.md'
		);
		mdTa:scrollY: 2;
		mdTa:followCursor: false;
		mdTa:layout(x: 0, y: 0, w: 40, h: 2);
		mdTa:paint(buf: buf, renderer: renderer);
		Assert:areEqualInt(180, buf:cellAt(x: 0, y: 0):fg:c1);
		Assert:areEqualInt(245, buf:cellAt(x: 0, y: 1):fg:c1);

		# 5. UTF-8 multi-byte characters in Markdown inside scrollable Panel keep scrollbar aligned
		local CodeTextArea is utfMd: (
			value: "Title — sub · item",
			filePath: 'doc.md'
		);
		local Panel is utfPanel: (
			border: true,
			padding: 0,
			scrollable: true,
			child: utfMd
		);
		local TheoBuffer is utfBuf: (width: 24, height: 5);
		utfPanel:layout(x: 0, y: 0, w: 24, h: 5);
		utfPanel:paint(buf: utfBuf, renderer: renderer);
		Assert:areEqualString('—', utfBuf:cellAt(x: 7, y: 1):ch);
		Assert:areEqualString('·', utfBuf:cellAt(x: 13, y: 1):ch);
		Assert:areEqualString(' ', utfBuf:cellAt(x: 21, y: 1):ch);
		Assert:areEqualString('▐', utfBuf:cellAt(x: 22, y: 1):ch);
		Assert:areEqualString('│', utfBuf:cellAt(x: 23, y: 1):ch);
	}
}
