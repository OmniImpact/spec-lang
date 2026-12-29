#! Package base:sysabi:interfaces
#! Platform-neutral OS ABI contract for native windows, input events, cursors, clipboard, drag-and-drop, and OS menu bars (`base:sys:Window`).

Interface is WindowAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Opens a native window with [titleCstr], [width]x[height], [decorated] (`0`/`1`), and [useVulkan] (`0`/`1`).
	Function of Int is openEx(Int is titleCstr, Int is width, Int is height, Int is decorated, Int is useVulkan);

	## Returns the native display handle for [handle] (e.g. `wl_display*`), or `0`.
	Function of Int is displayHandle(Int is handle);

	## Returns the native surface/layer handle for [handle] (e.g. `wl_surface*`, `CAMetalLayer*`, `HWND`), or `0`.
	Function of Int is surfaceHandle(Int is handle);

	## Dispatches pending window events for [handle]; returns `1` while open or `0` on close.
	Function of Int is poll(Int is handle);

	## Dispatches pending window events for [handle], waiting up to [timeoutMs] ms; returns `1` while open or `0` on close.
	Function of Int is pollTimeout(Int is handle, Int is timeoutMs);

	## Returns display DPI for [handle] (`96` = 100%, `192` = 200%).
	Function of Int is dpi(Int is handle);

	## Enables (`1`) or disables (`0`) physical monitor DPI mode.
	Function is setPhysicalDpi(Int is enabled);

	## Closes window [handle] and releases native resources.
	Function of Int is close(Int is handle);

	## Pops the next queued key code for [handle], or `0` when empty.
	Function of Int is nextKey(Int is handle);

	## Pops the next queued Unicode character codepoint for [handle], or `0` when empty.
	Function of Int is nextChar(Int is handle);

	## Returns current content width in pixels for [handle].
	Function of Int is width(Int is handle);

	## Returns current content height in pixels for [handle].
	Function of Int is height(Int is handle);

	## Returns latest pointer X coordinate in pixels for [handle].
	Function of Int is pointerX(Int is handle);

	## Returns latest pointer Y coordinate in pixels for [handle].
	Function of Int is pointerY(Int is handle);

	## Returns `1` and clears pending primary click for [handle], or `0`.
	Function of Int is pollClick(Int is handle);

	## Returns X coordinate of the last primary click for [handle].
	Function of Int is clickX(Int is handle);

	## Returns Y coordinate of the last primary click for [handle].
	Function of Int is clickY(Int is handle);

	## Returns `1` and clears pending secondary click for [handle], or `0`.
	Function of Int is pollRightClick(Int is handle);

	## Returns X coordinate of the last secondary click for [handle].
	Function of Int is rightClickX(Int is handle);

	## Returns Y coordinate of the last secondary click for [handle].
	Function of Int is rightClickY(Int is handle);

	## Pops the next structured event into 5 `i32` slots at [out5I32Ptr]; returns `1` if popped or `0`.
	Function of Int is pollEvent(Int is handle, Int is out5I32Ptr);

	## Returns and resets accumulated vertical scroll delta for [handle].
	Function of Int is pollScrollY(Int is handle);

	## Returns and resets accumulated horizontal scroll delta for [handle].
	Function of Int is pollScrollX(Int is handle);

	## Returns `1` while the primary pointer button is pressed in [handle], else `0`.
	Function of Int is pointerDown(Int is handle);

	## Updates the window title for [handle] from UTF-8 [titleCstr].
	Function of Int is setTitle(Int is handle, Int is titleCstr);

	## Returns active modifier bitmask (`1`=Shift, `2`=Ctrl, `4`=Alt, `8`=Super) for [handle].
	Function of Int is mods(Int is handle);

	## Sets the standard OS cursor shape [kind] for [handle] (`11` hides cursor).
	Function of Int is setCursor(Int is handle, Int is kind);

	## Sets a custom ARGB8888 cursor ([width]x[height], hotspot [hotX],[hotY]) for [handle].
	Function of Int is setCustomCursor(Int is handle, Int is pixelsAddr, Int is width, Int is height, Int is hotX, Int is hotY);

	## Sets the minimum content size ([minW]x[minH] pixels) for [handle].
	Function of Int is setMinSize(Int is handle, Int is minW, Int is minH);

	## Sets the desktop application identifier [appIdCstr] for [handle].
	Function of Int is setAppId(Int is handle, Int is appIdCstr);

	## Sets the window/application icon from ARGB8888 [pixelsAddr] ([width]x[height]).
	Function of Int is setIcon(Int is handle, Int is pixelsAddr, Int is width, Int is height);

	## Writes UTF-8 [textCstr] to the OS clipboard.
	Function of Int is setClipboard(Int is handle, Int is textCstr);

	## Reads UTF-8 text from the OS clipboard, returning a C-string pointer or `0`.
	Function of Int is getClipboard(Int is handle);

	## Pops the next dropped file path C-string for [handle], or `0` when empty.
	Function of Int is popDroppedFile(Int is handle);

	## Enables (`1`) or disables (`0`) close-request interception for [handle].
	Function of Int is setInterceptClose(Int is handle, Int is enabled);

	## Returns `1` and clears a pending intercepted close request for [handle], else `0`.
	Function of Int is consumeCloseRequest(Int is handle);

	## Returns screen width in pixels for the display hosting [handle].
	Function of Int is screenWidth(Int is handle);

	## Returns screen height in pixels for the display hosting [handle].
	Function of Int is screenHeight(Int is handle);

	## Returns the display refresh rate in Hz for the monitor hosting [handle], or `0` if unavailable.
	Function of Int is screenRefreshRateHz(Int is handle);

	## Resizes [handle]'s content area to [width]x[height] pixels.
	Function of Int is setSize(Int is handle, Int is width, Int is height);

	## Centers [handle] on its display.
	Function of Int is center(Int is handle);

	## Maximizes/zooms [handle].
	Function of Int is maximize(Int is handle);

	## Starts an interactive window drag move on [handle].
	Function of Int is startMove(Int is handle);

	## Enables (`1`) or removes (`0`) native window border decorations on [handle].
	Function of Int is setDecorated(Int is handle, Int is enabled);

	## Pins (`1`) or unpins (`0`) [handle] above normal desktop windows.
	Function of Int is setAlwaysOnTop(Int is handle, Int is enabled);

	## Sets window opacity [percent] (`0..100`) on [handle].
	Function of Int is setOpacity(Int is handle, Int is percent);

	## Returns `1` when the host OS provides a native top-level menu bar, else `0`.
	Function of Int is supportsOsMenuBar();

	## Begins building a native OS menu bar for [appTitleCstr].
	Function of Int is menuBegin(Int is appTitleCstr);

	## Adds a top-level menu titled [titleCstr] and returns its handle.
	Function of Int is menuAddMenu(Int is titleCstr);

	## Adds an item (or submenu when [hasSubmenu] != 0) to [parentMenuHandle].
	Function of Int is menuAddItem(
		Int is parentMenuHandle,
		Int is itemUid,
		Int is labelCstr,
		Int is kind,
		Int is checked,
		Int is enabled,
		Int is iconPixelsAddr,
		Int is iconW,
		Int is iconH,
		Int is hasSubmenu
	);

	## Updates an existing menu item identified by [itemUid].
	Function of Int is menuUpdateItem(Int is itemUid, Int is labelCstr, Int is checked, Int is enabled);

	## Commits and activates the staged OS menu bar.
	Function of Int is menuCommit();

	## Pops the next triggered OS menu item UID, or `0` when empty.
	Function of Int is pollMenuAction();

	## Presents an ARGB8888 pixel buffer ([width]x[height]) at [pixelsAddr] to [handle].
	Function of Int is present(Int is handle, Int is pixelsAddr, Int is width, Int is height);
}
