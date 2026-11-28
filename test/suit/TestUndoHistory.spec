#! specunit: suite

Class of SpecUnitTest is TestUndoHistory{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'signal', TextEmitter],
		['base', 'suit', KeyMod],
		['base', 'scrap', [TextEditOp, UndoHistory, TextInput, TextArea]],
		['base', 'scrap', 'text', [TextView, CodeEditorView]]
	];

	Function is testUndoHistoryCoalescingAndLimits(){
		local UndoHistory is h: UndoHistory(maxSteps: 3, pauseMs: 750, useLineCol: false);
		Assert:isFalse(h:canUndo());
		Assert:isFalse(h:canRedo());

		# 1. Two typing edits on same line within 750ms coalesce into 1 step
		h:record(op: TextEditOp(offset: 0, line: 0, insertedText: 'a', kind: 1, timestampMs: 1000, beforeCursor: 0, afterCursor: 1));
		h:record(op: TextEditOp(offset: 1, line: 0, insertedText: 'b', kind: 1, timestampMs: 1200, beforeCursor: 1, afterCursor: 2));
		Assert:areEqualInt(1, h:undoCount());
		Assert:areEqualString('ab', h:entries():get(index: 0):insertedText);

		# 2. Pause timeout (> 750ms) starts a new step
		h:record(op: TextEditOp(offset: 2, line: 0, insertedText: 'c', kind: 1, timestampMs: 2100, beforeCursor: 2, afterCursor: 3));
		Assert:areEqualInt(2, h:undoCount());

		# 3. Space breaks coalescing
		h:record(op: TextEditOp(offset: 3, line: 0, insertedText: ' ', kind: 1, timestampMs: 2150, beforeCursor: 3, afterCursor: 4));
		Assert:areEqualInt(3, h:undoCount());

		# 4. Recording a 4th op evicts oldest (cap = 3)
		h:record(op: TextEditOp(offset: 4, line: 0, insertedText: 'd', kind: 1, timestampMs: 2200, beforeCursor: 4, afterCursor: 5));
		Assert:areEqualInt(3, h:count());
		Assert:areEqualInt(3, h:undoCount());
		Assert:areEqualString('c', h:entries():get(index: 0):insertedText);

		# 5. Undo then new edit clears redo branch
		h:stepUndo();
		Assert:isTrue(h:canRedo());
		h:record(op: TextEditOp(offset: 4, line: 0, insertedText: 'e', kind: 1, timestampMs: 2300, beforeCursor: 4, afterCursor: 5));
		Assert:isFalse(h:canRedo());
		Assert:areEqualString('e', h:entries():get(index: h:count() - 1):insertedText);
	}

	Function is testTextInputDefaultLimitAndCtrlZ(){
		local TextInput is ti: TextInput();
		Assert:areEqualInt(20, ti:undoHistory():maxSteps);
		ti:focused: true;
		ti:onText(ch: 'h', mods: 0);
		ti:onText(ch: 'i', mods: 0);
		Assert:areEqualString('hi', ti:text);
		Assert:isTrue(ti:canUndo());

		# Ctrl+Z -> undo
		Assert:isTrue(ti:onKey(key: 122, mods: KeyMod:CTRL));
		Assert:areEqualString('', ti:text);
		Assert:isTrue(ti:canRedo());

		# Ctrl+Y -> redo
		Assert:isTrue(ti:onKey(key: 121, mods: KeyMod:CTRL));
		Assert:areEqualString('hi', ti:text);

		# Ctrl+Z then Ctrl+Shift+Z -> redo
		Assert:isTrue(ti:onKey(key: 122, mods: KeyMod:CTRL));
		Assert:areEqualString('', ti:text);
		Assert:isTrue(ti:onKey(key: 122, mods: KeyMod:CTRL | KeyMod:SHIFT));
		Assert:areEqualString('hi', ti:text);
	}

	Function is testTextAreaDefaultLimitAndCtrlZ(){
		local TextArea is ta: TextArea();
		Assert:areEqualInt(100, ta:undoHistory():maxSteps);
		ta:focused: true;
		ta:onText(ch: 'a', mods: 0);
		ta:onText(ch: ' ', mods: 0);
		ta:onText(ch: 'b', mods: 0);
		Assert:areEqualString('a b', ta:text);

		# Undo removes 'b' first (space broke coalescing)
		Assert:isTrue(ta:onKey(key: 122, mods: KeyMod:CTRL));
		Assert:areEqualString('a ', ta:text);
		Assert:isTrue(ta:onKey(key: 122, mods: KeyMod:CTRL));
		Assert:areEqualString('a', ta:text);
		Assert:isTrue(ta:onKey(key: 121, mods: KeyMod:CTRL));
		Assert:areEqualString('a ', ta:text);
	}

	Function is testTextViewAndCodeEditorDefaultLimitAndRestore(){
		local TextView is tv: TextView(text: TextEmitter(initial: ''));
		local CodeEditorView is ce: CodeEditorView(text: TextEmitter(initial: ''));
		Assert:areEqualInt(100, tv:undoHistory():maxSteps);
		Assert:areEqualInt(100, ce:undoHistory():maxSteps);

		ce:focused: true;
		ce:onText(ch: 'x', mods: 0);
		ce:onKey(key: 13, mods: 0);
		ce:onText(ch: 'y', mods: 0);
		Assert:areEqualString("x\ny", ce:text:current());
		Assert:areEqualInt(3, ce:undoHistory():count());

		# Jump directly back to index 1 (after 'x')
		ce:restoreHistoryIndex(index: 1);
		Assert:areEqualString('x', ce:text:current());

		# Ctrl+Shift+Z redoes newline
		Assert:isTrue(ce:onKey(key: 122, mods: KeyMod:CTRL | KeyMod:SHIFT));
		Assert:areEqualString("x\n", ce:text:current());

		# Ctrl+Z undoes back to 'x'
		Assert:isTrue(ce:onKey(key: 122, mods: KeyMod:CTRL));
		Assert:areEqualString('x', ce:text:current());
	}
}
