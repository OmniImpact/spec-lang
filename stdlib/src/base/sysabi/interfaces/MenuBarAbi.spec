#! Package base:sysabi:interfaces
#! Cross-platform native OS menu bar ABI contract (macOS global menu bar,
#! Linux DBus/AppMenu/GTK/Wayland menu integration, optional Windows menus).

Interface is MenuBarAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Returns `true` when the host OS / desktop environment supports a native system menu bar.
	Function of Boolean is isSupported();

	## Begins constructing a new application menu bar for [appTitle].
	Function of Boolean is begin(String is appTitle);

	## Adds a top-level menu with [title] and returns its handle (`> 0` on success).
	Function of Int is addMenu(String is title);

	## Adds an item or submenu entry to [parentMenuHandle] and returns its handle (`> 0` on success).
	Function of Int is addItem(
		Int is parentMenuHandle,
		Int is itemUid,
		String is label,
		Int is kind,
		Boolean is checked,
		Boolean is enabled,
		Int is iconPixelsAddr,
		Int is iconW,
		Int is iconH,
		Boolean is hasSubmenu
	);

	## Updates an existing menu item's label, checked state, and enabled state.
	Function of Boolean is updateItem(Int is itemUid, String is label, Boolean is checked, Boolean is enabled);

	## Commits the pending menu bar definition so it becomes active in the OS shell.
	Function of Boolean is commit();

	## Associates the native menu bar with [windowHandle] (no-op on platforms with a global menu bar like macOS).
	Function of Boolean is attachWindow(Int is windowHandle);

	## Returns the UID of the next activated menu item, or `0` if none are queued.
	Function of Int is pollAction();
}
