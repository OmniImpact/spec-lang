#! specunit: suite
#! Verifies that copy, cut, and paste work automatically by default across basic Suit
#! text widgets ([TextInput], [TextArea], [CodeEditorView]) via [SuitClipboard].

Class of SpecUnitTest is TestSuitClipboard{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'suit', [SuitApp, SuitClipboard, InputEvent, KeyMod]],
		['base', 'suit', 'layout', Column],
		['base', 'scrap', [MenuBar, MenuEntry, TextInput, TextArea]],
		['base', 'wardrobe', CodeEditorView]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'clipboard'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testDefaultTextWidgetCopyPaste(){
		local SuitClipboard is sc: SuitClipboard:shared;
		local Function is prevWrite: sc:osWrite;
		local Function of String is prevRead: sc:osRead;
		local String is osClip: '';
		sc:osWrite: local Function(String is txt){ osClip: txt; };
		sc:osRead: local Function of String(){ return osClip; };

		# 1. TextInput: Ctrl+A, Ctrl+C copies to SuitClipboard automatically with no widget callbacks
		local TextInput is ti: (text: 'hello suit');
		ti:setFocused(next: true);
		ti:selectAll();
		ti:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('hello suit', osClip);

		# 2. TextArea: pasteText() reads from SuitClipboard automatically, then cutSelection() updates it
		local TextArea is ta: (text: '');
		ta:setFocused(next: true);
		ta:pasteText();
		Assert:areEqualString('hello suit', ta:text);
		ta:selectAll();
		ta:cutSelection();
		Assert:areEqualString('', ta:text);
		Assert:areEqualString('hello suit', osClip);

		# 3. CodeEditorView: selectAll() + pasteText() reads from SuitClipboard automatically with default init
		local TextEmitter is edText: (initial: 'replace me');
		local CodeEditorView is ed: (text: edText);
		ed:setFocused(next: true);
		ed:selectAll();
		ed:pasteText();
		Assert:areEqualString('hello suit', edText:current());

		# 4. External OS clipboard update is read automatically on paste without local copy first
		osClip: 'from os';
		local TextInput is ti2: (text: '');
		ti2:setFocused(next: true);
		ti2:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('from os', ti2:text);

		sc:osWrite: prevWrite;
		sc:osRead: prevRead;
	}

	Function is testSinglePasteWithMenuBarAndSuitApp(){
		local SuitApp is app: (width: 400, height: 300);
		local SuitClipboard is sc: SuitClipboard:shared;
		local Function is prevWrite: sc:osWrite;
		local Function of String is prevRead: sc:osRead;
		sc:osWrite: local Function(String is _txt){};
		sc:osRead: local Function of String(){ return 'once'; };

		local TextEmitter is edText: (initial: '');
		local CodeEditorView is ed: (text: edText);
		ed:setFocused(next: true);

		local MenuEntry is pasteEntry: (
			label: 'Paste',
			shortcut: 'Ctrl+V',
			enabled: true,
			onSelect: local Function(){ ed:pasteText(); }
		);
		local MenuBar is mb: (menus: Array([
			MenuEntry(label: 'Edit', children: Array([pasteEntry]))
		]));
		local Column is root: (children: Array([mb, ed]));
		app:setRoot(root: root);
		app:setMenuBar(menuBar: mb);

		app:inputQueue:push(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		app:runHeadless(durationMs: 60);

		Assert:areEqualString('once', edText:current());

		sc:osWrite: prevWrite;
		sc:osRead: prevRead;
	}
}
