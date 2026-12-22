#! Package base:sys
#! Safe Spec wrapper over `base:sysinternal:Window` / `base:sysabi:macos:MacOsWindowAbi` for native OS windowing.

Class is Window{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', [as Mem(), OsError, Process]],
		['base', 'sysabi', 'macos', MacOsWindowAbi],
		['base', 'sysabi', 'windows', WindowsWindowAbi],
		['base', 'sysinternal', Window]
	];

	held MacOsWindowAbi is macAbi: ();
	held WindowsWindowAbi is winAbi: ();

	Int is handle: -1;

	local Function of Int is cstrAddr(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		return if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 0) }, { 0 });
	}

	## Opens a native OS window.
	Function of Boolean is open(String is title: 'Suit', Int is width: 800, Int is height: 600, Boolean is decorated: true, Boolean is useVulkan: false){
		if { handle > 0 } then { close(); }
		local Int is decFlag: if({ decorated }, { 1 }, { 0 });
		local Int is vkFlag: if({ useVulkan }, { 1 }, { 0 });
		if { Process:isMacOs } then {
			handle: Window:macAbi:openEx(
				titleCstr: cstrAddr(s: title), width: width, height: height, decorated: decFlag, useVulkan: vkFlag
			);
		} else if { Process:isWindows } then {
			handle: Window:winAbi:openEx(
				titleCstr: cstrAddr(s: title), width: width, height: height, decorated: decFlag, useVulkan: vkFlag
			);
		} else {
			handle: base:sysinternal:Window:pal_window_open_ex(
				title_cstr: cstrAddr(s: title), width: width, height: height, decorated: decFlag, use_vulkan: vkFlag
			);
		}
		return handle > 0;
	}

	## Returns the native display handle (`wl_display*`, etc.).
	Function of Int is nativeDisplayHandle(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:displayHandle(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:displayHandle(handle: handle); }
		return base:sysinternal:Window:pal_window_display_handle(handle: handle);
	}

	## Returns the native surface handle (`wl_surface*`, etc.).
	Function of Int is nativeSurfaceHandle(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:surfaceHandle(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:surfaceHandle(handle: handle); }
		return base:sysinternal:Window:pal_window_surface_handle(handle: handle);
	}

	## Dispatches pending window events; returns `true` while the window remains open.
	Function of Boolean is poll(){
		if { handle <= 0 } then { return false; }
		local Int is alive: if({ Process:isMacOs }, {
			Window:macAbi:poll(handle: handle)
		}, {
			if({ Process:isWindows }, {
				Window:winAbi:poll(handle: handle)
			}, {
				base:sysinternal:Window:pal_window_poll(handle: handle)
			})
		});
		if { alive == 0 } then {
			close();
			return false;
		}
		return true;
	}

	## Dispatches pending window events, waiting up to [timeoutMs] ms for input; returns `true` while open.
	Function of Boolean is pollTimeout(Int is timeoutMs){
		if { handle <= 0 } then { return false; }
		local Int is alive: if({ Process:isMacOs }, {
			Window:macAbi:pollTimeout(handle: handle, timeoutMs: timeoutMs)
		}, {
			if({ Process:isWindows }, {
				Window:winAbi:pollTimeout(handle: handle, timeoutMs: timeoutMs)
			}, {
				base:sysinternal:Window:pal_window_poll_timeout(handle: handle, timeout_ms: timeoutMs)
			})
		});
		if { alive == 0 } then {
			close();
			return false;
		}
		return true;
	}

	## Returns the display DPI (`96` = 100%, `144` = 150%, `192` = 200%).
	Function of Int is dpi(){
		if { handle <= 0 } then { return 96; }
		local Int is d: if({ Process:isMacOs }, {
			Window:macAbi:dpi(handle: handle)
		}, {
			if({ Process:isWindows }, {
				Window:winAbi:dpi(handle: handle)
			}, {
				base:sysinternal:Window:pal_window_dpi(handle: handle)
			})
		});
		return if({ d > 0 }, { d }, { 96 });
	}

	## Returns the typographic point-to-pixel scale factor (`dpi / 72.0`, since 1pt = 1/72 inch).
	Function of Float is scaleFactor(){
		return (dpi() as Float) / 72.0;
	}

	## Configures whether display DPI uses physical monitor dimensions (`true`) or OS logical 96 DPI scaling (`false`, default).
	Function is setPhysicalDpi(Boolean is enabled){
		local Int is flag: if({ enabled }, { 1 }, { 0 });
		if { Process:isMacOs } then {
			Window:macAbi:setPhysicalDpi(enabled: flag);
		} else if { Process:isWindows } then {
			Window:winAbi:setPhysicalDpi(enabled: flag);
		} else {
			base:sysinternal:Window:pal_window_set_physical_dpi(enabled: flag);
		}
	}

	## Closes the window if open.
	Function is close(){
		if { handle > 0 } then {
			if { Process:isMacOs } then {
				Window:macAbi:close(handle: handle);
			} else if { Process:isWindows } then {
				Window:winAbi:close(handle: handle);
			} else {
				base:sysinternal:Window:pal_window_close(handle: handle);
			}
			handle: -1;
		}
	}

	## True when the native window is currently open.
	Function of Boolean is isOpen(){
		return handle > 0;
	}

	## Returns the last windowing error message.
	Function of String is lastError(){
		return OsError:lastMessage(default: '');
	}

	## Returns the next queued ASCII/key code, or `0` if none.
	Function of Int is nextKey(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:nextKey(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:nextKey(handle: handle); }
		return base:sysinternal:Window:pal_window_next_key(handle: handle);
	}

	## Returns the current content width in pixels.
	Function of Int is width(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:width(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:width(handle: handle); }
		return base:sysinternal:Window:pal_window_width(handle: handle);
	}

	## Returns the current content height in pixels.
	Function of Int is height(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:height(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:height(handle: handle); }
		return base:sysinternal:Window:pal_window_height(handle: handle);
	}

	## Computes/returns pointer x (`Int`).
	Function of Int is pointerX(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:pointerX(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:pointerX(handle: handle); }
		return base:sysinternal:Window:pal_window_pointer_x(handle: handle);
	}

	## Computes/returns pointer y (`Int`).
	Function of Int is pointerY(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:pointerY(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:pointerY(handle: handle); }
		return base:sysinternal:Window:pal_window_pointer_y(handle: handle);
	}

	## Performs poll click, returning `true` on success.
	Function of Boolean is pollClick(){
		if { handle <= 0 } then { return false; }
		if { Process:isMacOs } then { return Window:macAbi:pollClick(handle: handle) != 0; }
		if { Process:isWindows } then { return Window:winAbi:pollClick(handle: handle) != 0; }
		return base:sysinternal:Window:pal_window_poll_click(handle: handle) != 0;
	}

	## Computes/returns click x (`Int`).
	Function of Int is clickX(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:clickX(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:clickX(handle: handle); }
		return base:sysinternal:Window:pal_window_click_x(handle: handle);
	}

	## Computes/returns click y (`Int`).
	Function of Int is clickY(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:clickY(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:clickY(handle: handle); }
		return base:sysinternal:Window:pal_window_click_y(handle: handle);
	}

	## Performs poll right click, returning `true` on success.
	Function of Boolean is pollRightClick(){
		if { handle <= 0 } then { return false; }
		if { Process:isMacOs } then { return Window:macAbi:pollRightClick(handle: handle) != 0; }
		if { Process:isWindows } then { return Window:winAbi:pollRightClick(handle: handle) != 0; }
		return base:sysinternal:Window:pal_window_poll_right_click(handle: handle) != 0;
	}

	## Computes/returns right click x (`Int`).
	Function of Int is rightClickX(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:rightClickX(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:rightClickX(handle: handle); }
		return base:sysinternal:Window:pal_window_right_click_x(handle: handle);
	}

	## Computes/returns right click y (`Int`).
	Function of Int is rightClickY(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:rightClickY(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:rightClickY(handle: handle); }
		return base:sysinternal:Window:pal_window_right_click_y(handle: handle);
	}

	## Pops the next raw input event into 5 `i32` slots `[kind, a, b, c, d]` at [out5I32Addr]; returns `true` if popped.
	Function of Boolean is pollEventRaw(Int is out5I32Addr){
		if { handle <= 0 || out5I32Addr == 0 } then { return false; }
		if { Process:isMacOs } then { return Window:macAbi:pollEvent(handle: handle, out5I32Ptr: out5I32Addr) != 0; }
		if { Process:isWindows } then { return Window:winAbi:pollEvent(handle: handle, out5I32Ptr: out5I32Addr) != 0; }
		return base:sysinternal:Window:pal_window_poll_event(handle: handle, out_5_i32_ptr: out5I32Addr) != 0;
	}

	## Computes/returns poll scroll y (`Int`).
	Function of Int is pollScrollY(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:pollScrollY(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:pollScrollY(handle: handle); }
		return base:sysinternal:Window:pal_window_poll_scroll_y(handle: handle);
	}

	## Computes/returns poll scroll x (`Int`).
	Function of Int is pollScrollX(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:pollScrollX(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:pollScrollX(handle: handle); }
		return base:sysinternal:Window:pal_window_poll_scroll_x(handle: handle);
	}

	## Performs pointer down, returning `true` on success.
	Function of Boolean is pointerDown(){
		if { handle <= 0 } then { return false; }
		if { Process:isMacOs } then { return Window:macAbi:pointerDown(handle: handle) != 0; }
		if { Process:isWindows } then { return Window:winAbi:pointerDown(handle: handle) != 0; }
		return base:sysinternal:Window:pal_window_pointer_down(handle: handle) != 0;
	}

	## Sets title using [title].
	Function is setTitle(String is title){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:setTitle(handle: handle, titleCstr: cstrAddr(s: title));
		} else if { Process:isWindows } then {
			Window:winAbi:setTitle(handle: handle, titleCstr: cstrAddr(s: title));
		} else {
			base:sysinternal:Window:pal_window_set_title(handle: handle, title_cstr: cstrAddr(s: title));
		}
	}

	## Computes/returns next char (`Int`).
	Function of Int is nextChar(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:nextChar(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:nextChar(handle: handle); }
		return base:sysinternal:Window:pal_window_next_char(handle: handle);
	}

	## Computes/returns mods (`Int`).
	Function of Int is mods(){
		if { handle <= 0 } then { return 0; }
		if { Process:isMacOs } then { return Window:macAbi:mods(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:mods(handle: handle); }
		return base:sysinternal:Window:pal_window_mods(handle: handle);
	}

	## Sets cursor using [kind].
	Function is setCursor(Int is kind){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:setCursor(handle: handle, kind: kind);
		} else if { Process:isWindows } then {
			Window:winAbi:setCursor(handle: handle, kind: kind);
		} else {
			base:sysinternal:Window:pal_window_set_cursor(handle: handle, kind: kind);
		}
	}

	## Sets a custom ARGB8888 cursor from [pixelsAddr] with size ([width], [height]) and hotspot ([hotX], [hotY]).
	Function is setCustomCursor(Int is pixelsAddr, Int is width, Int is height, Int is hotX: 0, Int is hotY: 0){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:setCustomCursor(
				handle: handle, pixelsAddr: pixelsAddr, width: width, height: height, hotX: hotX, hotY: hotY
			);
		} else if { Process:isWindows } then {
			Window:winAbi:setCustomCursor(
				handle: handle, pixelsAddr: pixelsAddr, width: width, height: height, hotX: hotX, hotY: hotY
			);
		} else {
			base:sysinternal:Window:pal_window_set_custom_cursor(
				handle: handle, pixels_addr: pixelsAddr, width: width, height: height, hot_x: hotX, hot_y: hotY
			);
		}
	}

	## Shows or hides the OS cursor for this window (`false` hides it; `true` restores default).
	Function is setCursorVisible(Boolean is visible){
		if { handle <= 0 } then { return; }
		local Int is k: if({ visible }, { 0 }, { 11 });
		if { Process:isMacOs } then {
			Window:macAbi:setCursor(handle: handle, kind: k);
		} else if { Process:isWindows } then {
			Window:winAbi:setCursor(handle: handle, kind: k);
		} else {
			base:sysinternal:Window:pal_window_set_cursor(handle: handle, kind: k);
		}
	}

	## Sets min size using [minW], [minH].
	Function is setMinSize(Int is minW, Int is minH){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:setMinSize(handle: handle, minW: minW, minH: minH);
		} else if { Process:isWindows } then {
			Window:winAbi:setMinSize(handle: handle, minW: minW, minH: minH);
		} else {
			base:sysinternal:Window:pal_window_set_min_size(handle: handle, min_w: minW, min_h: minH);
		}
	}

	## Sets app id using [appId].
	Function is setAppId(String is appId){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:setAppId(handle: handle, appIdCstr: cstrAddr(s: appId));
		} else if { Process:isWindows } then {
			Window:winAbi:setAppId(handle: handle, appIdCstr: cstrAddr(s: appId));
		} else {
			base:sysinternal:Window:pal_window_set_app_id(handle: handle, app_id_cstr: cstrAddr(s: appId));
		}
	}

	## Sets icon using [pixelsAddr], [width], [height].
	Function is setIcon(Int is pixelsAddr, Int is width, Int is height){
		if { handle <= 0 || pixelsAddr == 0 || width <= 0 || height <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:setIcon(handle: handle, pixelsAddr: pixelsAddr, width: width, height: height);
		} else if { Process:isWindows } then {
			Window:winAbi:setIcon(handle: handle, pixelsAddr: pixelsAddr, width: width, height: height);
		} else {
			base:sysinternal:Window:pal_window_set_icon(handle: handle, pixels_addr: pixelsAddr, width: width, height: height);
		}
	}

	## Sets clipboard using [text].
	Function is setClipboard(String is text){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:setClipboard(handle: handle, textCstr: cstrAddr(s: text));
		} else if { Process:isWindows } then {
			Window:winAbi:setClipboard(handle: handle, textCstr: cstrAddr(s: text));
		} else {
			base:sysinternal:Window:pal_window_set_clipboard(handle: handle, text_cstr: cstrAddr(s: text));
		}
	}

	## Returns clipboard.
	Function of String is getClipboard(){
		if { handle <= 0 } then { return ''; }
		local Int is ptr: if({ Process:isMacOs }, {
			Window:macAbi:getClipboard(handle: handle)
		}, {
			if({ Process:isWindows }, {
				Window:winAbi:getClipboard(handle: handle)
			}, {
				base:sysinternal:Window:pal_window_get_clipboard(handle: handle)
			})
		});
		if { ptr == 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: ptr, len: Mem:cstrLen(cstrAddr: ptr));
	}

	## Pops the next dropped OS file path for the most recent `FileDrop` event, or `''` when empty.
	Function of String is popDroppedFile(){
		if { handle <= 0 } then { return ''; }
		local Int is ptr: if({ Process:isMacOs }, {
			Window:macAbi:popDroppedFile(handle: handle)
		}, {
			if({ Process:isWindows }, {
				Window:winAbi:popDroppedFile(handle: handle)
			}, {
				base:sysinternal:Window:pal_window_pop_dropped_file(handle: handle)
			})
		});
		if { ptr == 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: ptr, len: Mem:cstrLen(cstrAddr: ptr));
	}

	## Sets intercept close using [enabled].
	Function is setInterceptClose(Boolean is enabled){
		if { handle <= 0 } then { return; }
		local Int is flag: if({ enabled }, { 1 }, { 0 });
		if { Process:isMacOs } then {
			Window:macAbi:setInterceptClose(handle: handle, enabled: flag);
		} else if { Process:isWindows } then {
			Window:winAbi:setInterceptClose(handle: handle, enabled: flag);
		} else {
			base:sysinternal:Window:pal_window_set_intercept_close(handle: handle, enabled: flag);
		}
	}

	## Performs consume close requested, returning `true` on success.
	Function of Boolean is consumeCloseRequested(){
		if { handle <= 0 } then { return false; }
		if { Process:isMacOs } then { return Window:macAbi:consumeCloseRequest(handle: handle) != 0; }
		if { Process:isWindows } then { return Window:winAbi:consumeCloseRequest(handle: handle) != 0; }
		return base:sysinternal:Window:pal_window_consume_close_request(handle: handle) != 0;
	}

	## Computes/returns screen width (`Int`).
	Function of Int is screenWidth(){
		if { handle <= 0 } then { return 1920; }
		if { Process:isMacOs } then { return Window:macAbi:screenWidth(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:screenWidth(handle: handle); }
		return base:sysinternal:Window:pal_window_screen_width(handle: handle);
	}

	## Computes/returns screen height (`Int`).
	Function of Int is screenHeight(){
		if { handle <= 0 } then { return 1080; }
		if { Process:isMacOs } then { return Window:macAbi:screenHeight(handle: handle); }
		if { Process:isWindows } then { return Window:winAbi:screenHeight(handle: handle); }
		return base:sysinternal:Window:pal_window_screen_height(handle: handle);
	}

	## Sets size using [width], [height].
	Function is setSize(Int is width, Int is height){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:setSize(handle: handle, width: width, height: height);
		} else if { Process:isWindows } then {
			Window:winAbi:setSize(handle: handle, width: width, height: height);
		} else {
			base:sysinternal:Window:pal_window_set_size(handle: handle, width: width, height: height);
		}
	}

	## Executes center.
	Function is center(){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:center(handle: handle);
		} else if { Process:isWindows } then {
			Window:winAbi:center(handle: handle);
		} else {
			base:sysinternal:Window:pal_window_center(handle: handle);
		}
	}

	## Executes maximize.
	Function is maximize(){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:maximize(handle: handle);
		} else if { Process:isWindows } then {
			Window:winAbi:maximize(handle: handle);
		} else {
			base:sysinternal:Window:pal_window_maximize(handle: handle);
		}
	}

	## Begins an interactive window move on the current pointer press.
	Function is startMove(){
		if { handle <= 0 } then { return; }
		if { Process:isMacOs } then {
			Window:macAbi:startMove(handle: handle);
		} else if { Process:isWindows } then {
			Window:winAbi:startMove(handle: handle);
		} else {
			base:sysinternal:Window:pal_window_start_move(handle: handle);
		}
	}

	## Returns `true` when the host OS provides an OS-level menu bar (e.g. macOS).
	held Function of Boolean is osMenuBarSupported(){
		if { Process:isMacOs } then { return Window:macAbi:supportsOsMenuBar() != 0; }
		if { Process:isWindows } then { return Window:winAbi:supportsOsMenuBar() != 0; }
		return base:sysinternal:Window:pal_window_supports_os_menu_bar() != 0;
	}

	## Returns `true` when the host OS provides an OS-level menu bar (e.g. macOS).
	Function of Boolean is supportsOsMenuBar(){
		return Window:osMenuBarSupported();
	}

	## Performs menu begin ([appTitle]), returning `true` on success.
	Function of Boolean is menuBegin(String is appTitle: ''){
		if { Process:isMacOs } then { return Window:macAbi:menuBegin(appTitleCstr: cstrAddr(s: appTitle)) != 0; }
		if { Process:isWindows } then { return Window:winAbi:menuBegin(appTitleCstr: cstrAddr(s: appTitle)) != 0; }
		return base:sysinternal:Window:pal_window_menu_begin(app_title_cstr: cstrAddr(s: appTitle)) != 0;
	}

	## Computes/returns menu add menu (`Int`) from [title].
	Function of Int is menuAddMenu(String is title){
		if { Process:isMacOs } then { return Window:macAbi:menuAddMenu(titleCstr: cstrAddr(s: title)); }
		if { Process:isWindows } then { return Window:winAbi:menuAddMenu(titleCstr: cstrAddr(s: title)); }
		return base:sysinternal:Window:pal_window_menu_add_menu(title_cstr: cstrAddr(s: title));
	}

	## Computes/returns menu add item (`Int`) from [parentMenuHandle], [itemUid], [label], [kind], ....
	Function of Int is menuAddItem(
		Int is parentMenuHandle,
		Int is itemUid,
		String is label,
		Int is kind: 0,
		Boolean is checked: false,
		Boolean is enabled: true,
		Int is iconPixelsAddr: 0,
		Int is iconW: 0,
		Int is iconH: 0,
		Boolean is hasSubmenu: false
	){
		local Int is ck: if({ checked }, { 1 }, { 0 });
		local Int is en: if({ enabled }, { 1 }, { 0 });
		local Int is hs: if({ hasSubmenu }, { 1 }, { 0 });
		if { Process:isMacOs } then {
			return Window:macAbi:menuAddItem(
				parentMenuHandle: parentMenuHandle, itemUid: itemUid, labelCstr: cstrAddr(s: label),
				kind: kind, checked: ck, enabled: en,
				iconPixelsAddr: iconPixelsAddr, iconW: iconW, iconH: iconH, hasSubmenu: hs
			);
		}
		if { Process:isWindows } then {
			return Window:winAbi:menuAddItem(
				parentMenuHandle: parentMenuHandle, itemUid: itemUid, labelCstr: cstrAddr(s: label),
				kind: kind, checked: ck, enabled: en,
				iconPixelsAddr: iconPixelsAddr, iconW: iconW, iconH: iconH, hasSubmenu: hs
			);
		}
		return base:sysinternal:Window:pal_window_menu_add_item(
			parent_menu_handle: parentMenuHandle, item_uid: itemUid, label_cstr: cstrAddr(s: label),
			kind: kind, checked: ck, enabled: en,
			icon_pixels_addr: iconPixelsAddr, icon_w: iconW, icon_h: iconH, has_submenu: hs
		);
	}

	## Performs menu update item ([itemUid], [label], [checked], [enabled]), returning `true` on success.
	Function of Boolean is menuUpdateItem(Int is itemUid, String is label, Boolean is checked, Boolean is enabled){
		local Int is ck: if({ checked }, { 1 }, { 0 });
		local Int is en: if({ enabled }, { 1 }, { 0 });
		if { Process:isMacOs } then {
			return Window:macAbi:menuUpdateItem(itemUid: itemUid, labelCstr: cstrAddr(s: label), checked: ck, enabled: en) != 0;
		}
		if { Process:isWindows } then {
			return Window:winAbi:menuUpdateItem(itemUid: itemUid, labelCstr: cstrAddr(s: label), checked: ck, enabled: en) != 0;
		}
		return base:sysinternal:Window:pal_window_menu_update_item(
			item_uid: itemUid, label_cstr: cstrAddr(s: label), checked: ck, enabled: en
		) != 0;
	}

	## Performs menu commit, returning `true` on success.
	Function of Boolean is menuCommit(){
		if { Process:isMacOs } then { return Window:macAbi:menuCommit() != 0; }
		if { Process:isWindows } then { return Window:winAbi:menuCommit() != 0; }
		return base:sysinternal:Window:pal_window_menu_commit() != 0;
	}

	## Computes/returns poll menu action (`Int`).
	Function of Int is pollMenuAction(){
		if { Process:isMacOs } then { return Window:macAbi:pollMenuAction(); }
		if { Process:isWindows } then { return Window:winAbi:pollMenuAction(); }
		return base:sysinternal:Window:pal_window_poll_menu_action();
	}

	## Presents an ARGB8888 pixel buffer at [pixelsAddr] to the window.
	Function of Boolean is present(Int is pixelsAddr, Int is width, Int is height){
		if { handle <= 0 || pixelsAddr == 0 } then { return false; }
		if { Process:isMacOs } then {
			return Window:macAbi:present(handle: handle, pixelsAddr: pixelsAddr, width: width, height: height) != 0;
		}
		if { Process:isWindows } then {
			return Window:winAbi:present(handle: handle, pixelsAddr: pixelsAddr, width: width, height: height) != 0;
		}
		return base:sysinternal:Window:pal_window_present(
			handle: handle, pixels_addr: pixelsAddr, width: width, height: height
		) != 0;
	}
}
