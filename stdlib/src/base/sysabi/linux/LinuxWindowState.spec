#! Package base:sysabi:linux
#! Flat native window state, ring buffers, DPI/scale math, SHM buffers, and Wayland helpers for [LinuxWindowAbi].

Class is LinuxWindowState{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'linux', [LinuxWaylandRuntime, LinuxWindowLayout]]
	];

	# SpecWaylandWindow flat 8-byte slot indices (128 slots = 1024 bytes):
	held Int is W_CONFIGURED: 0;
	held Int is W_SHOULD_CLOSE: 1;
	held Int is W_INTERCEPT_CLOSE: 2;
	held Int is W_CLOSE_REQUESTED: 3;
	held Int is W_USE_VULKAN: 4;
	held Int is W_USE_XDG: 5;
	held Int is W_HAS_COMP_SIZE: 6;
	held Int is W_REQ_W: 7;
	held Int is W_REQ_H: 8;
	held Int is W_WIDTH: 9;
	held Int is W_HEIGHT: 10;
	held Int is W_LOGICAL_W: 11;
	held Int is W_LOGICAL_H: 12;
	held Int is W_PENDING_W: 13;
	held Int is W_PENDING_H: 14;
	held Int is W_REQUESTED_W: 15;
	held Int is W_REQUESTED_H: 16;
	held Int is W_REQUESTED_GUARD: 17;
	held Int is W_OUTPUT_SCALE: 18;
	held Int is W_OUTPUT_PHYS_W_MM: 19;
	held Int is W_OUTPUT_MODE_W: 20;
	held Int is W_OUTPUT_MODE_H: 21;
	held Int is W_ACTIVE_OUTPUT: 22;
	held Int is W_OUTPUTS_PTR: 23;
	held Int is W_OUTPUTS_LEN: 24;
	held Int is W_OUTPUTS_CAP: 25;
	held Int is W_FRAC_SCALE_120: 26;
	held Int is W_SURF_PREF_SCALE: 27;
	held Int is W_FRAC_MGR: 28;
	held Int is W_FRAC_SCALE: 29;
	held Int is W_VIEWPORTER: 30;
	held Int is W_VIEWPORT: 31;
	held Int is W_DISPLAY: 32;
	held Int is W_REGISTRY: 33;
	held Int is W_COMPOSITOR: 34;
	held Int is W_SHM: 35;
	held Int is W_SURFACE: 36;
	held Int is W_XDG_WM_BASE: 37;
	held Int is W_XDG_SURFACE: 38;
	held Int is W_XDG_TOPLEVEL: 39;
	held Int is W_DECOR_MGR: 40;
	held Int is W_XDG_DECORATION: 41;
	held Int is W_ICON_MGR: 42;
	held Int is W_SEAT: 43;
	held Int is W_KEYBOARD: 44;
	held Int is W_POINTER: 45;
	held Int is W_TOUCH: 46;
	held Int is W_POINTER_GESTURES: 47;
	held Int is W_PINCH_GESTURE: 48;
	held Int is W_PTR_ON_SURF: 49;
	held Int is W_TOUCH_ON_SURF: 50;
	held Int is W_PINCH_ON_SURF: 51;
	held Int is W_PINCH_DX_REM_F64: 52;
	held Int is W_PINCH_DY_REM_F64: 53;
	held Int is W_EV_QUEUE: 54;
	held Int is W_EV_HEAD: 55;
	held Int is W_EV_TAIL: 56;
	held Int is W_EV_CAP: 57;
	held Int is W_PTR_X: 58;
	held Int is W_PTR_Y: 59;
	held Int is W_HAS_CLICK: 60;
	held Int is W_HAS_RCLICK: 61;
	held Int is W_PTR_DOWN: 62;
	held Int is W_CLICK_X: 63;
	held Int is W_CLICK_Y: 64;
	held Int is W_RCLICK_X: 65;
	held Int is W_RCLICK_Y: 66;
	held Int is W_SCROLL_X: 67;
	held Int is W_SCROLL_Y: 68;
	held Int is W_SEAT_VERSION: 69;
	held Int is W_AXIS_SOURCE: 70;
	held Int is W_AXIS_HAS_V0: 71;
	held Int is W_AXIS_HAS_V1: 72;
	held Int is W_AXIS_PEND_V0_F64: 73;
	held Int is W_AXIS_PEND_V1_F64: 74;
	held Int is W_AXIS_HAS_DISC0: 75;
	held Int is W_AXIS_HAS_DISC1: 76;
	held Int is W_AXIS_PEND_DISC0: 77;
	held Int is W_AXIS_PEND_DISC1: 78;
	held Int is W_AXIS_HAS_V120_0: 79;
	held Int is W_AXIS_HAS_V120_1: 80;
	held Int is W_AXIS_PEND_V120_0: 81;
	held Int is W_AXIS_PEND_V120_1: 82;
	held Int is W_SCROLL_REM_X_F64: 83;
	held Int is W_SCROLL_REM_Y_F64: 84;
	held Int is W_WHEEL_REM_120_0: 85;
	held Int is W_WHEEL_REM_120_1: 86;
	held Int is W_LAST_PTR_SERIAL: 87;
	held Int is W_LAST_INPUT_SERIAL: 88;
	held Int is W_DATA_MGR: 89;
	held Int is W_DATA_DEVICE: 90;
	held Int is W_DATA_SOURCE: 91;
	held Int is W_CURRENT_OFFER: 92;
	held Int is W_PENDING_OFFER: 93;
	held Int is W_DND_OFFER: 94;
	held Int is W_PEND_HAS_UTF8: 95;
	held Int is W_PEND_HAS_PLAIN: 96;
	held Int is W_PEND_HAS_URI: 97;
	held Int is W_OFFER_HAS_UTF8: 98;
	held Int is W_OFFER_HAS_PLAIN: 99;
	held Int is W_DND_HAS_URI: 100;
	held Int is W_DND_SERIAL: 101;
	held Int is W_DND_X: 102;
	held Int is W_DND_Y: 103;
	held Int is W_DROP_PATHS: 104;
	held Int is W_DROP_HEAD: 105;
	held Int is W_DROP_TAIL: 106;
	held Int is W_DROP_LAST: 107;
	held Int is W_CLIP_OUT: 108;
	held Int is W_CLIP_IN: 109;
	held Int is W_CURSOR_MGR: 110;
	held Int is W_CURSOR_DEV: 111;
	held Int is W_CUSTOM_CUR_SURF: 112;
	held Int is W_CUSTOM_CUR_BUF: 113;
	held Int is W_XKB_CTX: 114;
	held Int is W_XKB_KEYMAP: 115;
	held Int is W_XKB_STATE: 116;
	held Int is W_MODS: 117;
	held Int is W_CHAR_Q: 118;
	held Int is W_CHAR_LEN: 119;
	held Int is W_CHAR_CAP: 120;
	held Int is W_SHM_POOL: 121;
	held Int is W_BUFFER: 122;
	held Int is W_SHM_DATA: 123;
	held Int is W_SHM_SIZE: 124;
	held Int is W_SHM_FD: 125;
	held Int is W_KEY_Q: 126;
	held Int is W_KEY_LEN: 127;
	held Int is W_KEY_CAP: 128;
	held Int is W_DECOR: 129;
	held Int is W_FRAME: 130;
	held Int is W_OPACITY_INV: 131;
	held Int is W_TITLE: 132;
	held Int is W_OUTPUT_REFRESH_HZ: 133;
	held Int is WIN_BYTES: 1072;

	# SpecWaylandOutput flat 8-byte slots (8 slots = 64 bytes):
	held Int is O_WIN: 0;
	held Int is O_WL_OUTPUT: 1;
	held Int is O_NAME: 2;
	held Int is O_PHYS_W_MM: 3;
	held Int is O_MODE_W: 4;
	held Int is O_MODE_H: 5;
	held Int is O_SCALE: 6;
	held Int is O_REFRESH_MHZ: 7;
	held Int is OUT_BYTES: 64;

	# Window handle table (flat 32-byte header: [0]=ptr, [8]=cap):
	held Int is tableHdr: LinuxWindowState:allocTableHdr();

	local held Function of Int is allocTableHdr(){
		local Int is h: Mem:alloc(bytes: 16);
		if { h != 0 } then { Mem:set(dst: h, byteVal: 0, bytes: 16); }
		return h;
	}

	## Loads an 8-byte integer field at [slot] from native struct [w].
	held Function of Int is getI(Int is w, Int is slot){
		if { w == 0 } then { return 0; }
		return Mem:loadI64(ptr: w, byteOffset: slot * 8);
	}

	## Stores an 8-byte integer field at [slot] in native struct [w].
	held Function is setI(Int is w, Int is slot, Int is val){
		if { w != 0 } then { Mem:storeI64(ptr: w, byteOffset: slot * 8, val: val); }
	}

	## Sign-extends the low 32 bits of [v] to a signed 64-bit integer.
	held Function of Int is signExtend32(Int is v){
		local Int is u: v & 4294967295;
		return if({ u >= 2147483648 }, { u - 4294967296 }, { u });
	}

	## Allocates a handle (`1..N`) for window pointer [win].
	held Function of Int is allocSlot(Int is win){
		local Int is h: LinuxWindowState:tableHdr;
		if { h == 0 } then { return -1; }
		local Int is arr: Mem:loadI64(ptr: h, byteOffset: 0);
		local Int is cap: Mem:loadI64(ptr: h, byteOffset: 8);
		local Int is i: 0;
		while { i < cap } {
			if { Mem:loadI64(ptr: arr, byteOffset: i * 8) == 0 } then {
				Mem:storeI64(ptr: arr, byteOffset: i * 8, val: win);
				return i + 1;
			}
			i: i + 1;
		}
		local Int is newCap: if({ cap == 0 }, { 8 }, { cap * 2 });
		local Int is next: Mem:alloc(bytes: newCap * 8);
		if { next == 0 } then { return -1; }
		Mem:set(dst: next, byteVal: 0, bytes: newCap * 8);
		if { arr != 0 && cap > 0 } then {
			Mem:copy(dst: next, src: arr, bytes: cap * 8);
			Mem:free(ptr: arr);
		}
		Mem:storeI64(ptr: next, byteOffset: cap * 8, val: win);
		Mem:storeI64(ptr: h, byteOffset: 0, val: next);
		Mem:storeI64(ptr: h, byteOffset: 8, val: newCap);
		return cap + 1;
	}

	## Resolves window handle (`1..N`) to native window pointer, or `0`.
	held Function of Int is getWindow(Int is handle){
		if { handle <= 0 } then { return 0; }
		local Int is h: LinuxWindowState:tableHdr;
		if { h == 0 } then { return 0; }
		local Int is arr: Mem:loadI64(ptr: h, byteOffset: 0);
		local Int is cap: Mem:loadI64(ptr: h, byteOffset: 8);
		local Int is idx: handle - 1;
		if { arr == 0 || idx >= cap } then { return 0; }
		return Mem:loadI64(ptr: arr, byteOffset: idx * 8);
	}

	## Removes and returns the native window pointer at [handle], or `0`.
	held Function of Int is takeWindow(Int is handle){
		if { handle <= 0 } then { return 0; }
		local Int is h: LinuxWindowState:tableHdr;
		if { h == 0 } then { return 0; }
		local Int is arr: Mem:loadI64(ptr: h, byteOffset: 0);
		local Int is cap: Mem:loadI64(ptr: h, byteOffset: 8);
		local Int is idx: handle - 1;
		if { arr == 0 || idx >= cap } then { return 0; }
		local Int is w: Mem:loadI64(ptr: arr, byteOffset: idx * 8);
		Mem:storeI64(ptr: arr, byteOffset: idx * 8, val: 0);
		return w;
	}

	## Copies NUL-terminated [titleCstr] into [w]'s `W_TITLE` slot, freeing any prior value.
	held Function is storeTitle(Int is w, Int is titleCstr){
		if { w == 0 } then { return; }
		local Int is prev: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_TITLE);
		if { prev != 0 } then { Mem:free(ptr: prev); }
		if { titleCstr == 0 } then {
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_TITLE, val: 0);
			return;
		}
		local Int is len: Mem:cstrLen(cstrAddr: titleCstr);
		local Int is buf: Mem:alloc(bytes: len + 1);
		if { buf == 0 } then {
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_TITLE, val: 0);
			return;
		}
		if { len > 0 } then { Mem:copy(dst: buf, src: titleCstr, bytes: len); }
		Mem:storeByte(ptr: buf, byteOffset: len, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_TITLE, val: buf);
	}

	## Returns `wl_proxy_get_version(proxy)`.
	held Function of Int is proxyVersion(Int is proxy){
		local Int is fn: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_GET_VERSION);
		if { fn == 0 || proxy == 0 } then { return 1; }
		return DynLib:callU32(fn, proxy as RawPtr);
	}

	## Calls `wl_proxy_destroy(proxy)`.
	held Function is proxyDestroy(Int is proxy){
		local Int is fn: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_DESTROY);
		if { fn != 0 && proxy != 0 } then { DynLib:callVoid(fn, proxy as RawPtr); }
	}

	## Calls `wl_proxy_add_listener(proxy, listener, data)`.
	held Function is proxyAddListener(Int is proxy, Int is listener, Int is data){
		local Int is fn: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_ADD_LISTENER);
		if { fn != 0 && proxy != 0 && listener != 0 } then {
			DynLib:callI32(fn, proxy as RawPtr, listener as RawPtr, data as RawPtr);
		}
	}

	## Calls `wl_display_flush(display)`.
	held Function is displayFlush(Int is display){
		local Int is fn: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_FLUSH);
		if { fn != 0 && display != 0 } then { DynLib:callI32(fn, display as RawPtr); }
	}

	## Calls `wl_display_roundtrip(display)`.
	held Function of Int is displayRoundtrip(Int is display){
		local Int is fn: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_ROUNDTRIP);
		if { fn == 0 || display == 0 } then { return -1; }
		return DynLib:callI32(fn, display as RawPtr);
	}

	## Returns `true` if two NUL-terminated C strings are byte-identical.
	held Function of Boolean is cstrEq(Int is a, Int is b){
		if { a == 0 || b == 0 } then { return false; }
		local Int is i: 0;
		while { true } {
			local Int is ca: Mem:loadByte(ptr: a, byteOffset: i);
			local Int is cb: Mem:loadByte(ptr: b, byteOffset: i);
			if { ca != cb } then { return false; }
			if { ca == 0 } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Returns `true` if buffer [buf] of length [len] starts with NUL-terminated C string [prefix].
	held Function of Boolean is startsWithCstr(Int is buf, Int is len, Int is prefix){
		if { buf == 0 || prefix == 0 } then { return false; }
		local Int is i: 0;
		while { true } {
			local Int is p: Mem:loadByte(ptr: prefix, byteOffset: i);
			if { p == 0 } then { return true; }
			if { i >= len || Mem:loadByte(ptr: buf, byteOffset: i) != p } then { return false; }
			i: i + 1;
		}
		return false;
	}

	## Pushes a key code into window [w]'s key queue.
	held Function is pushKey(Int is w, Int is code){
		if { w == 0 || code <= 0 } then { return; }
		local Int is len: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_KEY_LEN);
		local Int is cap: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_KEY_CAP);
		local Int is q: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_KEY_Q);
		if { len >= cap } then {
			local Int is newCap: if({ cap == 0 }, { 16 }, { cap * 2 });
			local Int is next: Mem:alloc(bytes: newCap * 4);
			if { next == 0 } then { return; }
			if { q != 0 && len > 0 } then {
				Mem:copy(dst: next, src: q, bytes: len * 4);
				Mem:free(ptr: q);
			}
			q: next;
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_KEY_Q, val: q);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_KEY_CAP, val: newCap);
		}
		Mem:storeI32(ptr: q, byteOffset: len * 4, val: code);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_KEY_LEN, val: len + 1);
	}

	## Pushes a Unicode codepoint into window [w]'s character queue.
	held Function is pushChar(Int is w, Int is cp){
		if { w == 0 || cp <= 0 } then { return; }
		local Int is len: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CHAR_LEN);
		local Int is cap: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CHAR_CAP);
		local Int is q: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CHAR_Q);
		if { len >= cap } then {
			local Int is newCap: if({ cap == 0 }, { 16 }, { cap * 2 });
			local Int is next: Mem:alloc(bytes: newCap * 4);
			if { next == 0 } then { return; }
			if { q != 0 && len > 0 } then {
				Mem:copy(dst: next, src: q, bytes: len * 4);
				Mem:free(ptr: q);
			}
			q: next;
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CHAR_Q, val: q);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CHAR_CAP, val: newCap);
		}
		Mem:storeI32(ptr: q, byteOffset: len * 4, val: cp);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CHAR_LEN, val: len + 1);
	}

	## Pushes a 5x`i32` structured input event into window [w]'s ring buffer.
	held Function is pushEvent(Int is w, Int is kind, Int is a, Int is b, Int is c, Int is d){
		if { w == 0 } then { return; }
		local Int is q: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_QUEUE);
		local Int is cap: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_CAP);
		local Int is head: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_HEAD);
		local Int is tail: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_TAIL);
		if { q == 0 } then {
			cap: 64;
			q: Mem:alloc(bytes: cap * 20);
			if { q == 0 } then { return; }
			head: 0;
			tail: 0;
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_QUEUE, val: q);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_CAP, val: cap);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_HEAD, val: 0);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_TAIL, val: 0);
		}
		local Int is count: (tail - head + cap) % cap;
		if { count + 1 >= cap } then {
			local Int is newCap: cap * 2;
			local Int is next: Mem:alloc(bytes: newCap * 20);
			if { next == 0 } then { return; }
			local Int is i: 0;
			while { i < count } {
				local Int is srcIdx: (head + i) % cap;
				Mem:copy(dst: next + i * 20, src: q + srcIdx * 20, bytes: 20);
				i: i + 1;
			}
			Mem:free(ptr: q);
			q: next;
			cap: newCap;
			head: 0;
			tail: count;
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_QUEUE, val: q);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_CAP, val: cap);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_HEAD, val: 0);
		}
		local Int is off: tail * 20;
		Mem:storeI32(ptr: q, byteOffset: off, val: kind);
		Mem:storeI32(ptr: q, byteOffset: off + 4, val: a);
		Mem:storeI32(ptr: q, byteOffset: off + 8, val: b);
		Mem:storeI32(ptr: q, byteOffset: off + 12, val: c);
		Mem:storeI32(ptr: q, byteOffset: off + 16, val: d);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_TAIL, val: (tail + 1) % cap);
	}

	## Pushes a dropped file path C-string into window [w]'s 64-slot drop queue.
	held Function is dropQueuePush(Int is w, Int is pathCstr, Int is pathLen){
		if { w == 0 || pathCstr == 0 || pathLen <= 0 } then { return; }
		local Int is arr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_PATHS);
		if { arr == 0 } then {
			arr: Mem:alloc(bytes: 64 * 8);
			if { arr == 0 } then { return; }
			Mem:set(dst: arr, byteVal: 0, bytes: 64 * 8);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DROP_PATHS, val: arr);
		}
		local Int is head: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_HEAD);
		local Int is tail: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_TAIL);
		local Int is next: (tail + 1) & 63;
		if { next == head } then {
			local Int is oldP: Mem:loadI64(ptr: arr, byteOffset: head * 8);
			if { oldP != 0 } then { Mem:free(ptr: oldP); }
			Mem:storeI64(ptr: arr, byteOffset: head * 8, val: 0);
			head: (head + 1) & 63;
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DROP_HEAD, val: head);
		}
		local Int is copy: Mem:alloc(bytes: pathLen + 1);
		if { copy == 0 } then { return; }
		Mem:copy(dst: copy, src: pathCstr, bytes: pathLen);
		Mem:storeByte(ptr: copy, byteOffset: pathLen, val: 0);
		Mem:storeI64(ptr: arr, byteOffset: tail * 8, val: copy);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DROP_TAIL, val: next);
	}

	## Pops the next dropped file path C-string from window [w], or `0`.
	held Function of Int is dropQueuePop(Int is w){
		if { w == 0 } then { return 0; }
		local Int is arr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_PATHS);
		local Int is head: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_HEAD);
		local Int is tail: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_TAIL);
		if { arr == 0 || head == tail } then { return 0; }
		local Int is prevLast: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_LAST);
		if { prevLast != 0 } then { Mem:free(ptr: prevLast); }
		local Int is item: Mem:loadI64(ptr: arr, byteOffset: head * 8);
		Mem:storeI64(ptr: arr, byteOffset: head * 8, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DROP_HEAD, val: (head + 1) & 63);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DROP_LAST, val: item);
		return item;
	}

	## Frees all queued drop paths on window [w].
	held Function is dropQueueFree(Int is w){
		if { w == 0 } then { return; }
		local Int is arr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_PATHS);
		if { arr != 0 } then {
			local Int is head: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_HEAD);
			local Int is tail: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_TAIL);
			while { head != tail } {
				local Int is p: Mem:loadI64(ptr: arr, byteOffset: head * 8);
				if { p != 0 } then { Mem:free(ptr: p); }
				head: (head + 1) & 63;
			}
			Mem:free(ptr: arr);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DROP_PATHS, val: 0);
		}
		local Int is lastP: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DROP_LAST);
		if { lastP != 0 } then {
			Mem:free(ptr: lastP);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DROP_LAST, val: 0);
		}
	}

	local held Function of Int is hexVal(Int is c){
		if { c >= 48 && c <= 57 } then { return c - 48; }
		if { c >= 97 && c <= 102 } then { return 10 + (c - 97); }
		if { c >= 65 && c <= 70 } then { return 10 + (c - 65); }
		return -1;
	}

	local held Function is decodeAndPushUri(Int is w, Int is uri, Int is uriLen){
		local Int is dec: Mem:alloc(bytes: uriLen + 1);
		if { dec == 0 } then { return; }
		local Int is out: 0;
		local Int is k: 0;
		while { k < uriLen } {
			local Int is ch: Mem:loadByte(ptr: uri, byteOffset: k);
			local Boolean is decoded: false;
			if { ch == 37 && k + 2 < uriLen } then {
				local Int is h1: LinuxWindowState:hexVal(c: Mem:loadByte(ptr: uri, byteOffset: k + 1));
				local Int is h2: LinuxWindowState:hexVal(c: Mem:loadByte(ptr: uri, byteOffset: k + 2));
				if { h1 >= 0 && h2 >= 0 } then {
					Mem:storeByte(ptr: dec, byteOffset: out, val: (h1 << 4) | h2);
					out: out + 1;
					k: k + 3;
					decoded: true;
				}
			}
			if { !decoded } then {
				Mem:storeByte(ptr: dec, byteOffset: out, val: ch);
				out: out + 1;
				k: k + 1;
			}
		}
		Mem:storeByte(ptr: dec, byteOffset: out, val: 0);
		LinuxWindowState:dropQueuePush(w: w, pathCstr: dec, pathLen: out);
		Mem:free(ptr: dec);
		local Int is dx: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DND_X);
		local Int is dy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DND_Y);
		LinuxWindowState:pushEvent(w: w, kind: 13, a: dx, b: dy, c: 0, d: 0);
	}

	## Parses a `text/uri-list` buffer and enqueues decoded file paths + FileDrop events (kind 13).
	held Function is pushUriList(Int is w, Int is data, Int is len){
		if { w == 0 || data == 0 || len <= 0 } then { return; }
		local Int is i: 0;
		while { i < len } {
			local Int is start: i;
			while { i < len && Mem:loadByte(ptr: data, byteOffset: i) != 10 && Mem:loadByte(ptr: data, byteOffset: i) != 13 } {
				i: i + 1;
			}
			local Int is lineLen: i - start;
			while { i < len && (Mem:loadByte(ptr: data, byteOffset: i) == 10 || Mem:loadByte(ptr: data, byteOffset: i) == 13) } {
				i: i + 1;
			}
			if { lineLen > 0 && Mem:loadByte(ptr: data, byteOffset: start) != 35 } then {
				local Int is line: data + start;
				local Int is uri: 0;
				local Int is uriLen: 0;
				local Int is filePref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_FILE_PREFIX);
				local Int is locPref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_LOCALHOST_PREFIX);
				if { lineLen > 7 && LinuxWindowState:startsWithCstr(buf: line, len: lineLen, prefix: filePref) } then {
					uri: line + 7;
					uriLen: lineLen - 7;
					if { uriLen > 9 && LinuxWindowState:startsWithCstr(buf: uri, len: uriLen, prefix: locPref) } then {
						uri: uri + 9;
						uriLen: uriLen - 9;
					}
				} else if { Mem:loadByte(ptr: line, byteOffset: 0) == 47 } then {
					uri: line;
					uriLen: lineLen;
				}
				if { uri != 0 && uriLen > 0 } then {
					LinuxWindowState:decodeAndPushUri(w: w, uri: uri, uriLen: uriLen);
				}
			}
		}
	}

	## Returns effective scale in milli-units (e.g. `1000` = 1.0x, `1500` = 1.5x, `2000` = 2.0x).
	held Function of Int is effectiveScaleMilli(Int is w){
		if { w == 0 } then { return 1000; }
		local Int is fs120: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAC_SCALE_120);
		if { fs120 > 0 } then { return (fs120 * 1000 + 60) / 120; }
		local Int is sps: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURF_PREF_SCALE);
		if { sps > 0 } then { return sps * 1000; }
		local Int is os: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUT_SCALE);
		if { os > 1 } then { return os * 1000; }
		return 1000;
	}

	local held Function of Int is parseSimpleScaleMilli(Int is cstr){
		if { cstr == 0 } then { return 0; }
		local Int is i: 0;
		local Int is whole: 0;
		local Boolean is hasDigit: false;
		local Boolean is readingWhole: true;
		while { readingWhole } {
			local Int is ch: Mem:loadByte(ptr: cstr, byteOffset: i);
			if { ch >= 48 && ch <= 57 } then {
				whole: whole * 10 + (ch - 48);
				hasDigit: true;
				i: i + 1;
			} else {
				readingWhole: false;
			}
		}
		local Int is frac: 0;
		local Int is scale: 100;
		if { Mem:loadByte(ptr: cstr, byteOffset: i) == 46 } then {
			i: i + 1;
			local Boolean is readingFrac: true;
			while { readingFrac } {
				local Int is ch: Mem:loadByte(ptr: cstr, byteOffset: i);
				if { ch >= 48 && ch <= 57 } then {
					if { scale > 0 } then {
						frac: frac + (ch - 48) * scale;
						scale: scale / 10;
					}
					hasDigit: true;
					i: i + 1;
				} else {
					readingFrac: false;
				}
			}
		}
		return if({ hasDigit }, { whole * 1000 + frac }, { 0 });
	}

	## Computes effective display DPI for window [w].
	held Function of Int is effectiveDpi(Int is w){
		local Int is baseDpiMilli: 0;
		local Int is physMode: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FLAG_PHYSICAL_DPI);
		if { physMode != 0 && w != 0 } then {
			local Int is physW: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUT_PHYS_W_MM);
			local Int is modeW: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUT_MODE_W);
			if { physW > 0 && modeW > 0 } then {
				local Int is d: (modeW * 25400) / physW;
				if { d > 0 } then { baseDpiMilli: d; }
			}
		}
		if { baseDpiMilli <= 0 } then {
			local Int is sm: LinuxWindowState:effectiveScaleMilli(w: w);
			baseDpiMilli: if({ sm > 0 }, { 96 * sm }, { 96000 });
		}
		local Int is fGetenv: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_GETENV);
		if { fGetenv != 0 } then {
			local Int is env: DynLib:callPtr(fGetenv, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_ENV_SPEC_SCALE) as RawPtr) as Int;
			if { env == 0 || Mem:loadByte(ptr: env, byteOffset: 0) == 0 } then {
				env: DynLib:callPtr(fGetenv, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_ENV_GDK_SCALE) as RawPtr) as Int;
			}
			if { env == 0 || Mem:loadByte(ptr: env, byteOffset: 0) == 0 } then {
				env: DynLib:callPtr(fGetenv, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_ENV_QT_SCALE) as RawPtr) as Int;
			}
			if { env != 0 && Mem:loadByte(ptr: env, byteOffset: 0) != 0 } then {
				local Int is vm: LinuxWindowState:parseSimpleScaleMilli(cstr: env);
				if { vm > 250 && vm < 8000 } then { baseDpiMilli: (baseDpiMilli * vm) / 1000; }
			}
		}
		return (baseDpiMilli + 500) / 1000;
	}

	## Scales a Wayland 24.8 fixed-point coordinate [fixedVal] to physical pixels.
	held Function of Int is scaleFixed(Int is w, Int is fixedVal){
		local Int is sm: LinuxWindowState:effectiveScaleMilli(w: w);
		local Int is num: fixedVal * sm;
		return if({ num >= 0 }, { (num + 128000) / 256000 }, { (num - 128000) / 256000 });
	}

	## Computes initial logical size into `outBuf[0]` (width) and `outBuf[8]` (height).
	held Function is computeInitialLogicalSize(Int is w, Int is reqW, Int is reqH, Int is outBuf){
		local Int is sm: LinuxWindowState:effectiveScaleMilli(w: w);
		if { sm <= 0 } then { sm: 1000; }
		local Int is mw: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUT_MODE_W);
		local Int is mh: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUT_MODE_H);
		local Int is outLogW: if({ mw > 0 }, { (mw * 1000 + sm / 2) / sm }, { 1920 });
		local Int is outLogH: if({ mh > 0 }, { (mh * 1000 + sm / 2) / sm }, { 1080 });
		local Int is lw: if({ reqW < 0 }, { (outLogW * (0 - reqW)) / 1000 }, { reqW });
		local Int is lh: if({ reqH < 0 }, { (outLogH * (0 - reqH)) / 1000 }, { reqH });
		if { lw <= 0 } then { lw: 800; }
		if { lh <= 0 } then { lh: 600; }
		if { outLogW > 0 && lw > (outLogW * 95) / 100 } then { lw: (outLogW * 95) / 100; }
		if { outLogH > 0 && lh > (outLogH * 95) / 100 } then { lh: (outLogH * 95) / 100; }
		Mem:storeI64(ptr: outBuf, byteOffset: 0, val: lw);
		Mem:storeI64(ptr: outBuf, byteOffset: 8, val: lh);
	}

	## Synchronizes active output metrics onto window [w].
	held Function is syncActiveOutput(Int is w){
		if { w == 0 } then { return; }
		local Int is outs: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUTS_PTR);
		local Int is len: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUTS_LEN);
		local Int is active: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_ACTIVE_OUTPUT);
		local Int is chosen: 0;
		local Int is i: 0;
		if { active != 0 && outs != 0 } then {
			while { i < len && chosen == 0 } {
				local Int is o: Mem:loadI64(ptr: outs, byteOffset: i * 8);
				if { o != 0 && LinuxWindowState:getI(w: o, slot: LinuxWindowState:O_WL_OUTPUT) == active } then {
					chosen: o;
				}
				i: i + 1;
			}
		}
		if { chosen == 0 && outs != 0 } then {
			i: 0;
			while { i < len && chosen == 0 } {
				local Int is o: Mem:loadI64(ptr: outs, byteOffset: i * 8);
				if { o != 0 } then {
					local Int is mw: LinuxWindowState:getI(w: o, slot: LinuxWindowState:O_MODE_W);
					local Int is pw: LinuxWindowState:getI(w: o, slot: LinuxWindowState:O_PHYS_W_MM);
					if { mw > 0 || pw > 0 } then { chosen: o; }
				}
				i: i + 1;
			}
		}
		if { chosen != 0 } then {
			local Int is pw: LinuxWindowState:getI(w: chosen, slot: LinuxWindowState:O_PHYS_W_MM);
			local Int is mw: LinuxWindowState:getI(w: chosen, slot: LinuxWindowState:O_MODE_W);
			local Int is mh: LinuxWindowState:getI(w: chosen, slot: LinuxWindowState:O_MODE_H);
			local Int is sc: LinuxWindowState:getI(w: chosen, slot: LinuxWindowState:O_SCALE);
			local Int is rmhz: LinuxWindowState:getI(w: chosen, slot: LinuxWindowState:O_REFRESH_MHZ);
			if { pw > 0 } then { LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OUTPUT_PHYS_W_MM, val: pw); }
			if { mw > 0 } then { LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OUTPUT_MODE_W, val: mw); }
			if { mh > 0 } then { LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OUTPUT_MODE_H, val: mh); }
			if { rmhz > 0 } then { LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OUTPUT_REFRESH_HZ, val: (rmhz + 500) / 1000); }
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OUTPUT_SCALE, val: if({ sc > 0 }, { sc }, { 1 }));
		}
	}

	## Releases the Wayland SHM buffer, pool, mmap, and fd for window [w].
	held Function is releaseShm(Int is w){
		if { w == 0 } then { return; }
		local Int is buf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_BUFFER);
		if { buf != 0 } then {
			LinuxWindowState:proxyDestroy(proxy: buf);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_BUFFER, val: 0);
		}
		local Int is pool: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_POOL);
		if { pool != 0 } then {
			LinuxWindowState:proxyDestroy(proxy: pool);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_POOL, val: 0);
		}
		local Int is data: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_DATA);
		local Int is sz: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_SIZE);
		if { data != 0 && data != -1 && sz > 0 } then {
			local Int is fMunmap: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_MUNMAP);
			if { fMunmap != 0 } then { DynLib:callI32(fMunmap, data as RawPtr, sz); }
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_DATA, val: 0);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_SIZE, val: 0);
		}
		local Int is fd: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_FD);
		if { fd >= 0 } then {
			local Int is fClose: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_CLOSE);
			if { fClose != 0 } then { DynLib:callI32(fClose, fd); }
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_FD, val: -1);
		}
	}

	## Allocates a temporary unlinked SHM file of [size] bytes; returns fd or `-1`.
	held Function of Int is createShmFd(Int is size, Boolean is falloc){
		local Int is fMkstemp: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_MKSTEMP);
		local Int is fUnlink: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_UNLINK);
		local Int is fTrunc: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_FTRUNCATE);
		local Int is fClose: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_CLOSE);
		local Int is srcTmpl: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_SHM_TMPL);
		if { fMkstemp == 0 || fUnlink == 0 || fTrunc == 0 || fClose == 0 || srcTmpl == 0 } then { return -1; }
		local Int is tlen: Mem:cstrLen(cstrAddr: srcTmpl);
		local Int is tmpl: Mem:alloc(bytes: tlen + 1);
		if { tmpl == 0 } then { return -1; }
		Mem:copy(dst: tmpl, src: srcTmpl, bytes: tlen + 1);
		local Int is fd: DynLib:callI32(fMkstemp, tmpl as RawPtr);
		if { fd >= 0 } then { DynLib:callI32(fUnlink, tmpl as RawPtr); }
		Mem:free(ptr: tmpl);
		if { fd < 0 } then { return -1; }
		if { DynLib:callI32(fTrunc, fd, size) < 0 } then {
			DynLib:callI32(fClose, fd);
			return -1;
		}
		if { falloc } then {
			local Int is fFall: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_POSIX_FALLOCATE);
			if { fFall != 0 && DynLib:callI32(fFall, fd, 0, size) != 0 } then {
				DynLib:callI32(fClose, fd);
				return -1;
			}
		}
		return fd;
	}

	## Ensures window [w] has an ARGB8888 `wl_buffer` of [width]x[height] pixels.
	held Function of Boolean is ensureShmBuffer(Int is w, Int is width, Int is height){
		local Int is nw: if({ width <= 0 }, { 800 }, { width });
		local Int is nh: if({ height <= 0 }, { 600 }, { height });
		local Int is curBuf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_BUFFER);
		local Int is curW: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_WIDTH);
		local Int is curH: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_HEIGHT);
		if { curBuf != 0 && curW == nw && curH == nh } then { return true; }

		local Int is oldPool: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_POOL);
		local Int is oldData: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_DATA);
		local Int is oldSize: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_SIZE);
		local Int is oldFd: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_FD);

		local Int is stride: nw * 4;
		local Int is size: stride * nh;
		local Int is fd: LinuxWindowState:createShmFd(size: size, falloc: true);
		if { fd < 0 } then { return false; }

		local Int is fMmap: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_MMAP);
		local Int is fMunmap: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_MUNMAP);
		local Int is fClose: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_CLOSE);
		local Int is prot: LinuxWindowLayout:PROT_READ | LinuxWindowLayout:PROT_WRITE;
		local Int is ptr: DynLib:callPtr(fMmap, 0 as RawPtr, size, prot, LinuxWindowLayout:MAP_SHARED, fd, 0) as Int;
		if { ptr == 0 || ptr == -1 } then {
			DynLib:callI32(fClose, fd);
			return false;
		}

		local Int is fill: -15197148;
		local Boolean is hasOld: oldData != 0 && oldData != -1 && curW > 0 && curH > 0 && oldSize >= curH * curW * 4;
		if { hasOld } then {
			fill: Mem:loadS32(ptr: oldData, byteOffset: ((curH - 1) * curW + (curW - 1)) * 4);
		}
		local Int is totalPx: nw * nh;
		local Int is pi: 0;
		while { pi < totalPx } {
			Mem:storeI32(ptr: ptr, byteOffset: pi * 4, val: fill);
			pi: pi + 1;
		}
		if { hasOld } then {
			local Int is copyW: if({ curW < nw }, { curW }, { nw });
			local Int is copyH: if({ curH < nh }, { curH }, { nh });
			local Int is row: 0;
			while { row < copyH } {
				Mem:copy(dst: ptr + row * nw * 4, src: oldData + row * curW * 4, bytes: copyW * 4);
				row: row + 1;
			}
		}

		if { curBuf != 0 } then { LinuxWindowState:proxyDestroy(proxy: curBuf); }
		if { oldPool != 0 } then { LinuxWindowState:proxyDestroy(proxy: oldPool); }
		if { oldData != 0 && oldData != -1 && oldSize > 0 } then { DynLib:callI32(fMunmap, oldData as RawPtr, oldSize); }
		if { oldFd >= 0 } then { DynLib:callI32(fClose, oldFd); }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_BUFFER, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_POOL, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_DATA, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_SIZE, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_FD, val: -1);

		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is shm: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM);
		local Int is shmVer: LinuxWindowState:proxyVersion(proxy: shm);
		local Int is poolIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SHM_POOL);
		local Int is pool: DynLib:callVarI64(fMarshal, 5, shm as RawPtr, 0, poolIface as RawPtr, shmVer, 0, 0 as RawPtr, fd, size);
		if { pool == 0 } then {
			DynLib:callI32(fMunmap, ptr as RawPtr, size);
			DynLib:callI32(fClose, fd);
			return false;
		}
		local Int is poolVer: LinuxWindowState:proxyVersion(proxy: pool);
		local Int is bufIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_BUFFER);
		local Int is buf: DynLib:callVarI64(fMarshal, 5, pool as RawPtr, 0, bufIface as RawPtr, poolVer, 0, 0 as RawPtr, 0, nw, nh, stride, 0);
		if { buf == 0 } then {
			LinuxWindowState:proxyDestroy(proxy: pool);
			DynLib:callI32(fMunmap, ptr as RawPtr, size);
			DynLib:callI32(fClose, fd);
			return false;
		}
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_WIDTH, val: nw);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_HEIGHT, val: nh);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_FD, val: fd);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_DATA, val: ptr);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_SIZE, val: size);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_POOL, val: pool);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_BUFFER, val: buf);
		return true;
	}

	## Reconciles buffer scale, viewport destination, and SHM dimensions for window [w].
	held Function is syncBufferScaleAndSize(Int is w){
		if { w == 0 } then { return; }
		local Int is lw: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_LOGICAL_W);
		local Int is lh: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_LOGICAL_H);
		if { lw <= 0 } then { lw: 800; LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_LOGICAL_W, val: lw); }
		if { lh <= 0 } then { lh: 600; LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_LOGICAL_H, val: lh); }
		local Int is sm: LinuxWindowState:effectiveScaleMilli(w: w);
		local Int is pw: (lw * sm + 500) / 1000;
		local Int is ph: (lh * sm + 500) / 1000;
		if { pw <= 0 } then { pw: lw; }
		if { ph <= 0 } then { ph: lh; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is vp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_VIEWPORT);
		local Int is surf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURFACE);
		if { vp != 0 } then {
			DynLib:callVarI64(fMarshal, 5, vp as RawPtr, 2, 0 as RawPtr, 1, 0, lw, lh);
		} else if { surf != 0 } then {
			local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
			if { sv >= 3 } then {
				local Int is intScale: if({ sm >= 1500 && (sm % 1000) == 0 }, { sm / 1000 }, { 1 });
				DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 8, 0 as RawPtr, sv, 0, intScale);
				pw: if({ intScale > 1 }, { lw * intScale }, { lw });
				ph: if({ intScale > 1 }, { lh * intScale }, { lh });
			}
		}
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_VULKAN) == 0 } then {
			local Int is curBuf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_BUFFER);
			local Int is curW: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_WIDTH);
			local Int is curH: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_HEIGHT);
			if { curBuf == 0 || pw != curW || ph != curH } then {
				LinuxWindowState:ensureShmBuffer(w: w, width: pw, height: ph);
			}
		} else {
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_WIDTH, val: pw);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_HEIGHT, val: ph);
		}
	}

	## Attaches the current SHM buffer, damages, and commits the Wayland surface.
	held Function is surfacePresent(Int is w){
		local Int is surf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURFACE);
		local Int is buf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_BUFFER);
		if { surf == 0 || buf == 0 } then { return; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
		local Int is vp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_VIEWPORT);
		local Int is lw: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_LOGICAL_W);
		local Int is lh: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_LOGICAL_H);
		if { vp != 0 && lw > 0 && lh > 0 } then {
			DynLib:callVarI64(fMarshal, 5, vp as RawPtr, 2, 0 as RawPtr, 1, 0, lw, lh);
		}
		DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 1, 0 as RawPtr, sv, 0, buf as RawPtr, 0, 0);
		if { sv >= 4 } then {
			local Int is ww: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_WIDTH);
			local Int is wh: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_HEIGHT);
			DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 9, 0 as RawPtr, sv, 0, 0, 0, ww, wh);
		}
		DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 6, 0 as RawPtr, sv, 0);
	}
}
