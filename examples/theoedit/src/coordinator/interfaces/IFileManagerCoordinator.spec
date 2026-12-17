#! Package theoedit:coordinator:interfaces
#! Interface contract driving [FileManagerFrame].

## Cohesive CIMV interface exposing directory entries, filename input, focus state, and dialog actions.
Interface is IFileManagerCoordinator{
	replace [String] is namespace: ['theoedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, EnumEmitter, ListEmitter, TextEmitter]],
		['theoedit', 'util', FileManagerFocus]
	];

	## Returns `true` when operating in Save As mode (`false` for Open mode).
	##
	## @return: Save As mode flag.
	Function of Boolean is isSaveAs();

	## Returns the primary confirm button label (`Save` or `Open`).
	##
	## @return: Button label string.
	Function of String is actionLabel();

	## Returns the shortcut key character for the primary confirm button.
	##
	## @return: Shortcut key string.
	Function of String is actionKey();

	## Returns the reactive filename input emitter.
	##
	## @return: Filename [TextEmitter].
	Function of TextEmitter is fileName();

	## Returns the reactive directory-entries list emitter.
	##
	## @return: Directory entries [ListEmitter].
	Function of ListEmitter of String is entries();

	## Returns the reactive header title emitter.
	##
	## @return: Header title [TextEmitter].
	Function of TextEmitter is headerTitle();

	## Returns the reactive focus emitter for file manager controls.
	##
	## @return: Focus [EnumEmitter].
	Function of EnumEmitter of FileManagerFocus is focus();

	## Returns a reactive active-focus [BoolEmitter] for [target].
	##
	## @param target: Target [FileManagerFocus] control.
	## @return: Active state [BoolEmitter].
	Function of BoolEmitter is focusActive(FileManagerFocus is target);

	## Updates the active focus target to [target].
	##
	## @param target: Target [FileManagerFocus] control.
	Function is setFocus(FileManagerFocus is target);

	## Updates hover state for [target].
	##
	## @param target: Hovered [FileManagerFocus] control.
	## @param isHovered: `true` when pointer entered, `false` when exited.
	Function is setHover(FileManagerFocus is target, Boolean is isHovered);

	## Activates a directory or file [entry] from the listing.
	##
	## @param entry: Selected list entry string.
	Function is activateEntry(String is entry);

	## Updates the filename input when a non-directory [entry] is highlighted.
	##
	## @param entry: Highlighted list entry string.
	Function is selectEntry(String is entry);

	## Updates the pending filename from [typedName].
	##
	## @param typedName: Current text input value.
	Function is onNameChanged(String is typedName);

	## Confirms the file dialog with [typedName].
	##
	## @param typedName: Filename or path to confirm.
	Function is confirm(String is typedName);

	## Confirms the file dialog with the current [fileName] value.
	Function is confirmCurrent();

	## Cancels and dismisses the file dialog.
	Function is cancel();

	## Handles `Esc` key press in the file manager.
	Function is handleEscKey();

	## Cycles focus between the directory/input area and action buttons.
	Function is handleMenuKey();

	## Toggles focus between the directory list and filename input.
	Function is handleFocusToggleKey();

	## Moves focus up from action buttons to the filename input when applicable.
	##
	## @return: `true` if focus changed.
	Function of Boolean is handleUpFromActions();

	## Routes a file manager key event to dialog shortcuts.
	##
	## @param key: Key character string.
	## @param ctrl: `true` when Ctrl is held.
	## @param alt: `true` when Alt is held.
	## @param isEsc: `true` when Esc was pressed.
	## @param isUp: `true` when Up arrow was pressed.
	## @return: `true` if handled.
	Function of Boolean is handleKey(String is key, Boolean is ctrl, Boolean is alt, Boolean is isEsc, Boolean is isUp);
}
