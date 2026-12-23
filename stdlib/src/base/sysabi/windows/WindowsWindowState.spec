#! Package base:sysabi:windows
#! Flat native memory state table for pure-Spec Win32 windows (`MAX_WINDOWS = 32`).
#! Designed for zero-ARC, lock-free access inside the flat C-ABI `wndProc` callback.

Class is WindowsWindowState{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	held Int is MAX_WINDOWS: 32;
	held Int is EV_CAP: 256;
	held Int is KEY_CAP: 128;
	held Int is CHAR_CAP: 128;
	held Int is DROP_CAP: 16;
	held Int is DROP_PATH_BYTES: 1024;
	held Int is SLOT_BYTES: 256;

	# Per-window slot offsets (bytes):
	#   0: active (i32), 4: closed (i32), 8: interceptClose (i32), 12: closeRequested (i32)
	#  16: pointerDown (i32), 20: pointerOnSurface (i32), 24: hasClick (i32), 28: hasRightClick (i32)
	#  32: hwnd (i64), 40: hinst (i64), 48: curCursor (i64), 56: customCursor (i64)
	#  64: hiddenCursor (i64), 72: curIcon (i64)
	#  80: width (i32), 84: height (i32), 88: minW (i32), 92: minH (i32)
	#  96: dpi (i32), 100: pointerX (i32), 104: pointerY (i32), 108: clickX (i32)
	# 112: clickY (i32), 116: rightClickX (i32), 120: rightClickY (i32), 124: scrollX (i32)
	# 128: scrollY (i32), 132: wheelRemX (i32), 136: wheelRemY (i32), 140: mods (i32)
	# 144: highSurrogate (i32), 148: layered (i32)
	# 152: evQueuePtr (i64), 160: evHead (i32), 164: evTail (i32)
	# 168: keyQueuePtr (i64), 176: keyHead (i32), 180: keyTail (i32)
	# 184: charQueuePtr (i64), 192: charHead (i32), 196: charTail (i32)
	# 200: dropQueuePtr (i64), 208: dropHead (i32), 212: dropTail (i32)
	# 216: clipBufPtr (i64), 224: lastPixelsPtr (i64), 232: lastPixW (i32), 236: lastPixH (i32), 240: lastPixCap (i64)
	held Int is tableAddr: WindowsWindowState():allocTable();
	held Int is classRegistered: WindowsWindowState():allocFlag();
	held Int is dpiInitialized: WindowsWindowState():allocFlag();
	held Int is physicalDpiFlag: WindowsWindowState():allocFlag();
	# Fiber modal-loop state: 0: mainFiber (i64), 8: msgFiber (i64), 16: inModalLoop (i32), 20: modalTimeoutMs (i32), 24: inMsgFiber (i32)
	held Int is fiberState: WindowsWindowState():allocFiberState();

	Function of Int is allocTable(){
		local Int is bytes: 32 * 256;
		local Int is p: Mem:alloc(bytes: bytes);
		if { p != 0 } then { Mem:set(dst: p, byteVal: 0, bytes: bytes); }
		return p;
	}

	Function of Int is allocFlag(){
		local Int is p: Mem:alloc(bytes: 8);
		if { p != 0 } then { Mem:set(dst: p, byteVal: 0, bytes: 8); }
		return p;
	}

	Function of Int is allocFiberState(){
		local Int is p: Mem:alloc(bytes: 32);
		if { p != 0 } then { Mem:set(dst: p, byteVal: 0, bytes: 32); }
		return p;
	}

	held Function of Int is slotFor(Int is handle){
		local Int is tbl: WindowsWindowState:tableAddr;
		if { tbl == 0 || handle <= 0 || handle > WindowsWindowState:MAX_WINDOWS } then { return 0; }
		local Int is slot: tbl + ((handle - 1) * WindowsWindowState:SLOT_BYTES);
		if { Mem:loadS32(ptr: slot, byteOffset: 0) == 0 } then { return 0; }
		return slot;
	}

	held Function of Int is allocSlotHandle(){
		local Int is tbl: WindowsWindowState:tableAddr;
		if { tbl == 0 } then { return -1; }
		local Int is i: 0;
		while { i < WindowsWindowState:MAX_WINDOWS } {
			local Int is slot: tbl + (i * WindowsWindowState:SLOT_BYTES);
			if { Mem:loadS32(ptr: slot, byteOffset: 0) == 0 } then {
				Mem:set(dst: slot, byteVal: 0, bytes: WindowsWindowState:SLOT_BYTES);
				Mem:storeI32(ptr: slot, byteOffset: 0, val: 1);
				Mem:storeI32(ptr: slot, byteOffset: 96, val: 96);
				return i + 1;
			}
			i++;
		}
		return -1;
	}

	held Function is freeSlotBuffers(Int is slot){
		if { slot == 0 } then { return; }
		local Int is pEv: Mem:loadI64(ptr: slot, byteOffset: 152);
		local Int is pKey: Mem:loadI64(ptr: slot, byteOffset: 168);
		local Int is pChar: Mem:loadI64(ptr: slot, byteOffset: 184);
		local Int is pDrop: Mem:loadI64(ptr: slot, byteOffset: 200);
		local Int is pClip: Mem:loadI64(ptr: slot, byteOffset: 216);
		local Int is pPix: Mem:loadI64(ptr: slot, byteOffset: 224);
		if { pEv != 0 } then { Mem:free(ptr: pEv); }
		if { pKey != 0 } then { Mem:free(ptr: pKey); }
		if { pChar != 0 } then { Mem:free(ptr: pChar); }
		if { pDrop != 0 } then { Mem:free(ptr: pDrop); }
		if { pClip != 0 } then { Mem:free(ptr: pClip); }
		if { pPix != 0 } then { Mem:free(ptr: pPix); }
		Mem:set(dst: slot, byteVal: 0, bytes: WindowsWindowState:SLOT_BYTES);
	}

	held Function is pushEvent(Int is slot, Int is kind, Int is a, Int is b, Int is c, Int is d){
		if { slot == 0 } then { return; }
		local Int is q: Mem:loadI64(ptr: slot, byteOffset: 152);
		if { q == 0 } then {
			q: Mem:alloc(bytes: WindowsWindowState:EV_CAP * 20);
			if { q == 0 } then { return; }
			Mem:storeI64(ptr: slot, byteOffset: 152, val: q);
			Mem:storeI32(ptr: slot, byteOffset: 160, val: 0);
			Mem:storeI32(ptr: slot, byteOffset: 164, val: 0);
		}
		local Int is head: Mem:loadS32(ptr: slot, byteOffset: 160);
		local Int is tail: Mem:loadS32(ptr: slot, byteOffset: 164);
		local Int is nextTail: (tail + 1) % WindowsWindowState:EV_CAP;
		if { nextTail == head } then { return; }
		local Int is off: tail * 20;
		Mem:storeI32(ptr: q, byteOffset: off, val: kind);
		Mem:storeI32(ptr: q, byteOffset: off + 4, val: a);
		Mem:storeI32(ptr: q, byteOffset: off + 8, val: b);
		Mem:storeI32(ptr: q, byteOffset: off + 12, val: c);
		Mem:storeI32(ptr: q, byteOffset: off + 16, val: d);
		Mem:storeI32(ptr: slot, byteOffset: 164, val: nextTail);
	}

	held Function of Int is popEvent(Int is slot, Int is out5I32Ptr){
		if { slot == 0 || out5I32Ptr == 0 } then { return 0; }
		local Int is q: Mem:loadI64(ptr: slot, byteOffset: 152);
		if { q == 0 } then { return 0; }
		local Int is head: Mem:loadS32(ptr: slot, byteOffset: 160);
		local Int is tail: Mem:loadS32(ptr: slot, byteOffset: 164);
		if { head == tail } then { return 0; }
		Mem:copy(dst: out5I32Ptr, src: q + (head * 20), bytes: 20);
		Mem:storeI32(ptr: slot, byteOffset: 160, val: (head + 1) % WindowsWindowState:EV_CAP);
		return 1;
	}

	held Function is pushKey(Int is slot, Int is keyCode){
		if { slot == 0 || keyCode == 0 } then { return; }
		local Int is q: Mem:loadI64(ptr: slot, byteOffset: 168);
		if { q == 0 } then {
			q: Mem:alloc(bytes: WindowsWindowState:KEY_CAP * 4);
			if { q == 0 } then { return; }
			Mem:storeI64(ptr: slot, byteOffset: 168, val: q);
		}
		local Int is head: Mem:loadS32(ptr: slot, byteOffset: 176);
		local Int is tail: Mem:loadS32(ptr: slot, byteOffset: 180);
		local Int is nextTail: (tail + 1) % WindowsWindowState:KEY_CAP;
		if { nextTail == head } then { return; }
		Mem:storeI32(ptr: q, byteOffset: tail * 4, val: keyCode);
		Mem:storeI32(ptr: slot, byteOffset: 180, val: nextTail);
	}

	held Function of Int is popKey(Int is slot){
		if { slot == 0 } then { return 0; }
		local Int is q: Mem:loadI64(ptr: slot, byteOffset: 168);
		if { q == 0 } then { return 0; }
		local Int is head: Mem:loadS32(ptr: slot, byteOffset: 176);
		local Int is tail: Mem:loadS32(ptr: slot, byteOffset: 180);
		if { head == tail } then { return 0; }
		local Int is v: Mem:loadS32(ptr: q, byteOffset: head * 4);
		Mem:storeI32(ptr: slot, byteOffset: 176, val: (head + 1) % WindowsWindowState:KEY_CAP);
		return v;
	}

	held Function is pushChar(Int is slot, Int is cp){
		if { slot == 0 || cp == 0 } then { return; }
		local Int is q: Mem:loadI64(ptr: slot, byteOffset: 184);
		if { q == 0 } then {
			q: Mem:alloc(bytes: WindowsWindowState:CHAR_CAP * 4);
			if { q == 0 } then { return; }
			Mem:storeI64(ptr: slot, byteOffset: 184, val: q);
		}
		local Int is head: Mem:loadS32(ptr: slot, byteOffset: 192);
		local Int is tail: Mem:loadS32(ptr: slot, byteOffset: 196);
		local Int is nextTail: (tail + 1) % WindowsWindowState:CHAR_CAP;
		if { nextTail == head } then { return; }
		Mem:storeI32(ptr: q, byteOffset: tail * 4, val: cp);
		Mem:storeI32(ptr: slot, byteOffset: 196, val: nextTail);
	}

	held Function of Int is popChar(Int is slot){
		if { slot == 0 } then { return 0; }
		local Int is q: Mem:loadI64(ptr: slot, byteOffset: 184);
		if { q == 0 } then { return 0; }
		local Int is head: Mem:loadS32(ptr: slot, byteOffset: 192);
		local Int is tail: Mem:loadS32(ptr: slot, byteOffset: 196);
		if { head == tail } then { return 0; }
		local Int is v: Mem:loadS32(ptr: q, byteOffset: head * 4);
		Mem:storeI32(ptr: slot, byteOffset: 192, val: (head + 1) % WindowsWindowState:CHAR_CAP);
		return v;
	}

	held Function is pushDropPath(Int is slot, Int is utf8Cstr){
		if { slot == 0 || utf8Cstr == 0 } then { return; }
		local Int is q: Mem:loadI64(ptr: slot, byteOffset: 200);
		if { q == 0 } then {
			q: Mem:alloc(bytes: WindowsWindowState:DROP_CAP * WindowsWindowState:DROP_PATH_BYTES);
			if { q == 0 } then { return; }
			Mem:storeI64(ptr: slot, byteOffset: 200, val: q);
		}
		local Int is head: Mem:loadS32(ptr: slot, byteOffset: 208);
		local Int is tail: Mem:loadS32(ptr: slot, byteOffset: 212);
		local Int is nextTail: (tail + 1) % WindowsWindowState:DROP_CAP;
		if { nextTail == head } then { return; }
		local Int is dst: q + (tail * WindowsWindowState:DROP_PATH_BYTES);
		local Int is len: Mem:cstrLen(cstrAddr: utf8Cstr);
		if { len >= WindowsWindowState:DROP_PATH_BYTES } then { len: WindowsWindowState:DROP_PATH_BYTES - 1; }
		if { len > 0 } then { Mem:copy(dst: dst, src: utf8Cstr, bytes: len); }
		Mem:storeByte(ptr: dst, byteOffset: len, val: 0);
		Mem:storeI32(ptr: slot, byteOffset: 212, val: nextTail);
	}

	held Function of Int is popDropPath(Int is slot){
		if { slot == 0 } then { return 0; }
		local Int is q: Mem:loadI64(ptr: slot, byteOffset: 200);
		if { q == 0 } then { return 0; }
		local Int is head: Mem:loadS32(ptr: slot, byteOffset: 208);
		local Int is tail: Mem:loadS32(ptr: slot, byteOffset: 212);
		if { head == tail } then { return 0; }
		local Int is ptr: q + (head * WindowsWindowState:DROP_PATH_BYTES);
		Mem:storeI32(ptr: slot, byteOffset: 208, val: (head + 1) % WindowsWindowState:DROP_CAP);
		return ptr;
	}
}
