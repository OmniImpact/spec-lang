#! specunit: suite
#! Unit tests for UTF-8 rune stepping and key repeat across TextEditUtil, TextInput, TextArea, TextView, and NumberInput.

Class of SpecUnitTest is TestTextEditUnicodeAndRepeat{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'signal', TextEmitter],
		['base', 'suit', [InputEvent, KeyCode, Theme]],
		['base', 'scrap', [NumberInput, TextArea, TextEditUtil, TextInput]],
		['base', 'wardrobe', TextView]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'widgets'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testTextEditUtilRuneSteppingAndWordNav(){
		local String is s: 'aé─🚀b';
		local Int is len: s:length();
		Assert:areEqualInt(1, TextEditUtil:shared:nextRuneBytePos(text: s, bytePos: 0));
		Assert:areEqualInt(3, TextEditUtil:shared:nextRuneBytePos(text: s, bytePos: 1));
		Assert:areEqualInt(6, TextEditUtil:shared:nextRuneBytePos(text: s, bytePos: 3));
		Assert:areEqualInt(10, TextEditUtil:shared:nextRuneBytePos(text: s, bytePos: 6));
		Assert:areEqualInt(len, TextEditUtil:shared:nextRuneBytePos(text: s, bytePos: 10));

		Assert:areEqualInt(10, TextEditUtil:shared:prevRuneBytePos(text: s, bytePos: len));
		Assert:areEqualInt(6, TextEditUtil:shared:prevRuneBytePos(text: s, bytePos: 10));
		Assert:areEqualInt(3, TextEditUtil:shared:prevRuneBytePos(text: s, bytePos: 6));
		Assert:areEqualInt(1, TextEditUtil:shared:prevRuneBytePos(text: s, bytePos: 3));
		Assert:areEqualInt(0, TextEditUtil:shared:prevRuneBytePos(text: s, bytePos: 1));

		local String is w: 'café─foo';
		local Int is wl: TextEditUtil:shared:wordLeftPos(text: w, pos: w:length());
		Assert:areEqualString('foo', w:substring(start: wl, end: w:length()));
		local Int is wr: TextEditUtil:shared:wordRightPos(text: w, pos: 0);
		Assert:areEqualString('caf', w:substring(start: 0, end: wr));
	}

	Function is testTextInputUnicodeBackspaceDeleteArrows(){
		local TextInput is ti: (text: 'aé─🚀b');
		ti:setFocused(next: true);
		Assert:areEqualInt(ti:text:length(), ti:cursor);

		# Backspace deletes 'b', then 4-byte 🚀, then 3-byte ─, then 2-byte é in one press each
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('aé─🚀', ti:text);
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('aé─', ti:text);
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('aé', ti:text);
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('a', ti:text);

		# Left + Delete over multi-byte rune
		ti:setText(next: 'x🚀y');
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:END, pressed: true, mods: 0));
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:LEFT, pressed: true, mods: 0));
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:LEFT, pressed: true, mods: 0));
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:DELETE, pressed: true, mods: 0));
		Assert:areEqualString('xy', ti:text);
	}

	Function is testTextAreaAndTextViewUnicodeBackspaceDelete(){
		local TextArea is ta: (text: 'hi─🚀');
		ta:setFocused(next: true);
		ta:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('hi─', ta:text);
		ta:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('hi', ta:text);

		local TextEmitter is te: (initial: 'abé─🚀');
		local TextView is tv: (text: te);
		tv:setFocused(next: true);
		tv:onHandleEvent(ev: InputEvent:Key(key: KeyCode:END, pressed: true, mods: 0));
		tv:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('abé─', te:current());
		tv:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('abé', te:current());
		tv:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('ab', te:current());
	}

	Function is testThemeRepeatDefaultsAndKeyRepeat(){
		local Theme is th: ();
		Assert:isTrue(th:sizes:keyRepeatDelayMs > 0);
		Assert:isTrue(th:sizes:keyRepeatIntervalMs > 0);

		local TextInput is ti: (text: 'abcde');
		ti:applyTheme(theme: th);
		ti:setFocused(next: true);

		# Hold Backspace: nothing repeats before keyRepeatDelayMs, then repeats every keyRepeatIntervalMs
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('abcd', ti:text);
		local Int is t0: ti:keyRepeat:pressMs;
		Assert:isTrue(ti:stepAnimations(nowMs: t0 + th:sizes:keyRepeatDelayMs - 10));
		Assert:areEqualString('abcd', ti:text);

		Assert:isTrue(ti:stepAnimations(nowMs: t0 + th:sizes:keyRepeatDelayMs));
		Assert:areEqualString('abc', ti:text);
		Assert:isTrue(ti:stepAnimations(nowMs: t0 + th:sizes:keyRepeatDelayMs + th:sizes:keyRepeatIntervalMs));
		Assert:areEqualString('ab', ti:text);

		# Releasing stops repeat
		ti:onHandleEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: false, mods: 0));
		Assert:isFalse(ti:keyRepeat:active);
		ti:stepAnimations(nowMs: t0 + th:sizes:keyRepeatDelayMs + th:sizes:keyRepeatIntervalMs * 4);
		Assert:areEqualString('ab', ti:text);

		# Character hold repeats and stops on blur
		ti:onHandleEvent(ev: InputEvent:Key(key: 122, pressed: true, mods: 0));
		ti:onHandleEvent(ev: InputEvent:TextChar(codepoint: 122, mods: 0));
		Assert:areEqualString('abz', ti:text);
		local Int is tc0: ti:keyRepeat:pressMs;
		Assert:isTrue(ti:stepAnimations(nowMs: tc0 + th:sizes:keyRepeatDelayMs));
		Assert:areEqualString('abzz', ti:text);
		ti:setFocused(next: false);
		Assert:isFalse(ti:keyRepeat:active);

		# NumberInput arrow repeat
		local NumberInput is ni: (value: 10.0, step: 2.0);
		ni:applyTheme(theme: th);
		ni:setFocused(next: true);
		ni:onHandleEvent(ev: InputEvent:Key(key: KeyCode:UP, pressed: true, mods: 0));
		Assert:areEqualFloat(12.0, ni:value);
		local Int is n0: ni:keyRepeat:pressMs;
		Assert:isTrue(ni:stepAnimations(nowMs: n0 + th:sizes:keyRepeatDelayMs));
		Assert:areEqualFloat(14.0, ni:value);
	}
}
