#! specunit: suite
#! Verifies OS clipboard routing through [SuitApp] and [SuitClipboard], ensuring dummy
#! [SuitApp] instances never clobber the active binding and all Suit text views copy, cut,
#! and paste cleanly to and from the OS clipboard.

Class of SpecUnitTest is TestSuitClipboard{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'suit', [SuitApp, SuitClipboard, InputEvent, KeyMod]],
		['base', 'suit', 'layout', Column],
		['base', 'scrap', [DecoratedTextInput, MenuBar, MenuEntry, NumberInput, TextArea, TextEditUtil, TextInput]],
		['base', 'stitch', [TextArea as StitchTextArea, TextInput as StitchTextInput]],
		['base', 'wardrobe', [CodeEditorView, TextView]]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'clipboard'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testSuitAppDummyConstructionDoesNotClobberClipboard(){
		local SuitClipboard is sc: SuitClipboard:shared;
		local TextEditUtil is util: TextEditUtil:shared;
		local Function is prevWrite: sc:osWrite;
		local Function of String is prevRead: sc:osRead;
		local String is prevLocal: util:clipboard;

		local SuitApp is activeApp: (title: 'Active', width: 400, height: 300);
		activeApp:bindClipboard();

		# Simulates default-initialized SuitApp fields (e.g. EditorView:attachedApp, EditorHostAdapter:app)
		local SuitApp is dummy1: ();
		local SuitApp is dummy2: (title: 'Dummy');

		local TextEmitter is edText: (initial: 'from specedit');
		local CodeEditorView is ed: (text: edText);
		ed:setFocused(next: true);
		ed:selectAll();
		ed:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));

		Assert:areEqualString('from specedit', activeApp:pollClipboardWrite(default: ''));
		Assert:areEqualString('', dummy1:pollClipboardWrite(default: ''));
		Assert:areEqualString('', dummy2:pollClipboardWrite(default: ''));
		Assert:areEqualString('', activeApp:getClipboard());

		activeApp:unbindClipboard();
		ed:copySelection();
		Assert:areEqualString('', activeApp:pollClipboardWrite(default: ''));

		util:clipboard: prevLocal;
		sc:osWrite: prevWrite;
		sc:osRead: prevRead;
	}

	Function is testRunHeadlessPreservesClipboardBinding(){
		local SuitClipboard is sc: SuitClipboard:shared;
		local TextEditUtil is util: TextEditUtil:shared;
		local Function is prevWrite: sc:osWrite;
		local Function of String is prevRead: sc:osRead;
		local String is prevLocal: util:clipboard;

		local SuitApp is app: (width: 400, height: 300);
		app:bindClipboard();

		local TextEmitter is edText: (initial: 'headless copy');
		local CodeEditorView is ed: (text: edText);
		ed:setFocused(next: true);
		ed:selectAll();
		app:setRoot(root: ed);

		app:inputQueue:push(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		app:runHeadless(durationMs: 120);

		Assert:areEqualString('headless copy', app:pollClipboardWrite(default: ''));

		app:unbindClipboard();
		util:clipboard: prevLocal;
		sc:osWrite: prevWrite;
		sc:osRead: prevRead;
	}

	Function is testScrapAndStitchTextViewsClipboard(){
		local SuitClipboard is sc: SuitClipboard:shared;
		local TextEditUtil is util: TextEditUtil:shared;
		local Function is prevWrite: sc:osWrite;
		local Function of String is prevRead: sc:osRead;
		local String is prevLocal: util:clipboard;
		local String is osClip: '';
		sc:osWrite: local Function(String is txt){ osClip: txt; };
		sc:osRead: local Function of String(){ return osClip; };
		util:clipboard: '';

		# 1. base:scrap:TextInput (Ctrl+C, Ctrl+X, external Ctrl+V)
		local TextInput is ti: (text: 'scrap input');
		ti:setFocused(next: true);
		ti:selectAll();
		ti:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('scrap input', osClip);
		ti:onEvent(ev: InputEvent:Key(key: 120, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('', ti:text);
		Assert:areEqualString('scrap input', osClip);
		osClip: 'ext-ti';
		util:clipboard: '';
		ti:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('ext-ti', ti:text);

		# 2. base:scrap:TextArea (Ctrl+C, Ctrl+X, external Ctrl+V)
		local TextArea is ta: (text: 'scrap area');
		ta:setFocused(next: true);
		ta:selectAll();
		ta:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('scrap area', osClip);
		ta:onEvent(ev: InputEvent:Key(key: 120, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('', ta:text);
		Assert:areEqualString('scrap area', osClip);
		osClip: 'ext-ta';
		util:clipboard: '';
		ta:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('ext-ta', ta:text);

		# 3. base:scrap:DecoratedTextInput
		local DecoratedTextInput is dti: (text: 'decorated');
		dti:setFocused(next: true);
		dti:input:selectAll();
		dti:input:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('decorated', osClip);
		osClip: 'ext-dti';
		util:clipboard: '';
		dti:input:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('ext-dti', dti:currentText());

		# 4. base:scrap:NumberInput
		local NumberInput is ni: (value: 42.0, minVal: 0.0, maxVal: 100.0);
		ni:setFocused(next: true);
		ni:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('42', osClip);
		osClip: '77';
		util:clipboard: '';
		ni:onEvent(ev: InputEvent:Key(key: 97, pressed: true, mods: KeyMod:CTRL));
		ni:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		ni:setFocused(next: false);
		Assert:areEqualFloat(77.0, ni:value, 0.01);

		# 5. base:stitch:TextInput
		local TextEmitter is stiEm: (initial: 'stitch input');
		local StitchTextInput is sti: (text: stiEm);
		sti:setFocused(next: true);
		sti:selectAll();
		sti:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('stitch input', osClip);
		osClip: 'ext-sti';
		util:clipboard: '';
		sti:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('ext-sti', sti:text);

		# 6. base:stitch:TextArea
		local TextEmitter is staEm: (initial: 'stitch area');
		local StitchTextArea is sta: (text: staEm);
		sta:setFocused(next: true);
		sta:selectAll();
		sta:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('stitch area', osClip);
		osClip: 'ext-sta';
		util:clipboard: '';
		sta:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('ext-sta', sta:text);

		util:clipboard: prevLocal;
		sc:osWrite: prevWrite;
		sc:osRead: prevRead;
	}

	Function is testWardrobeTextViewsClipboard(){
		local SuitClipboard is sc: SuitClipboard:shared;
		local TextEditUtil is util: TextEditUtil:shared;
		local Function is prevWrite: sc:osWrite;
		local Function of String is prevRead: sc:osRead;
		local String is prevLocal: util:clipboard;
		local String is osClip: '';
		sc:osWrite: local Function(String is txt){ osClip: txt; };
		sc:osRead: local Function of String(){ return osClip; };
		util:clipboard: '';

		# 1. base:wardrobe:TextView (including hasClipboardText for external OS clipboard)
		local TextEmitter is tvEm: (initial: 'wardrobe text');
		local TextView is tv: (text: tvEm);
		tv:setFocused(next: true);
		osClip: 'ext-tv';
		util:clipboard: '';
		Assert:isTrue(tv:hasClipboardText());
		tv:selectAll();
		tv:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('wardrobe text', osClip);
		tv:onEvent(ev: InputEvent:Key(key: 120, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('', tvEm:current());
		osClip: 'ext-tv-paste';
		util:clipboard: '';
		tv:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('ext-tv-paste', tvEm:current());

		# 2. base:wardrobe:CodeEditorView
		local TextEmitter is edEm: (initial: 'code editor');
		local CodeEditorView is ed: (text: edEm);
		ed:setFocused(next: true);
		osClip: 'ext-ed';
		util:clipboard: '';
		Assert:isTrue(ed:hasClipboardText());
		ed:selectAll();
		ed:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('code editor', osClip);
		ed:onEvent(ev: InputEvent:Key(key: 120, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('', edEm:current());
		osClip: 'ext-ed-paste';
		util:clipboard: '';
		ed:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('ext-ed-paste', edEm:current());

		util:clipboard: prevLocal;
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
