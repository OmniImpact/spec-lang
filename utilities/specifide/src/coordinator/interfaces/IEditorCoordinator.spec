#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for open editor tabs, editing commands, and unsaved-changes prompts.

## Feature coordinator interface driving `EditorAreaView`, menus, and status bar.
Interface is IEditorCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['specifide', 'coordinator', 'interfaces', [IFindReplaceCoordinator, ISyntaxCoordinator, IUndoHistoryCoordinator]],
		['specifide', 'model', EditorPageKind]
	];

	## Returns the syntax-language coordinator for the status bar selector.
	Function of ISyntaxCoordinator is syntax();

	## Returns the Undo History popover coordinator.
	Function of IUndoHistoryCoordinator is undoHistory();

	## Returns the inline Find & Replace bar coordinator.
	Function of IFindReplaceCoordinator is findReplace();

	## Emits ordered tab display titles (with `•` on dirty tabs).
	Function of StringListEmitter is tabTitles();

	## Emits the active tab index.
	Function of IntEmitter is selectedTabIndex();

	## Emits whether at least one document tab is open.
	Function of BoolEmitter is hasOpenDoc();

	## `true` when the active main-area tab is a text editor file.
	Function of BoolEmitter is activePageIsEditor();

	## `true` when the active main-area tab is the `Lint` runner.
	Function of BoolEmitter is activePageIsLint();

	## `true` when the active main-area tab is the `Tests` runner.
	Function of BoolEmitter is activePageIsTests();

	## `true` when the active main-area tab is the `Settings` view.
	Function of BoolEmitter is activePageIsSettings();

	## `true` when the active main-area tab is the `Docs` viewer.
	Function of BoolEmitter is activePageIsDocs();

	## Opens or focuses a non-file tool tab in the main area.
	Function is openToolTab(EditorPageKind is kind, String is title);

	## Returns `true` if the active tab has unsaved changes.
	Function of Boolean is isActiveDirty();

	## Emits the active document text buffer.
	Function of TextEmitter is documentText();

	## Emits the active document file path.
	Function of TextEmitter is activeFilePath();

	## Emits the active document syntax language override.
	Function of TextEmitter is activeLanguage();

	## Emits the active cursor status string (`Ln X, Col Y`).
	Function of TextEmitter is cursorStatus();

	## Emits whether the editor widget holds keyboard focus.
	Function of BoolEmitter is editorFocused();

	## Emits whether word wrap is enabled.
	Function of BoolEmitter is wrapEnabled();

	## Emits whether line numbers are shown.
	Function of BoolEmitter is lineNumbersEnabled();

	## Emits whether monospace font rendering is enabled.
	Function of BoolEmitter is monospaceEnabled();

	## Emits whether horizontal scrolling is enabled.
	Function of BoolEmitter is horizontalScroll();

	## Emits whether the unsaved-changes confirmation dialog is open.
	Function of BoolEmitter is unsavedDialogOpen();

	## Emits the message shown in the unsaved-changes confirmation dialog.
	Function of TextEmitter is unsavedDialogMessage();

	## Opens [filePath] in a tab, or selects it if already open.
	Function is openFile(String is filePath);

	## Switches the active editor tab to [idx].
	Function is selectTab(Int is idx);

	## Moves the tab at [fromIdx] to [toIdx].
	Function is reorderTab(Int is fromIdx, Int is toIdx);

	## Requests closing the tab at [idx], prompting if dirty.
	Function is requestCloseTab(Int is idx);

	## Requests closing every tab except [keepIdx], prompting if any is dirty.
	Function is requestCloseOtherTabs(Int is keepIdx);

	## Requests closing all tabs, prompting if any is dirty.
	Function is requestCloseAllTabs();

	## Saves the active tab, or triggers Save As if it has no path.
	Function is requestSave();

	## Opens the Save As file dialog for the active tab.
	Function is requestSaveAs();

	## Writes the active tab to [targetPath] and marks it saved.
	Function is completeSaveAs(String is targetPath);

	## Updates the active tab buffer after an editor edit.
	Function is onDocumentEdited(String is nextText);

	## Undoes the last edit in the active tab.
	Function is requestUndo();

	## Redoes the last undone edit in the active tab.
	Function is requestRedo();

	## Toggles the Undo History popover for the active tab.
	Function is requestUndoHistory();

	## Copies the active editor selection to the clipboard.
	Function is requestCopy();

	## Cuts the active editor selection to the clipboard.
	Function is requestCut();

	## Pastes clipboard text into the active editor.
	Function is requestPaste();

	## Selects all text in the active editor.
	Function is requestSelectAll();

	## Opens or toggles the inline Find bar.
	Function is requestFind();

	## Opens or toggles the inline Replace bar.
	Function is requestReplace();

	## Toggles word wrap and updates horizontal scrolling.
	Function is toggleWrap();

	## Toggles line-number gutter visibility.
	Function is toggleLineNumbers();

	## Toggles monospace editor font rendering.
	Function is toggleMonospace();

	## Opens the editor right-click context menu at ([x], [y]).
	Function is showEditorContextMenu(Int is x, Int is y);

	## Opens the tab right-click context menu for tab [idx] at ([x], [y]).
	Function is showTabContextMenu(Int is idx, Int is x, Int is y);

	## Saves dirty tabs for the pending action and continues.
	Function is confirmSaveAndContinue();

	## Discards unsaved changes for the pending action and continues.
	Function is confirmDiscardAndContinue();

	## Cancels the pending action and closes the unsaved-changes dialog.
	Function is cancelUnsavedDialog();
}
