#! specunit: suite
#! Unit tests for base:wardrobe:terminal (TerminalBuffer, AnsiParser, TerminalPalette, TerminalView).

Class of SpecUnitTest, SpecLintOverrides is TestWardrobeTerminal{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]],
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode]],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Size]],
		['base', 'wardrobe', 'terminal', [AnsiParser, TerminalBuffer, TerminalCell, TerminalPalette, TerminalView]]
	];

	replace [LintOverride] is lintOverrides: [
		LintOverride(
			rule: LintRuleId:PREFER_COMPOSITION,
			targets: [LintTarget:Member(name: 'testTerminalViewTracksParentBoundsOverStaleViewport')]
		)
	];

	replace [Str] is testGroup: ['stdlib', 'wardrobe'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testAnsiParserWritesToBuffer(){
		local TerminalBuffer is buf: (cols: 40, rows: 10);
		local AnsiParser is parser: ();
		local String is esc: String:fromCodePoint(code: 27);
		parser:feed(chunk: "{{esc}}[31mHello{{esc}}[0m World", buf: buf);
		local TerminalCell is c0: buf:screen:get(index: 0):get(index: 0);
		local TerminalCell is c6: buf:screen:get(index: 0):get(index: 6);
		Assert:areEqualString('H', c0:ch);
		Assert:isTrue(c0:hasCustomFg);
		Assert:areEqualString('W', c6:ch);
		Assert:isFalse(c6:hasCustomFg);
	}

	Function is testPaletteDefaultsAnd256(){
		local TerminalPalette is pal: ();
		Assert:areEqualInt(TerminalPalette:DARK_BG, pal:defaultBg());
		pal:dark: false;
		Assert:areEqualInt(TerminalPalette:LIGHT_BG, pal:defaultBg());
		Assert:areEqualInt(pal:ansi16(idx: 1), pal:color256(code: 1));
	}

	Function is testTerminalViewRoleLayoutAndKeyForwarding(){
		local StubTerminalSession is sess: ();
		local TerminalView is tv: (session: sess);
		Assert:areEqualInt(AccessibleRole:TEXT_AREA:value(), tv:accessibleRole():value());
		Assert:isTrue(tv:canFocus());
		Assert:isTrue(tv:isFocused());

		local Size is sz: tv:measure(c: Constraints(minW: 0, maxW: 640, minH: 0, maxH: 400));
		Assert:isTrue(sz:width > 0 && sz:height > 0);
		tv:arrange(bounds: Rect(x: 0, y: 0, width: 640, height: 400));
		Assert:isTrue(sess:lastCols > 0 && sess:lastRows > 0);

		local InputEvent is enterEv: InputEvent:Key(key: KeyCode:ENTER, mods: 0, pressed: true);
		Assert:isTrue(tv:onEvent(ev: enterEv));
		Assert:areEqualString("\r", sess:lastInput);
	}

	Function is testTerminalViewTracksParentBoundsOverStaleViewport(){
		local StubTerminalSession is sess: ();
		local TerminalView is tv: (session: sess);
		local Node is host: ();
		host:addChild(child: tv);

		# Simulate stale 4-line viewport values after the container expands
		tv:viewportH: 80;
		tv:viewportTopY: 500;
		host:bounds: Rect(x: 0, y: 100, width: 640, height: 420);
		tv:arrange(bounds: Rect(x: 0, y: 100, width: 640, height: 420));
		Assert:isTrue(sess:lastRows > 10);
	}
}

Class of ITerminalSession is StubTerminalSession{
	merge [[String]] is using: [
		['base', 'wardrobe', 'terminal', [ITerminalSession, TerminalBuffer, TerminalPalette]]
	];

	TerminalBuffer is buf: (cols: 80, rows: 24);
	TerminalPalette is pal: ();
	Float is fontPt: 13.0;
	String is lastInput: '';
	Int is lastCols: 80;
	Int is lastRows: 24;

	replace Function of TerminalBuffer is getBuffer(){ return buf; }
	replace Function of TerminalPalette is getPalette(){ return pal; }
	replace Function of Float is getFontPt(){ return fontPt; }
	replace Function is sendInput(String is text){ lastInput: text; }
	replace Function is resize(Int is cols, Int is rows){
		lastCols: cols;
		lastRows: rows;
		buf:resize(newCols: cols, newRows: rows);
	}
}
