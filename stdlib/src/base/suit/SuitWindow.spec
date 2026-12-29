#! Package base:suit
#! Suit (Spec UI Toolkit) native window abstraction.

Class is SuitWindow{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'fabric', 'svg', [SvgAsset, SvgBitmap, SvgRenderer]],
		['base', 'suit', SuitCanvas],
		['base', 'suit', InputEvent],
		['base', 'sys', Window]
	];

	String is title: 'Suit';
	Int is width: 800;
	Int is height: 600;
	Boolean is decorated: true;
	Boolean is useVulkan: false;
	Window is native: ();
	Int is evBufAddr: 0;

	## Opens the native window; returns `true` on success.
	Function of Boolean is open(){
		return native:open(title: title, width: width, height: height, decorated: decorated, useVulkan: useVulkan);
	}

	## Computes/returns native display handle (`Int`).
	Function of Int is nativeDisplayHandle(){
		return native:nativeDisplayHandle();
	}

	## Computes/returns native surface handle (`Int`).
	Function of Int is nativeSurfaceHandle(){
		return native:nativeSurfaceHandle();
	}

	## Polls/dispatches pending window events; returns `true` while open.
	Function of Boolean is poll(){
		return native:poll();
	}

	## Dispatches pending window events, waiting up to [timeoutMs] ms for input.
	Function of Boolean is pollTimeout(Int is timeoutMs){
		return native:pollTimeout(timeoutMs: timeoutMs);
	}

	## Closes the native window.
	Function is close(){
		native:close();
	}

	## True when the window is currently open.
	Function of Boolean is isOpen(){
		return native:isOpen();
	}

	## Returns the last native windowing error message.
	Function of String is lastError(){
		return native:lastError();
	}

	## Returns the next queued ASCII/key code (`'w'`, `'a'`, `'s'`, `'d'`, `'q'`, `'e'`, `27`), or `0`.
	Function of Int is nextKey(){
		return native:nextKey();
	}

	## Returns the current content width in pixels.
	Function of Int is width(){
		return native:width();
	}

	## Returns the current content height in pixels.
	Function of Int is height(){
		return native:height();
	}

	## Returns the display DPI for this window.
	Function of Int is dpi(){
		return native:dpi();
	}

	## Returns the typographic point-to-pixel scale factor (`dpi / 72.0`).
	Function of Float is scaleFactor(){
		return native:scaleFactor();
	}

	## Computes/returns pointer x (`Int`).
	Function of Int is pointerX(){ return native:pointerX(); }
	## Computes/returns pointer y (`Int`).
	Function of Int is pointerY(){ return native:pointerY(); }
	## Performs poll click, returning `true` on success.
	Function of Boolean is pollClick(){ return native:pollClick(); }
	## Computes/returns click x (`Int`).
	Function of Int is clickX(){ return native:clickX(); }
	## Computes/returns click y (`Int`).
	Function of Int is clickY(){ return native:clickY(); }
	## Performs poll right click, returning `true` on success.
	Function of Boolean is pollRightClick(){ return native:pollRightClick(); }
	## Computes/returns right click x (`Int`).
	Function of Int is rightClickX(){ return native:rightClickX(); }
	## Computes/returns right click y (`Int`).
	Function of Int is rightClickY(){ return native:rightClickY(); }

	held Array of Function is eventBuilders: Array([
		local Function of InputEvent(Int is _a, Int is _b, Int is _c, Int is _d){ InputEvent:None },
		local Function of InputEvent(Int is a, Int is b, Int is _c, Int is _d){ InputEvent:PointerMotion(x: a, y: b) },
		local Function of InputEvent(Int is a, Int is b, Int is c, Int is d){ InputEvent:PointerButton(button: a, pressed: b != 0, x: c, y: d) },
		local Function of InputEvent(Int is a, Int is b, Int is c, Int is _d){ InputEvent:PointerAxis(axis: a, delta: b, precise: c != 0) },
		local Function of InputEvent(Int is a, Int is b, Int is c, Int is _d){ InputEvent:Key(key: a, pressed: b != 0, mods: c) },
		local Function of InputEvent(Int is a, Int is b, Int is _c, Int is _d){ InputEvent:TextChar(codepoint: a, mods: b) },
		local Function of InputEvent(Int is a, Int is b, Int is c, Int is _d){ InputEvent:TouchDown(id: a, x: b, y: c) },
		local Function of InputEvent(Int is a, Int is _b, Int is _c, Int is _d){ InputEvent:TouchUp(id: a) },
		local Function of InputEvent(Int is a, Int is b, Int is c, Int is _d){ InputEvent:TouchMotion(id: a, x: b, y: c) },
		local Function of InputEvent(Int is _a, Int is _b, Int is _c, Int is _d){ InputEvent:TouchCancel },
		local Function of InputEvent(Int is a, Int is b, Int is c, Int is _d){ InputEvent:PointerEnter(entered: a != 0, x: b, y: c) },
		local Function of InputEvent(Int is a, Int is _b, Int is _c, Int is _d){ InputEvent:KeyFocus(focused: a != 0) },
		local Function of InputEvent(Int is a, Int is b, Int is c, Int is d){ InputEvent:PointerPinch(phase: a, scalePermille: b, dx: c, dy: d) },
		local Function of InputEvent(Int is a, Int is b, Int is _c, Int is _d){ InputEvent:FileDrop(path: '', x: a, y: b) }
	]);

	## Pops the next raw input event as an [InputEvent] variant (`InputEvent:None` when empty),
	## covering all pointer buttons (left/right/middle/side/extra), pointer motion, scroll axes,
	## keys (press/release), UTF-8 chars, touch events, and enter/focus events.
	Function of InputEvent is pollEvent(){
		if { evBufAddr == 0 } then { evBufAddr: Mem:alloc(bytes: 20); }
		if { !native:pollEventRaw(out5I32Addr: evBufAddr) } then { return InputEvent:None; }
		local Int is kind: Mem:loadS32(ptr: evBufAddr, byteOffset: 0);
		if { kind < 0 || kind >= SuitWindow:eventBuilders:length() } then { return InputEvent:None; }
		if { kind == 13 } then {
			return InputEvent:FileDrop(
				path: native:popDroppedFile(),
				x: Mem:loadS32(ptr: evBufAddr, byteOffset: 4),
				y: Mem:loadS32(ptr: evBufAddr, byteOffset: 8)
			);
		}
		local Function is ctor: SuitWindow:eventBuilders:get(index: kind);
		return ctor(
			Mem:loadS32(ptr: evBufAddr, byteOffset: 4),
			Mem:loadS32(ptr: evBufAddr, byteOffset: 8),
			Mem:loadS32(ptr: evBufAddr, byteOffset: 12),
			Mem:loadS32(ptr: evBufAddr, byteOffset: 16)
		) as InputEvent;
	}

	## Destroys native/backing storage owned by this instance.
	Function is destroy(){
		if { evBufAddr != 0 } then {
			Mem:free(ptr: evBufAddr);
			evBufAddr: 0;
		}
	}
	## Computes/returns poll scroll y (`Int`).
	Function of Int is pollScrollY(){ return native:pollScrollY(); }
	## Computes/returns poll scroll x (`Int`).
	Function of Int is pollScrollX(){ return native:pollScrollX(); }
	## Performs pointer down, returning `true` on success.
	Function of Boolean is pointerDown(){ return native:pointerDown(); }
	## Sets title using [title].
	Function is setTitle(String is title){ native:setTitle(title: title); }
	## Computes/returns next char (`Int`).
	Function of Int is nextChar(){ return native:nextChar(); }
	## Computes/returns mods (`Int`).
	Function of Int is mods(){ return native:mods(); }
	## Sets cursor using [kind].
	Function is setCursor(Int is kind){ native:setCursor(kind: kind); }
	## Sets a custom ARGB8888 cursor from [pixelsAddr] with size ([width], [height]) and hotspot ([hotX], [hotY]).
	Function is setCustomCursorRaw(Int is pixelsAddr, Int is width, Int is height, Int is hotX: 0, Int is hotY: 0){
		native:setCustomCursor(pixelsAddr: pixelsAddr, width: width, height: height, hotX: hotX, hotY: hotY);
	}
	## Sets a custom cursor from [canvas] with hotspot ([hotX], [hotY]).
	Function is setCustomCursor(SuitCanvas is canvas, Int is hotX: 0, Int is hotY: 0){
		native:setCustomCursor(
			pixelsAddr: canvas:pixelsAddr(), width: canvas:width, height: canvas:height, hotX: hotX, hotY: hotY
		);
	}
	## Hides the OS cursor for this window.
	Function is hideCursor(){ native:setCursorVisible(visible: false); }
	## Shows the OS cursor for this window (restoring default).
	Function is showCursor(){ native:setCursorVisible(visible: true); }
	## Shows or hides the OS cursor for this window.
	Function is setCursorVisible(Boolean is visible){ native:setCursorVisible(visible: visible); }
	## Sets min size using [minW], [minH].
	Function is setMinSize(Int is minW, Int is minH){ native:setMinSize(minW: minW, minH: minH); }
	## Sets app id using [appId].
	Function is setAppId(String is appId){ native:setAppId(appId: appId); }
	## Sets icon using [pixelsAddr], [width], [height].
	Function is setIcon(Int is pixelsAddr, Int is width, Int is height){ native:setIcon(pixelsAddr: pixelsAddr, width: width, height: height); }
	## Rasterizes [asset] at this window's DPI scale (minimum 32px) and applies it as the window icon.
	Function is setIconAsset(SvgAsset is asset){
		if { asset:isEmpty() } then { return; }
		local Float is ws: scaleFactor();
		local Int is iconPx: (32.0 * ws) as Int;
		if { iconPx < 32 } then { iconPx: 32; }
		local SvgBitmap is iconBmp: SvgRenderer:shared:rasterizeAsset(asset: asset, widthPx: iconPx, heightPx: iconPx);
		if { iconBmp:argbAddr != 0 } then {
			setIcon(pixelsAddr: iconBmp:argbAddr, width: iconBmp:width, height: iconBmp:height);
		}
	}
	## Sets clipboard using [text].
	Function is setClipboard(String is text){ native:setClipboard(text: text); }
	## Returns clipboard.
	Function of String is getClipboard(){ return native:getClipboard(); }
	## Sets intercept close using [enabled].
	Function is setInterceptClose(Boolean is enabled){ native:setInterceptClose(enabled: enabled); }
	## Performs consume close requested, returning `true` on success.
	Function of Boolean is consumeCloseRequested(){ return native:consumeCloseRequested(); }
	## Computes/returns screen width (`Int`).
	Function of Int is screenWidth(){ return native:screenWidth(); }
	## Computes/returns screen height (`Int`).
	Function of Int is screenHeight(){ return native:screenHeight(); }
	## Returns the monitor refresh rate in Hz (`0` if unavailable).
	Function of Int is screenRefreshRateHz(){ return native:screenRefreshRateHz(); }
	## Sets size using [width], [height].
	Function is setSize(Int is width, Int is height){ native:setSize(width: width, height: height); }
	## Executes center.
	Function is center(){ native:center(); }
	## Executes maximize.
	Function is maximize(){ native:maximize(); }

	## Begins an interactive window move on the current pointer press.
	Function is startMove(){ native:startMove(); }

	## Enables or removes native window border decorations.
	Function is setDecorated(Boolean is enabled){ native:setDecorated(enabled: enabled); }

	## Pins or unpins this window above normal desktop windows.
	Function is setAlwaysOnTop(Boolean is enabled){ native:setAlwaysOnTop(enabled: enabled); }

	## Sets window opacity [percent] (`10..100`).
	Function is setOpacity(Int is percent){ native:setOpacity(percent: percent); }

	## Returns `true` when the host OS provides an OS-level menu bar (e.g. macOS).
	held Function of Boolean is osMenuBarSupported(){ return Window:osMenuBarSupported(); }

	## Returns `true` when the host OS provides an OS-level menu bar (e.g. macOS).
	Function of Boolean is supportsOsMenuBar(){ return native:supportsOsMenuBar(); }

	## Performs menu begin ([appTitle]), returning `true` on success.
	Function of Boolean is menuBegin(String is appTitle: ''){ return native:menuBegin(appTitle: appTitle); }
	## Computes/returns menu add menu (`Int`) from [title].
	Function of Int is menuAddMenu(String is title){ return native:menuAddMenu(title: title); }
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
		return native:menuAddItem(
			parentMenuHandle: parentMenuHandle,
			itemUid: itemUid,
			label: label,
			kind: kind,
			checked: checked,
			enabled: enabled,
			iconPixelsAddr: iconPixelsAddr,
			iconW: iconW,
			iconH: iconH,
			hasSubmenu: hasSubmenu
		);
	}
	## Performs menu update item ([itemUid], [label], [checked], [enabled]), returning `true` on success.
	Function of Boolean is menuUpdateItem(Int is itemUid, String is label, Boolean is checked, Boolean is enabled){
		return native:menuUpdateItem(itemUid: itemUid, label: label, checked: checked, enabled: enabled);
	}
	## Performs menu commit, returning `true` on success.
	Function of Boolean is menuCommit(){ return native:menuCommit(); }
	## Computes/returns poll menu action (`Int`).
	Function of Int is pollMenuAction(){ return native:pollMenuAction(); }

	## Presents [canvas] pixels to the window surface.
	Function of Boolean is present(SuitCanvas is canvas){
		return native:present(pixelsAddr: canvas:pixelsAddr(), width: canvas:width, height: canvas:height);
	}
}
