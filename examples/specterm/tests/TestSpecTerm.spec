#! specunit: suite
#! Unit tests for SpecTerm: [TerminalBuffer], [AnsiParser], [Pty], and [TerminalView].

Class of SpecUnitTest is TestSpecTerm{
	replace [String] is namespace: ['specterm', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', Pty],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, ThemePreset]],
		['base', 'scrap', [ScrollView, TabBar]],
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode, KeyMod, SuitCanvas]],
		['base', 'suit', 'layout', [Align, Column, Constraints, Node, Rect, Size, ZStack]],
		['base', 'wardrobe', 'terminal', [AnsiParser, TerminalBuffer, TerminalCell, TerminalPalette, TerminalView]],
		['specterm', 'util', [TermIcons, TermSettingsStore, TermStrings]],
		['specterm', 'coordinator', [SpecTermCoordinator, TerminalSessionCoordinator]],
		['specterm', 'coordinator', 'interfaces', [ISpecTermCoordinator, ITerminalSessionCoordinator]],
		['specterm', 'view', [TermMenuBar, TermRenamePopover, TermStatusBar, TermTab]]
	];

	replace [Str] is testGroup: ['examples', 'specterm'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Verifies TerminalBuffer writing, wrapping, scrollback, erase, and resize.
	Function is testTerminalBufferWrapScrollAndResize(){
		local TerminalBuffer is buf: (cols: 6, rows: 3);
		local AnsiParser is parser: ();
		parser:feed(chunk: "123456AB\r\nLine2\r\nLine3\r\nLine4", buf: buf);

		Assert:isTrue(buf:scrollback:length() >= 1);
		Assert:areEqualString('Line2', buf:rowText(rowIdx: 0));
		Assert:areEqualString('Line3', buf:rowText(rowIdx: 1));
		Assert:areEqualString('Line4', buf:rowText(rowIdx: 2));

		buf:scrollViewBy(deltaLines: 1);
		Assert:areEqualInt(1, buf:scrollOffset);
		buf:scrollViewBy(deltaLines: -10);
		Assert:areEqualInt(0, buf:scrollOffset);

		buf:resize(newCols: 10, newRows: 4);
		Assert:areEqualInt(10, buf:cols);
		Assert:areEqualInt(4, buf:rows);
		Assert:areEqualString('Line2', buf:rowText(rowIdx: 0));
	}

	## Verifies AnsiParser handles SGR colors (16/256/RGB), cursor moves, erase, and OSC title.
	Function is testAnsiParserSgrCursorAndOsc(){
		local TerminalBuffer is buf: (cols: 40, rows: 10);
		local AnsiParser is parser: ();
		local String is esc: String:fromCodePoint(code: 27);
		local String is bel: String:fromCodePoint(code: 7);

		parser:feed(chunk: "{{esc}}]2;SpecShell{{bel}}{{esc}}[1;31mRed{{esc}}[0m {{esc}}[38;2;10;20;30mRGB{{esc}}[0m", buf: buf);
		Assert:areEqualString('SpecShell', buf:title);
		Assert:areEqualString('Red RGB', buf:rowText(rowIdx: 0));
		local TerminalPalette is pal: ();
		local TerminalCell is redCell: buf:screen:get(index: 0):get(index: 0);
		Assert:isTrue(redCell:bold);
		Assert:areEqualInt(pal:ansi16(idx: 1), redCell:fgArgb);
		local TerminalCell is rgbCell: buf:screen:get(index: 0):get(index: 4);
		Assert:areEqualInt(pal:packRgb(r: 10, g: 20, b: 30), rgbCell:fgArgb);

		parser:feed(chunk: "{{esc}}[2;5HHi{{esc}}[?25l", buf: buf);
		Assert:isFalse(buf:cursorVisible);
		Assert:areEqualInt(1, buf:cursorRow);
		Assert:areEqualString('Hi', buf:rowText(rowIdx: 1));
	}

	## Verifies POSIX Pty spawns a real shell command, captures output, resizes, and closes cleanly.
	Function is testPtySpawnReadWriteAndClose(){
		local Pty is pty: ();
		local String is shCmd: if({ Process:osName() == 'windows' }, { 'cmd.exe' }, { '/bin/sh' });
		local String is shFlag: if({ Process:osName() == 'windows' }, { '/c' }, { '-c' });
		local Boolean is ok: pty:spawn(
			command: shCmd,
			args: Array([shFlag, 'echo hello_specterm_pty']),
			cols: 80,
			rows: 24
		);
		Assert:isTrue(ok);
		pty:resize(cols: 100, rows: 30);

		local String is collected: '';
		local Int is tries: 0;
		while { tries < 80 && !collected:contains(needle: 'hello_specterm_pty') } {
			local String is ch: pty:readChunk(maxBytes: 1024);
			if { ch:length() > 0 } then {
				collected: "{{collected}}{{ch}}";
			} else {
				Process:sleep(milliseconds: 15);
			}
			tries: tries + 1;
		}
		pty:close();
		Assert:isTrue(collected:contains(needle: 'hello_specterm_pty'));
	}

	## Verifies TerminalView measures, arranges, paints, and handles scroll events cleanly.
	Function is testTerminalViewMeasurePaintAndEvents(){
		local TerminalSessionCoordinator is vm: ();
		local ITerminalSessionCoordinator is iface: vm;
		Assert:isFalse(vm:isStopping());
		Assert:isFalse(vm:isExited());
		vm:parser:feed(chunk: "Welcome to SpecTerm\r\n> ", buf: iface:getBuffer());
		local TerminalView is tv: (session: iface);
		Assert:isTrue(tv:accessibleRole() == AccessibleRole:TEXT_AREA);
		tv:viewportH: 400;
		local Size is sz: tv:measure(c: Constraints(minW: 0, maxW: 640, minH: 0, maxH: 400));
		Assert:areEqualInt(640, sz:width);
		Assert:areEqualInt(400, sz:height);
		Assert:areEqualInt(DrawContext:measureHeight(pixelHeight: tv:fontPx, mono: true), tv:cellH);
		tv:arrange(bounds: Rect(x: 0, y: 0, width: 640, height: 400));
		Assert:isTrue(vm:buffer:cols >= 40);
		Assert:isTrue(vm:buffer:rows >= 15);

		local SuitCanvas is canvas: (width: 640, height: 400);
		local DrawContext is ctx: (canvas: canvas);
		tv:paint(ctx: ctx);
		# Overwrite-mode cursor (solid block) paints cleanly too
		tv:overwriteMode: true;
		tv:paint(ctx: ctx);
		tv:overwriteMode: false;
		# Zero-sized pre-layout arrange must NOT shrink cols/rows or clamp cursor
		local Int is colsBefore: vm:buffer:cols;
		local Int is curColBefore: vm:buffer:cursorCol;
		tv:onArrange(bounds: Rect(x: 0, y: 0, width: 0, height: 0));
		Assert:areEqualInt(colsBefore, vm:buffer:cols);
		Assert:areEqualInt(curColBefore, vm:buffer:cursorCol);
		Assert:isTrue(tv:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 20, y: 20)));
		canvas:dispose();
	}

	## Verifies multi-byte UTF-8 box-drawing characters occupy one cell each without corruption.
	Function is testUtf8BoxDrawingAndInsertDeleteEditing(){
		local TerminalBuffer is buf: (cols: 20, rows: 5);
		local AnsiParser is parser: ();
		local String is esc: String:fromCodePoint(code: 27);

		# 5 UTF-8 box characters must advance cursorCol by exactly 5 (not 15 bytes)
		parser:feed(chunk: '╭───╮', buf: buf);
		Assert:areEqualInt(5, buf:cursorCol);
		Assert:areEqualString('╭───╮', buf:rowText(rowIdx: 0));

		# CSI P (DCH) and CSI @ (ICH) and CSI 4h/4l (IRM)
		parser:feed(chunk: "\r\nabcde", buf: buf);
		Assert:areEqualString('abcde', buf:rowText(rowIdx: 1));
		parser:feed(chunk: "{{esc}}[2;3H{{esc}}[P", buf: buf);
		Assert:areEqualString('abde', buf:rowText(rowIdx: 1));
		parser:feed(chunk: "{{esc}}[4hX{{esc}}[4l", buf: buf);
		Assert:areEqualString('abXde', buf:rowText(rowIdx: 1));
	}

	## Verifies TermSettingsStore theme/scale/font persistence and TermMenuBar construction.
	Function is testSettingsStoreAndMenuBar(){
		local String is tmpPath: '/tmp/test_specterm_settings.json';
		local TermSettingsStore is store: (overridePath: tmpPath);
		store:saveThemePreset(preset: ThemePreset:LIGHT);
		store:saveUiScale(scale: 1.5);
		store:saveFontPt(pt: 16.0);

		local TermSettingsStore is reloaded: (overridePath: tmpPath);
		reloaded:loadAll();
		Assert:isTrue(reloaded:currentThemePreset() == ThemePreset:LIGHT);
		Assert:isTrue(reloaded:uiScale > 1.49 && reloaded:uiScale < 1.51);
		Assert:isTrue(reloaded:fontPt > 15.9 && reloaded:fontPt < 16.1);

		local TermMenuBar is mb: TermMenuBar:build(
			onNewShell: {},
			onExit: {},
			onThemePreset: local Function(ThemePreset is _p){},
			onUiScale: local Function(Float is _s){},
			onFontPt: local Function(Float is _f){},
			onFontDelta: local Function(Float is _d){},
			onAbout: {},
			isDark: false,
			uiScale: 1.5,
			fontPt: 16.0
		);
		Assert:areEqualInt(3, mb:menuBar:menus:length());
		Assert:areEqualString(TermStrings:MENU_NEW_SHELL, mb:menuBar:menus:get(index: 0):children:get(index: 0):label);
		Assert:isTrue(TermIcons:shared:appIcon:contains(needle: '<svg'));
	}

	## Verifies Cleo --pretty live frame rendering: synchronized output, cursor-up rewind,
	## eraseLine, 256-color fg+bg, dim SGR, ESC(B charset designation, and split UTF-8 chunks.
	Function is testCleoPrettyLiveFrameUpdates(){
		local TerminalBuffer is buf: (cols: 20, rows: 10);
		local AnsiParser is parser: ();
		local String is esc: String:fromCodePoint(code: 27);

		# Frame 1: 4-line Cleo box (width 20) with sync-update, 256-color fg+bg, dim, and ESC(B
		local String is f1: "{{esc}}[?2026h{{esc}}(B{{esc}}[2K╭─ specunit ───────╮\r\n{{esc}}[2K│ {{esc}}[38;5;254;48;5;237mRunning 1/2{{esc}}[0m      │\r\n{{esc}}[2K│ {{esc}}[2m████░░░░░░{{esc}}[22m 50%   │\r\n{{esc}}[2K╰──────────────────╯\r\n{{esc}}[?2026l";
		# Feed split across chunk boundary mid-UTF-8 (cut right inside '╭')
		parser:feed(chunk: f1:substring(start: 0, end: 18), buf: buf);
		parser:feed(chunk: f1:substring(start: 18, end: f1:length()), buf: buf);

		Assert:areEqualString('╭─ specunit ───────╮', buf:rowText(rowIdx: 0));
		Assert:areEqualString('│ Running 1/2      │', buf:rowText(rowIdx: 1));
		Assert:areEqualString('│ ████░░░░░░ 50%   │', buf:rowText(rowIdx: 2));
		Assert:areEqualString('╰──────────────────╯', buf:rowText(rowIdx: 3));
		Assert:areEqualInt(4, buf:cursorRow);
		Assert:isTrue(buf:screen:get(index: 2):get(index: 2):dim);
		Assert:isFalse(buf:screen:get(index: 2):get(index: 13):dim);

		# Frame 2: Cleo rewinds 4 lines with ESC[4A\r and overwrites in place
		local String is f2: "{{esc}}[?2026h{{esc}}[4A\r{{esc}}[2K╭─ specunit ───────╮\r\n{{esc}}[2K│ Done 2/2 ✔       │\r\n{{esc}}[2K│ ██████████ 100%  │\r\n{{esc}}[2K╰──────────────────╯\r\n{{esc}}[0J{{esc}}[?2026l";
		parser:feed(chunk: f2, buf: buf);

		Assert:areEqualString('╭─ specunit ───────╮', buf:rowText(rowIdx: 0));
		Assert:areEqualString('│ Done 2/2 ✔       │', buf:rowText(rowIdx: 1));
		Assert:areEqualString('│ ██████████ 100%  │', buf:rowText(rowIdx: 2));
		Assert:areEqualString('╰──────────────────╯', buf:rowText(rowIdx: 3));
		Assert:areEqualInt(4, buf:cursorRow);
	}

	## Verifies alternate screen buffer (?1049h/?1049l) and save/restore cursor (ESC 7/8).
	Function is testAltScreenEnterLeaveAndSaveRestoreCursor(){
		local TerminalBuffer is buf: (cols: 30, rows: 6);
		local AnsiParser is parser: ();
		local String is esc: String:fromCodePoint(code: 27);

		parser:feed(chunk: "MainLine0\r\nMainLine1", buf: buf);
		Assert:areEqualString('MainLine0', buf:rowText(rowIdx: 0));
		Assert:areEqualString('MainLine1', buf:rowText(rowIdx: 1));

		# Enter alt screen: main content hidden, scrollback untouched
		parser:feed(chunk: "{{esc}}[?1049hAltContent", buf: buf);
		Assert:isTrue(buf:inAltScreen);
		Assert:areEqualString('AltContent', buf:rowText(rowIdx: 0));
		Assert:areEqualString('', buf:rowText(rowIdx: 1));

		# Leave alt screen: main screen and cursor restored
		parser:feed(chunk: "{{esc}}[?1049l", buf: buf);
		Assert:isFalse(buf:inAltScreen);
		Assert:areEqualString('MainLine0', buf:rowText(rowIdx: 0));
		Assert:areEqualString('MainLine1', buf:rowText(rowIdx: 1));

		# ESC 7 / ESC 8 save and restore cursor
		parser:feed(chunk: "{{esc}}[3;4H{{esc}}7{{esc}}[1;1H{{esc}}8", buf: buf);
		Assert:areEqualInt(2, buf:cursorRow);
		Assert:areEqualInt(3, buf:cursorCol);
	}

	## Verifies ScrollView integration: full content height, touchpad scrolling, and snap-to-bottom.
	Function is testTerminalViewScrollViewAndTouchpad(){
		local TerminalSessionCoordinator is vm: ();
		local TerminalView is tv: (session: vm);
		tv:viewportH: 300;
		local ScrollView is sv: (
			child: tv,
			compact: true,
			showEndCaps: true,
			showJumpButtons: false
		);
		sv:measure(c: Constraints(minW: 0, maxW: 640, minH: 0, maxH: 300));
		sv:arrange(bounds: Rect(x: 0, y: 0, width: 640, height: 300));

		local Int is li: 0;
		while { li < 60 } {
			vm:parser:feed(chunk: "Line {{li}}\r\n", buf: vm:buffer);
			li: li + 1;
		}
		Assert:isTrue(vm:buffer:scrollback:length() > 20);

		# Re-arrange ScrollView with new content height and snap to bottom
		tv:markLayoutDirty();
		sv:markLayoutDirty();
		sv:measure(c: Constraints(minW: 0, maxW: 640, minH: 0, maxH: 300));
		sv:arrange(bounds: Rect(x: 0, y: 0, width: 640, height: 300));
		sv:scrollTo(x: 0, y: 99999999, animate: false);
		local Int is bottomY: sv:scrollY;
		Assert:isTrue(bottomY > 200);

		# Hover pointer inside ScrollView, then touchpad precise scroll up moves scrollY upward
		sv:onEvent(ev: InputEvent:PointerMotion(x: 100, y: 100));
		Assert:isTrue(sv:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: -40, precise: true)));
		Assert:isTrue(sv:scrollY < bottomY);

		local SuitCanvas is canvas: (width: 640, height: 300);
		local DrawContext is ctx: (canvas: canvas);
		tv:viewportTopY: sv:bounds:y;
		sv:paint(ctx: ctx);
		canvas:dispose();
	}

	## Verifies Ctrl control-code forwarding (e.g. Ctrl+C, Ctrl+Q) and SGR mouse reporting for TUI apps.
	Function is testCtrlSequencesAndSgrMouseReporting(){
		local TerminalSessionCoordinator is vm: ();
		local TerminalView is tv: (session: vm);
		tv:viewportH: 300;
		tv:measure(c: Constraints(minW: 0, maxW: 640, minH: 0, maxH: 300));
		tv:arrange(bounds: Rect(x: 0, y: 0, width: 640, height: 300));

		# Raw control code 3 (Ctrl+C) and 17 (Ctrl+Q) delivered by X11/Wayland
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: 3, pressed: true, mods: KeyMod:CTRL)));
		Assert:areEqualString(String:fromCodePoint(code: 3), tv:lastSentInput);
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: 17, pressed: true, mods: KeyMod:CTRL)));
		Assert:areEqualString(String:fromCodePoint(code: 17), tv:lastSentInput);

		# Tab passes '\t' when focused, Shift+Tab passes '\e[Z', and Tab is ignored when unfocused
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: KeyCode:TAB, pressed: true, mods: 0)));
		Assert:areEqualString("\t", tv:lastSentInput);
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: KeyCode:TAB, pressed: true, mods: KeyMod:SHIFT)));
		Assert:areEqualString("{{String:fromCodePoint(code: 27)}}[Z", tv:lastSentInput);
		tv:setFocused(next: false);
		Assert:isFalse(tv:onEvent(ev: InputEvent:Key(key: KeyCode:TAB, pressed: true, mods: 0)));
		tv:setFocused(next: true);

		# Enable SGR any-event mouse tracking (?1003h + ?1006h as used by theoedit)
		local String is esc: String:fromCodePoint(code: 27);
		vm:parser:feed(chunk: "{{esc}}[?1003h{{esc}}[?1006h", buf: vm:buffer);
		Assert:isTrue(vm:buffer:mouseTracking);
		Assert:isTrue(vm:buffer:mouseAnyEvent);
		Assert:isTrue(vm:buffer:mouseSgr);

		# Left click emits SGR mouse press sequence \e[<0;col;rowM
		Assert:isTrue(tv:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 20, y: 20)));
		Assert:isTrue(tv:lastSentInput:startsWith(prefix: "{{esc}}[<0;"));
		Assert:isTrue(tv:lastSentInput:endsWith(suffix: 'M'));

		# Release emits \e[<0;col;rowm
		Assert:isTrue(tv:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 20, y: 20)));
		Assert:isTrue(tv:lastSentInput:startsWith(prefix: "{{esc}}[<0;"));
		Assert:isTrue(tv:lastSentInput:endsWith(suffix: 'm'));

		# Kitty keyboard protocol (\e[>11u as used by theoedit): Ctrl+M -> \e[109;5u, Ctrl+Q -> \e[113;5u, Ctrl+Left -> \e[1;5D
		vm:parser:feed(chunk: "{{esc}}[>11u", buf: vm:buffer);
		Assert:areEqualInt(11, vm:buffer:kittyKeyboardFlags);
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: 109, pressed: true, mods: KeyMod:CTRL)));
		Assert:areEqualString("{{esc}}[109;5u", tv:lastSentInput);
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: 113, pressed: true, mods: KeyMod:CTRL)));
		Assert:areEqualString("{{esc}}[113;5u", tv:lastSentInput);
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: KeyCode:LEFT, pressed: true, mods: KeyMod:CTRL)));
		Assert:areEqualString("{{esc}}[1;5D", tv:lastSentInput);
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: 102, pressed: true, mods: KeyMod:ALT)));
		Assert:areEqualString("{{esc}}[102;3u", tv:lastSentInput);

		# Pop Kitty keyboard mode (\e[<u) returns to legacy control bytes
		vm:parser:feed(chunk: "{{esc}}[<u", buf: vm:buffer);
		Assert:areEqualInt(0, vm:buffer:kittyKeyboardFlags);
		Assert:isTrue(tv:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL)));
		Assert:areEqualString(String:fromCodePoint(code: 3), tv:lastSentInput);

		# Geometric box-drawing & block-element painting
		vm:parser:feed(chunk: "╭─╮\r\n│█│\r\n╰─╯", buf: vm:buffer);
		local SuitCanvas is canvas: (width: 640, height: 300);
		local DrawContext is ctx: (canvas: canvas);
		tv:paint(ctx: ctx);
		canvas:dispose();
	}

	## Verifies standalone TabBar, TermRenamePopover, full-height layout, and TermStatusBar toggles.
	Function is testStatusBarAndFullHeightTabbedLayout(){
		local TerminalSessionCoordinator is coord1: ();
		local TermTab is tab1: (title: 'Shell 1', coord: coord1);
		local TermTab is tab2: (title: 'Shell 2', coord: TerminalSessionCoordinator());
		tab2:scroll:visible: false;
		local TabBar is tb: (
			tabs: Array([tab1:title, tab2:title]),
			selectedIndex: 0,
			closable: true,
			draggable: true
		);
		local Int is renamedIdx: -1;
		local String is renamedTitle: '';
		local TermRenamePopover is pop: (
			anchor: tb as Node,
			onRename: local Function(Int is idx, String is nextTitle){
				renamedIdx: idx;
				renamedTitle: nextTitle;
			},
			onClose: {}
		);
		local ZStack is host: (children: Array([tab1:scroll as Node, tab2:scroll as Node]));
		local TermStatusBar is sb: TermStatusBar:build(
			onToggleScrollLock: { tab1:scrollLocked: !tab1:scrollLocked; },
			onToggleInsertMode: { coord1:buffer:insertMode: !coord1:buffer:insertMode; }
		);
		local TermMenuBar is mb: TermMenuBar:build(
			onNewShell: {},
			onExit: {},
			onThemePreset: local Function(ThemePreset is _p){},
			onUiScale: local Function(Float is _s){},
			onFontPt: local Function(Float is _f){},
			onFontDelta: local Function(Float is _d){},
			onAbout: {}
		);

		local Column is rootCol: (gapPt: 0.0, crossAlign: Align:STRETCH);
		rootCol:addChildFlex(child: mb:menuBar as Node, expand: false);
		rootCol:addChildFlex(child: pop:popover as Node, expand: false);
		rootCol:addChildFlex(child: host as Node, expand: true);
		rootCol:addChildFlex(child: sb:bar as Node, expand: false);

		rootCol:measure(c: Constraints(minW: 920, maxW: 920, minH: 700, maxH: 700));
		rootCol:arrange(bounds: Rect(x: 0, y: 0, width: 920, height: 700));
		tab1:syncViewportAndScrollBottom();

		# Standalone TabBar + ZStack host must fill remaining height (> 550px in a 700px window)
		Assert:isTrue(tab1:scroll:bounds:height > 550);
		Assert:isTrue(coord1:buffer:rows > 24);

		# Rename popover pre-fills title and commits on Enter key
		pop:openForTab(idx: 1, currentTitle: 'Shell 2');
		Assert:isTrue(pop:popover:isOpen);
		Assert:areEqualString('Shell 2', pop:input:text);
		pop:input:text: 'Build Shell';
		Assert:isTrue(pop:input:onEvent(ev: InputEvent:Key(key: KeyCode:ENTER, pressed: true, mods: 0)));
		Assert:areEqualInt(1, renamedIdx);
		Assert:areEqualString('Build Shell', renamedTitle);
		Assert:isFalse(pop:popover:isOpen);

		# Status bar reflects rows/cols, cursor position, Scroll Lock, and INS/OVR state (defaults to INS)
		coord1:parser:feed(chunk: "Hello\r\nWorld", buf: coord1:buffer);
		sb:updateFrom(buf: coord1:buffer, scrollLocked: false, overwriteMode: tab1:overwriteMode);
		Assert:isTrue(sb:bar:leftText:contains(needle: "Rows: {{coord1:buffer:rows}}"));
		Assert:isTrue(sb:bar:leftText:contains(needle: "Cols: {{coord1:buffer:cols}}"));
		Assert:isTrue(sb:bar:leftText:contains(needle: 'Row 2, Col 6'));
		Assert:isFalse(sb:scrollLockBtn:selected);
		Assert:isFalse(sb:insertModeBtn:selected);
		Assert:areEqualString(TermStrings:STATUS_INSERT, sb:insertModeBtn:label);

		# Toggle Scroll Lock & Overwrite Mode (must NOT corrupt VT100 buf:insertMode)
		tab1:scrollLocked: true;
		tab1:toggleOverwriteMode();
		sb:updateFrom(buf: coord1:buffer, scrollLocked: tab1:scrollLocked, overwriteMode: tab1:overwriteMode);
		Assert:isTrue(sb:scrollLockBtn:selected);
		Assert:isTrue(sb:insertModeBtn:selected);
		Assert:areEqualString(TermStrings:STATUS_OVERWRITE, sb:insertModeBtn:label);
		Assert:isFalse(coord1:buffer:insertMode);

		# In overwrite mode with text ahead of cursor, typing sends Delete (ESC[3~) + char; at EOL sends char only
		local String is esc: String:fromCodePoint(code: 27);
		coord1:buffer:moveCursor(row: 1, col: 0);
		Assert:isTrue(tab1:view:onEvent(ev: InputEvent:TextChar(codepoint: 88, mods: 0)));
		Assert:areEqualString("{{esc}}[3~X", tab1:view:lastSentInput);
		coord1:buffer:moveCursor(row: 1, col: 5);
		Assert:isTrue(tab1:view:onEvent(ev: InputEvent:TextChar(codepoint: 89, mods: 0)));
		Assert:areEqualString('Y', tab1:view:lastSentInput);
	}

	## Verifies SpecTermCoordinator tab lifecycle: add, select, rename, reorder, and close.
	Function is testSpecTermCoordinatorTabLifecycle(){
		local TabBar is tb: (closable: true, draggable: true);
		local ZStack is host: ();
		local TermStatusBar is sb: TermStatusBar:build(onToggleScrollLock: {}, onToggleInsertMode: {});
		local SpecTermCoordinator is coord: (tabBar: tb, termHost: host, statusBar: sb);
		local ISpecTermCoordinator is iface: coord;

		coord:addShellTab();
		coord:addShellTab();
		Assert:areEqualInt(2, iface:tabCount());
		Assert:areEqualInt(1, iface:activeTabIndex());

		iface:renameTab(idx: 1, nextTitle: 'Logs');
		Assert:areEqualString('Logs', iface:tabTitle(idx: 1));

		iface:reorderTab(fromIdx: 1, toIdx: 0);
		Assert:areEqualString('Logs', iface:tabTitle(idx: 0));
		Assert:areEqualInt(0, iface:activeTabIndex());

		Assert:isFalse(iface:closeTab(idx: 1));
		Assert:areEqualInt(1, iface:tabCount());
		Assert:isTrue(iface:closeTab(idx: 0));
	}
}
