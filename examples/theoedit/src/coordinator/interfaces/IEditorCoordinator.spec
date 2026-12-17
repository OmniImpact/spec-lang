#! Package theoedit:coordinator:interfaces
#! Interface contract driving [EditorFrame], [EditorBody], and [MessagePanel].

## Cohesive CIMV interface exposing reactive document emitters, focus state, and editor workflow actions.
Interface is IEditorCoordinator{
	replace [String] is namespace: ['theoedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, EnumEmitter, TextEmitter]],
		['theoedit', 'util', EditorFocus]
	];

	## Returns the reactive document title emitter.
	##
	## @return: Title [TextEmitter].
	Function of TextEmitter is title();

	## Returns the reactive current file path emitter.
	##
	## @return: Path [TextEmitter].
	Function of TextEmitter is currentPath();

	## Returns the reactive document content emitter.
	##
	## @return: Content [TextEmitter].
	Function of TextEmitter is content();

	## Returns the reactive status bar text emitter.
	##
	## @return: Status [TextEmitter].
	Function of TextEmitter is status();

	## Returns the reactive prompt/message banner emitter.
	##
	## @return: Message [TextEmitter].
	Function of TextEmitter is messageText();

	## Returns the reactive focus emitter for editor controls.
	##
	## @return: Focus [EnumEmitter].
	Function of EnumEmitter of EditorFocus is focus();

	## Returns a reactive active-focus [BoolEmitter] for [target].
	##
	## @param target: Target [EditorFocus] control.
	## @return: Active state [BoolEmitter].
	Function of BoolEmitter is focusActive(EditorFocus is target);

	## Returns the reactive message banner visibility emitter.
	##
	## @return: Message banner [BoolEmitter].
	Function of BoolEmitter is messageVisible();

	## Returns `true` when an unsaved-changes confirmation prompt is visible.
	##
	## @return: Message banner visibility flag.
	Function of Boolean is hasMessage();

	## Handles document text edits from [EditorBody].
	##
	## @param nextText: Updated document text.
	Function is onTextChanged(String is nextText);

	## Updates the active focus target to [target].
	##
	## @param target: Target [EditorFocus] control.
	Function is setFocus(EditorFocus is target);

	## Updates hover state for [target].
	##
	## @param target: Hovered [EditorFocus] control.
	## @param isHovered: `true` when pointer entered, `false` when exited.
	Function is setHover(EditorFocus is target, Boolean is isHovered);

	## Saves the current file, or opens Save As when untitled.
	Function is triggerSave();

	## Opens the Save As file manager dialog.
	Function is triggerSaveAs();

	## Opens the Open file manager dialog (prompting first if dirty).
	Function is triggerOpen();

	## Quits the editor (prompting first if dirty).
	Function is triggerQuit();

	## Handles Save on the unsaved-changes prompt.
	Function is triggerPromptSave();

	## Handles Discard on the unsaved-changes prompt.
	Function is triggerPromptDiscard();

	## Handles Cancel on the unsaved-changes prompt.
	Function is triggerPromptCancel();

	## Toggles focus between the editor and bottom action bar, or cancels an active prompt.
	Function is toggleMenuOrCancelPrompt();

	## Routes a frame key event to editor shortcuts.
	##
	## @param key: Key character string.
	## @param ctrl: `true` when Ctrl is held.
	## @param alt: `true` when Alt is held.
	## @param isEsc: `true` when Esc was pressed.
	## @return: `true` if handled.
	Function of Boolean is handleKey(String is key, Boolean is ctrl, Boolean is alt, Boolean is isEsc);

	## Routes a bottom action bar key event (`Up` returns focus to editor).
	##
	## @param isUp: `true` when Up arrow was pressed.
	## @return: `true` if handled.
	Function of Boolean is handleActionBarKey(Boolean is isUp);

	## Routes a message panel key event (`Esc` cancels active prompt).
	##
	## @param isEsc: `true` when Esc was pressed.
	## @return: `true` if handled.
	Function of Boolean is handleMessageKey(Boolean is isEsc);
}
