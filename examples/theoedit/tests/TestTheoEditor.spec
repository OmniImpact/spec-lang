#! specunit: suite

Class of SpecUnitTest is TestTheoEditor{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'theo', [TheoBuffer, TheoRenderer, TheoScreen, KeyEvent, KeyKind, Frame]],
		['base', 'sys', [as File(), as Process(), as Uri()]],
		['theoedit', 'model', [EditorDocument, DirectoryListing]],
		['theoedit', 'util', [EditorFocus, EditorMessageMode, EditorStrings, FileDialogMode, FileManagerFocus, DirectoryScanner, PathTransformer]],
		['theoedit', 'coordinator', [EditorCoordinator, FileManagerCoordinator]],
		['theoedit', 'coordinator', 'interfaces', IFileManagerCoordinator],
		['theoedit', 'view', [EditorFrame, FileManagerFrame]]
	];

	replace [Str] is testGroup: ['examples', 'theoedit'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function is wireCoordinatorCallbacks(EditorCoordinator is coord, EditorFrame is frame, TheoScreen is scr, Function() is onQuit){
		coord:bindCallbacks(
			onQuit: onQuit,
			onPushFileManager: local Function(IFileManagerCoordinator is fmCoord){
				scr:push(frame: FileManagerFrame(coord: fmCoord));
			},
			onPopFileManager: scr:pop
		);
	}

	local Function is wireEditorFocus(EditorFrame is frame){
		frame:editorFocus:bindOwner(handler: local Function(Any is target){
			frame:editorFocus:focused: true;
			frame:saveFocus:focused: false;
			frame:saveAsFocus:focused: false;
			frame:openFocus:focused: false;
			frame:exitFocus:focused: false;
			frame:msgSaveFocus:focused: false;
			frame:msgDiscardFocus:focused: false;
			frame:msgCancelFocus:focused: false;
		});
		frame:saveFocus:bindOwner(handler: local Function(Any is target){
			frame:editorFocus:focused: false;
			frame:saveFocus:focused: true;
			frame:saveAsFocus:focused: false;
			frame:openFocus:focused: false;
			frame:exitFocus:focused: false;
			frame:msgSaveFocus:focused: false;
			frame:msgDiscardFocus:focused: false;
			frame:msgCancelFocus:focused: false;
		});
		frame:saveAsFocus:bindOwner(handler: local Function(Any is target){
			frame:editorFocus:focused: false;
			frame:saveFocus:focused: false;
			frame:saveAsFocus:focused: true;
			frame:openFocus:focused: false;
			frame:exitFocus:focused: false;
		});
		frame:openFocus:bindOwner(handler: local Function(Any is target){
			frame:editorFocus:focused: false;
			frame:saveFocus:focused: false;
			frame:saveAsFocus:focused: false;
			frame:openFocus:focused: true;
			frame:exitFocus:focused: false;
		});
		frame:exitFocus:bindOwner(handler: local Function(Any is target){
			frame:editorFocus:focused: false;
			frame:saveFocus:focused: false;
			frame:saveAsFocus:focused: false;
			frame:openFocus:focused: false;
			frame:exitFocus:focused: true;
		});
		frame:msgSaveFocus:bindOwner(handler: local Function(Any is target){
			frame:editorFocus:focused: false;
			frame:msgSaveFocus:focused: true;
			frame:msgDiscardFocus:focused: false;
			frame:msgCancelFocus:focused: false;
		});
		frame:msgDiscardFocus:bindOwner(handler: local Function(Any is target){
			frame:editorFocus:focused: false;
			frame:msgSaveFocus:focused: false;
			frame:msgDiscardFocus:focused: true;
			frame:msgCancelFocus:focused: false;
		});
		frame:msgCancelFocus:bindOwner(handler: local Function(Any is target){
			frame:editorFocus:focused: false;
			frame:msgSaveFocus:focused: false;
			frame:msgDiscardFocus:focused: false;
			frame:msgCancelFocus:focused: true;
		});
	}

	Function is testEditorLayoutTypingFocusAndSave(){
		local String is tmpPath: "{{Uri:systemTempDir()}}/theo_editor_test_{{Process:getPid()}}.txt";
		fileWrite(path: tmpPath, content: "hello\nworld");

		local EditorCoordinator is coord: (filePath: tmpPath);
		local EditorFrame is frame: (coord: coord);
		local TheoScreen is scr: (root: frame);
		wireCoordinatorCallbacks(coord: coord, frame: frame, scr: scr, onQuit: {});
		wireEditorFocus(frame: frame);

		local TheoBuffer is buf: (width: 96, height: 14);
		local TheoRenderer is renderer: ();
		frame:layout(x: 0, y: 0, w: 96, h: 14);
		frame:paint(buf: buf, renderer: renderer);

		Assert:isTrue(buf:rowText(y: 1):contains(needle: tmpPath));
		Assert:isTrue(buf:rowText(y: 4):contains(needle: 'hello'));
		Assert:isTrue(buf:rowText(y: 5):contains(needle: 'world'));
		Assert:isTrue(buf:rowText(y: 12):contains(needle: ' Save '));
		Assert:isTrue(buf:rowText(y: 12):contains(needle: ' Save As '));
		Assert:isTrue(buf:rowText(y: 12):contains(needle: ' Open '));
		Assert:isTrue(buf:rowText(y: 12):contains(needle: ' Quit '));
		Assert:areEqualInt(255, buf:cellAt(x: 0, y: 3):fg:c1);
		Assert:areEqualInt(240, buf:cellAt(x: 0, y: 11):fg:c1);

		# Type '!' and Tab
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: '!')));
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:TAB)));
		Assert:areEqualString("!\thello\nworld", coord:content():current());
		Assert:isTrue(coord:title():current():endsWith(suffix: ' *'));

		# Ctrl+M toggles menu focus and back
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'm', ctrl: true)));
		Assert:isTrue(frame:saveFocus:focused);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'm', ctrl: true)));
		Assert:isTrue(frame:editorFocus:focused);

		# Move to menu, Right -> Save As -> Open, Left -> Save As -> Save -> Quit
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'm', ctrl: true)));
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:RIGHT)));
		Assert:isTrue(frame:saveAsFocus:focused);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:RIGHT)));
		Assert:isTrue(frame:openFocus:focused);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:LEFT)));
		Assert:isTrue(frame:saveAsFocus:focused);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:LEFT)));
		Assert:isTrue(frame:saveFocus:focused);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:LEFT)));
		Assert:isTrue(frame:exitFocus:focused);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:RIGHT)));
		Assert:isTrue(frame:saveFocus:focused);

		# Enter on Save writes file and clears '*'
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:areEqualString("!\thello\nworld", fileRead(path: tmpPath, default: ''));
		Assert:areEqualString(tmpPath, coord:title():current());
		Assert:isTrue(frame:editorFocus:focused);

		fileRemove(path: tmpPath);
	}

	Function is testMessagePanelAndFileManagerNavigation(){
		local String is savePath: "{{Uri:systemTempDir()}}/theo_fm_save_{{Process:getPid()}}.txt";
		local Boolean is exited: false;
		local EditorCoordinator is coord: (filePath: '');
		local EditorFrame is frame: (coord: coord);
		local TheoScreen is scr: (root: frame);
		wireCoordinatorCallbacks(coord: coord, frame: frame, scr: scr, onQuit: { exited: true; });
		wireEditorFocus(frame: frame);

		local TheoBuffer is buf: (width: 72, height: 16);
		local TheoRenderer is renderer: ();
		frame:layout(x: 0, y: 0, w: 72, h: 16);
		frame:paint(buf: buf, renderer: renderer);
		Assert:isTrue(buf:rowText(y: 1):contains(needle: '[untitled]'));

		# Edit buffer and press Ctrl+Q -> MessagePanel appears between editor and bottom bar
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'x')));
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'q', ctrl: true)));
		Assert:isTrue(coord:messageMode == EditorMessageMode:CONFIRM_QUIT);
		Assert:isTrue(frame:msgSaveFocus:focused);

		buf:clear();
		frame:layout(x: 0, y: 0, w: 72, h: 16);
		frame:paint(buf: buf, renderer: renderer);
		Assert:isTrue(buf:rowText(y: 11):contains(needle: 'Unsaved changes'));
		Assert:isTrue(buf:rowText(y: 11):contains(needle: ' Discard '));

		# Right moves to Discard button, Enter discards and exits
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:RIGHT)));
		Assert:isTrue(frame:msgDiscardFocus:focused);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isTrue(exited);

		# Cancel message panel and open FileManagerFrame via Ctrl+S on untitled
		coord:clearMessage();
		frame:rebuild();
		frame:editorFocus:requestFocus();
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 's', ctrl: true)));
		Assert:isTrue(scr:stack:length() == 2);

		local Frame is top: scr:current();
		buf:clear();
		top:layout(x: 0, y: 0, w: 72, h: 16);
		top:paint(buf: buf, renderer: renderer);
		Assert:isTrue(buf:rowText(y: 1):contains(needle: 'File Manager'));
		Assert:isTrue(buf:rowText(y: 1):contains(needle: 'Ctrl+M: menu'));
		Assert:isTrue(buf:rowText(y: 11):contains(needle: 'Name:'));
		Assert:isTrue(buf:rowText(y: 14):contains(needle: ' Save '));
		Assert:isTrue(buf:rowText(y: 14):contains(needle: ' Cancel '));

		# Ctrl+F toggles between filename input and file list
		local FileManagerFrame is fmTop: top as FileManagerFrame;
		fmTop:listFocus:bindOwner(handler: local Function(Any is target){
			fmTop:listFocus:focused: true;
			fmTop:inputFocus:focused: false;
			fmTop:okFocus:focused: false;
			fmTop:cancelFocus:focused: false;
		});
		fmTop:inputFocus:bindOwner(handler: local Function(Any is target){
			fmTop:listFocus:focused: false;
			fmTop:inputFocus:focused: true;
			fmTop:okFocus:focused: false;
			fmTop:cancelFocus:focused: false;
		});
		fmTop:okFocus:bindOwner(handler: local Function(Any is target){
			fmTop:listFocus:focused: false;
			fmTop:inputFocus:focused: false;
			fmTop:okFocus:focused: true;
			fmTop:cancelFocus:focused: false;
		});
		fmTop:cancelFocus:bindOwner(handler: local Function(Any is target){
			fmTop:listFocus:focused: false;
			fmTop:inputFocus:focused: false;
			fmTop:okFocus:focused: false;
			fmTop:cancelFocus:focused: true;
		});
		Assert:isTrue(fmTop:inputFocus:focused);
		Assert:isTrue(top:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'f', ctrl: true)));
		Assert:isTrue(fmTop:listFocus:focused);
		Assert:isTrue(top:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'f', ctrl: true)));
		Assert:isTrue(fmTop:inputFocus:focused);

		# Ctrl+M focuses Save/Cancel menu bar, Left->Cancel, Right->Save, Ctrl+M returns
		Assert:isTrue(top:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'm', ctrl: true)));
		Assert:isTrue(fmTop:okFocus:focused);
		Assert:isTrue(top:handleKey(event: KeyEvent(kind: KeyKind:LEFT)));
		Assert:isTrue(fmTop:cancelFocus:focused);
		Assert:isTrue(top:handleKey(event: KeyEvent(kind: KeyKind:RIGHT)));
		Assert:isTrue(fmTop:okFocus:focused);
		Assert:isTrue(top:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'm', ctrl: true)));
		Assert:isTrue(fmTop:inputFocus:focused);

		# Type savePath into FileManagerFrame's TextInput and press Enter -> saves & pops back
		times savePath:length() { (Int is i)
			top:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: savePath:charAt(index: i, default: '')));
		}
		Assert:isTrue(top:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isTrue(scr:stack:length() == 1);
		Assert:areEqualString('x', fileRead(path: savePath, default: ''));
		Assert:areEqualString(savePath, coord:title():current());
		fileRemove(path: savePath);
	}

	Function is testFileManagerDirectoriesFirstAlphabetical(){
		local String is rootDir: "{{Uri:systemTempDir()}}/theo_fm_sort_{{Process:getPid()}}";
		local String is subZ: "{{rootDir}}/zebraDir";
		local String is subA: "{{rootDir}}/AlphaDir";
		Process:execute(command: 'mkdir', args: Array(['-p', subZ, subA]));
		fileWrite(path: "{{subZ}}/keep", content: '1');
		fileWrite(path: "{{subA}}/keep", content: '1');
		fileWrite(path: "{{rootDir}}/zeta.txt", content: 'z');
		fileWrite(path: "{{rootDir}}/beta.txt", content: 'b');
		fileWrite(path: "{{rootDir}}/Alpha.txt", content: 'a');

		local FileManagerCoordinator is fmCoord: (
			mode: FileDialogMode:OPEN,
			initialDir: rootDir,
			onConfirm: local Function(String is chosen){},
			onCancel: {}
		);
		local FileManagerFrame is fm: (coord: fmCoord);
		local [String] is sortedEntries: fm:coord:entries():current();
		Assert:areEqualInt(6, sortedEntries:length());
		Assert:areEqualString('..', sortedEntries:get(index: 0));
		Assert:areEqualString('AlphaDir/', sortedEntries:get(index: 1));
		Assert:areEqualString('zebraDir/', sortedEntries:get(index: 2));
		Assert:areEqualString('Alpha.txt', sortedEntries:get(index: 3));
		Assert:areEqualString('beta.txt', sortedEntries:get(index: 4));
		Assert:areEqualString('zeta.txt', sortedEntries:get(index: 5));

		Process:execute(command: 'rm', args: Array(['-rf', rootDir]));
	}

	Function is testEmptyDirectoryListedAsDirectory(){
		local String is rootDir: "{{Uri:systemTempDir()}}/theo_fm_empty_{{Process:getPid()}}";
		Process:execute(command: 'mkdir', args: Array(['-p', "{{rootDir}}/hollow"]));
		fileWrite(path: "{{rootDir}}/note.txt", content: 'n');

		local DirectoryScanner is scanner: ();
		local DirectoryListing is listing: scanner:scan(dir: rootDir);
		Assert:areEqualInt(1, listing:dirs:length());
		Assert:areEqualString('hollow/', listing:dirs:get(index: 0));
		Assert:areEqualInt(1, listing:files:length());
		Assert:areEqualString('note.txt', listing:files:get(index: 0));

		Process:execute(command: 'rm', args: Array(['-rf', rootDir]));
	}

	Function is testOpenOnDirtyDocumentPromptsFirst(){
		local String is tmpPath: "{{Uri:systemTempDir()}}/theo_open_dirty_{{Process:getPid()}}.txt";
		fileWrite(path: tmpPath, content: 'orig');

		local EditorCoordinator is coord: (filePath: tmpPath);
		local EditorFrame is frame: (coord: coord);
		local TheoScreen is scr: (root: frame);
		wireCoordinatorCallbacks(coord: coord, frame: frame, scr: scr, onQuit: {});

		# Clean document: Open goes straight to the file manager.
		coord:triggerOpen();
		Assert:areEqualInt(2, scr:stack:length());
		scr:pop();
		Assert:areEqualInt(1, scr:stack:length());

		# Dirty document: Open asks first and opens nothing yet.
		coord:onTextChanged(nextText: 'edited');
		coord:triggerOpen();
		Assert:isTrue(coord:messageMode == EditorMessageMode:CONFIRM_OPEN);
		Assert:areEqualInt(1, scr:stack:length());
		Assert:areEqualString(EditorStrings:PROMPT_UNSAVED_OPEN, coord:messageText():current());

		# Cancel keeps the edits and opens nothing.
		coord:triggerPromptCancel();
		Assert:isTrue(coord:messageMode == EditorMessageMode:NONE);
		Assert:areEqualInt(1, scr:stack:length());
		Assert:areEqualString('edited', coord:content():current());

		# Save writes the file, then opens the file manager.
		coord:triggerOpen();
		coord:triggerPromptSave();
		Assert:areEqualString('edited', fileRead(path: tmpPath, default: ''));
		Assert:areEqualInt(2, scr:stack:length());
		scr:pop();

		# Discard skips the save and opens the file manager.
		coord:onTextChanged(nextText: 'again');
		coord:triggerOpen();
		coord:triggerPromptDiscard();
		Assert:areEqualString('edited', fileRead(path: tmpPath, default: ''));
		Assert:areEqualInt(2, scr:stack:length());

		fileRemove(path: tmpPath);
	}

	Function is testPureModelsAndCoordinators(){
		# Pure EditorDocument model (zero I/O, zero formatting)
		local EditorDocument is doc: (filePath: 'notes.txt', text: 'initial', dirty: false);
		Assert:areEqualString('initial', doc:text);
		Assert:isFalse(doc:dirty);
		doc:updateText(nextText: 'updated');
		Assert:areEqualString('updated', doc:text);
		Assert:isTrue(doc:dirty);
		doc:markSaved(path: 'saved.txt');
		Assert:areEqualString('saved.txt', doc:filePath);
		Assert:isFalse(doc:dirty);

		# PathTransformer + FileStorage utilities + EditorViewModel
		local PathTransformer is paths: ();
		Assert:areEqualString('[untitled]', paths:formatDocumentTitle(filePath: '', dirty: false));
		Assert:areEqualString('notes.txt *', paths:formatDocumentTitle(filePath: 'notes.txt', dirty: true));
		Assert:areEqualString('/a/b', paths:parentDir(dir: '/a/b/c'));
		Assert:areEqualString('/', paths:parentDir(dir: '/a'));
		Assert:areEqualString('/a/b/sub', paths:childDir(dir: '/a/b', entry: 'sub/'));
		Assert:areEqualString('/a/b/file.spec', paths:resolveTargetPath(dir: '/a/b', typedName: ' file.spec '));
		Assert:areEqualString('/abs/file.spec', paths:resolveTargetPath(dir: '/a/b', typedName: '/abs/file.spec'));
		Assert:isTrue(paths:isDirectoryEntry(entry: '..'));
		Assert:isTrue(paths:isDirectoryEntry(entry: 'src/'));
		Assert:isFalse(paths:isDirectoryEntry(entry: 'Main.spec'));

		local String is fmDir: "{{Uri:systemTempDir()}}/theo_fm_vm_{{Process:getPid()}}";
		Process:execute(command: 'mkdir', args: Array(['-p', fmDir]));
		local FileManagerCoordinator is fmCoord: (mode: FileDialogMode:SAVE_AS, initialDir: fmDir, initialName: 'out.txt');
		Assert:isTrue(fmCoord:isSaveAs());
		Assert:areEqualString(EditorStrings:LABEL_SAVE, fmCoord:actionLabel());
		Assert:areEqualString(EditorStrings:KEY_SAVE, fmCoord:actionKey());
		Assert:isTrue(fmCoord:focus():current() == FileManagerFocus:INPUT);
		Process:execute(command: 'rm', args: Array(['-rf', fmDir]));

		# Two-way EnumEmitter focus + hover sync on EditorFrame / EditorCoordinator
		local EditorCoordinator is eCoord: (filePath: '');
		local EditorFrame is eFrame: (coord: eCoord);
		wireEditorFocus(frame: eFrame);
		Assert:isTrue(eCoord:focus():current() == EditorFocus:EDITOR);
		Assert:isTrue(eCoord:hoverEmitter:current() == EditorFocus:NONE);
		# View -> Coordinator focus sync
		eFrame:openFocus:requestFocus();
		Assert:isTrue(eCoord:focus():current() == EditorFocus:OPEN);
		# Coordinator -> View focus sync
		eCoord:setFocus(target: EditorFocus:SAVE_AS);
		Assert:isTrue(eFrame:saveAsFocus:focused);
		Assert:isFalse(eFrame:openFocus:focused);
		# Hover sync via FocusTarget
		eFrame:saveFocus:setHovered(next: true);
		Assert:isTrue(eCoord:hoverEmitter:current() == EditorFocus:SAVE);
		eFrame:saveFocus:setHovered(next: false);
		Assert:isTrue(eCoord:hoverEmitter:current() == EditorFocus:NONE);
	}
}
