#! Package base:sysabi:interfaces
#! Cross-platform native OS windowing ABI contract implemented by per-OS
#! `base:sysabi:{linux,macos,windows}` providers.

Interface is WindowAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	merge [[String]] is using: [
		['base', 'sysabi', 'interfaces', [CursorKind, ResizeEdge]]
	];

	# --- Lifecycle & Native Handles ---

	## Opens a native window and returns a positive handle, or `<= 0` on failure.
	Function of Int is open(String is title, Int is width, Int is height, Boolean is decorated, Boolean is useVulkan);

	## Closes the native window identified by [handle] and releases its resources.
	Function is close(Int is handle);

	## Returns the native display handle (`wl_display*`, `Display*`, `HINSTANCE`, etc.).
	Function of Int is nativeDisplayHandle(Int is handle);

	## Returns the native surface handle (`wl_surface*`, `Window`, `HWND`, `NSWindow*`, etc.).
	Function of Int is nativeSurfaceHandle(Int is handle);

	## Presents an ARGB8888 pixel buffer at [pixelsAddr] to the window surface.
	Function of Boolean is present(Int is handle, Int is pixelsAddr, Int is width, Int is height);

	# --- Event Loop & Input ---

	## Dispatches pending window events; returns `true` while the window remains open.
	Function of Boolean is poll(Int is handle);

	## Dispatches pending window events, waiting up to [timeoutMs] ms; returns `true` while open.
	Function of Boolean is pollTimeout(Int is handle, Int is timeoutMs);

	## Pops the next raw input event into 5 `i32` slots `[kind, a, b, c, d]` at [out5I32Addr].
	Function of Boolean is pollEventRaw(Int is handle, Int is out5I32Addr);

	## Returns the next queued key code, or `0` if none.
	Function of Int is nextKey(Int is handle);

	## Returns the next queued Unicode character codepoint, or `0` if none.
	Function of Int is nextChar(Int is handle);

	## Returns the current keyboard modifier bitmask.
	Function of Int is mods(Int is handle);

	## Returns the current pointer X coordinate in window coordinates.
	Function of Int is pointerX(Int is handle);

	## Returns the current pointer Y coordinate in window coordinates.
	Function of Int is pointerY(Int is handle);

	## Returns `true` when the primary pointer button is currently pressed.
	Function of Boolean is pointerDown(Int is handle);

	## Returns `true` when a queued primary click was consumed.
	Function of Boolean is pollClick(Int is handle);

	## Returns the X coordinate of the most recent primary click.
	Function of Int is clickX(Int is handle);

	## Returns the Y coordinate of the most recent primary click.
	Function of Int is clickY(Int is handle);

	## Returns `true` when a queued secondary click was consumed.
	Function of Boolean is pollRightClick(Int is handle);

	## Returns the X coordinate of the most recent secondary click.
	Function of Int is rightClickX(Int is handle);

	## Returns the Y coordinate of the most recent secondary click.
	Function of Int is rightClickY(Int is handle);

	## Consumes and returns queued vertical scroll delta.
	Function of Int is pollScrollY(Int is handle);

	## Consumes and returns queued horizontal scroll delta.
	Function of Int is pollScrollX(Int is handle);

	# --- Geometry, Monitors & DPI ---

	## Returns the current content width in pixels.
	Function of Int is width(Int is handle);

	## Returns the current content height in pixels.
	Function of Int is height(Int is handle);

	## Resizes the window content area to [width] x [height].
	Function is setSize(Int is handle, Int is width, Int is height);

	## Sets the minimum content size to [minW] x [minH].
	Function is setMinSize(Int is handle, Int is minW, Int is minH);

	## Sets the maximum content size to [maxW] x [maxH] (`0` removes the limit).
	Function is setMaxSize(Int is handle, Int is maxW, Int is maxH);

	## Returns the window's top-left X coordinate in virtual desktop coordinates.
	Function of Int is positionX(Int is handle);

	## Returns the window's top-left Y coordinate in virtual desktop coordinates.
	Function of Int is positionY(Int is handle);

	## Moves the window's top-left corner to ([x], [y]) in virtual desktop coordinates.
	Function is setPosition(Int is handle, Int is x, Int is y);

	## Centers the window on its active monitor.
	Function is center(Int is handle);

	## Returns the display DPI (`96` = 100%, `144` = 150%, `192` = 200%).
	Function of Int is dpi(Int is handle);

	## Enables (`true`) or disables (`false`, default) physical EDID/raw monitor DPI mode.
	Function is setPhysicalDpi(Boolean is enabled);

	## Returns the number of connected monitors.
	Function of Int is monitorCount(Int is handle);

	## Writes 8 `i32` values `[x, y, width, height, workX, workY, workW, workH]` for monitor [index]
	## into [out8I32Addr]; returns `true` when [index] is valid.
	Function of Boolean is monitorWorkArea(Int is handle, Int is index, Int is out8I32Addr);

	## Returns the active screen width in pixels.
	Function of Int is screenWidth(Int is handle);

	## Returns the active screen height in pixels.
	Function of Int is screenHeight(Int is handle);

	# --- Window State, Chrome & Theme ---

	## Sets the window title text.
	Function is setTitle(Int is handle, String is title);

	## Sets the platform application/WM_CLASS identifier.
	Function is setAppId(Int is handle, String is appId);

	## Sets the window icon from an ARGB8888 pixel buffer at [pixelsAddr].
	Function is setIcon(Int is handle, Int is pixelsAddr, Int is width, Int is height);

	## Maximizes the window.
	Function is maximize(Int is handle);

	## Minimizes (iconifies) the window.
	Function is minimize(Int is handle);

	## Restores a maximized or minimized window to normal size.
	Function is restore(Int is handle);

	## Returns `true` when the window is maximized.
	Function of Boolean is isMaximized(Int is handle);

	## Returns `true` when the window is minimized.
	Function of Boolean is isMinimized(Int is handle);

	## Enables or disables borderless fullscreen mode.
	Function is setFullscreen(Int is handle, Boolean is fullscreen);

	## Returns `true` when the window is in fullscreen mode.
	Function of Boolean is isFullscreen(Int is handle);

	## Enables or disables user resizing of the window.
	Function is setResizable(Int is handle, Boolean is resizable);

	## Keeps the window above normal top-level windows when [enabled] is `true`.
	Function is setAlwaysOnTop(Int is handle, Boolean is enabled);

	## Shows (`true`) or hides (`false`) the window.
	Function is setVisible(Int is handle, Boolean is visible);

	## Returns `true` when the window currently has keyboard focus.
	Function of Boolean is isFocused(Int is handle);

	## Requests keyboard focus for the window.
	Function is requestFocus(Int is handle);

	## Configures whether close requests are intercepted instead of closing immediately.
	Function is setInterceptClose(Int is handle, Boolean is enabled);

	## Consumes and returns `true` if a close request was intercepted.
	Function of Boolean is consumeCloseRequested(Int is handle);

	## Begins an interactive window move on the current pointer press.
	Function is startMove(Int is handle);

	## Begins an interactive window resize along [edge] on the current pointer press.
	Function is startResize(Int is handle, ResizeEdge is edge);

	## Returns `true` when the host OS reports a dark system appearance/theme.
	Function of Boolean is isDarkMode(Int is handle);

	# --- Cursors, Pointer Lock & IME ---

	## Sets the active cursor shape to [kind].
	Function is setCursor(Int is handle, CursorKind is kind);

	## Sets a custom ARGB8888 cursor from [pixelsAddr] with hotspot ([hotX], [hotY]).
	Function is setCustomCursor(Int is handle, Int is pixelsAddr, Int is width, Int is height, Int is hotX, Int is hotY);

	## Enables or disables pointer lock / relative mouse mode.
	Function is setCursorLock(Int is handle, Boolean is locked);

	## Updates the active IME composition anchor rectangle at ([x], [y]) with height [h].
	Function is setImePosition(Int is handle, Int is x, Int is y, Int is h);

	# --- Clipboard & Drag-and-Drop ---

	## Writes UTF-8 [text] to the system clipboard.
	Function is setClipboard(Int is handle, String is text);

	## Reads UTF-8 text from the system clipboard, or `''` if unavailable.
	Function of String is getClipboard(Int is handle);

	## Pops the next dropped OS file path, or `''` when empty.
	Function of String is popDroppedFile(Int is handle);
}
