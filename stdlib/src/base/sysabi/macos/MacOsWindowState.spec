#! Package base:sysabi:macos
#! Per-window state, event/key/char ring buffers, and dropped-file queue for [MacOsWindowAbi].

Class is MacOsWindowState{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Mem()]
	];

	Int is nswindow: 0;
	Int is contentView: 0;
	Int is metalLayer: 0;
	Int is width: 0;
	Int is height: 0;
	Int is minW: 0;
	Int is minH: 0;
	Int is scaleMilli: 1000;
	Int is pointerX: 0;
	Int is pointerY: 0;
	Int is pointerDown: 0;
	Int is pointerOnSurface: 0;
	Int is scrollX: 0;
	Int is scrollY: 0;
	Float is scrollRemX: 0.0;
	Float is scrollRemY: 0.0;
	Int is mods: 0;
	Boolean is closed: false;
	Boolean is decorated: true;
	Boolean is useVulkan: false;

	Boolean is pinchActive: false;
	Float is pinchScale: 1.0;
	Boolean is touchCentroidValid: false;
	Int is touchCount: 0;
	Float is touchCx: 0.0;
	Float is touchCy: 0.0;
	Float is pinchDxRem: 0.0;
	Float is pinchDyRem: 0.0;
	Float is pinchPendingDx: 0.0;
	Float is pinchPendingDy: 0.0;

	Int is lastMouseDownEv: 0;
	Boolean is clickPending: false;
	Int is clickX: 0;
	Int is clickY: 0;
	Boolean is rclickPending: false;
	Int is rclickX: 0;
	Int is rclickY: 0;

	## Key ring buffer (64 x i32).
	Int is keyBuf: 0;
	Int is keyHead: 0;
	Int is keyTail: 0;

	## Char ring buffer (64 x i32).
	Int is charBuf: 0;
	Int is charHead: 0;
	Int is charTail: 0;

	## Event ring buffer (128 x 5 x i32 = 2560 bytes).
	Int is evBuf: 0;
	Int is evHead: 0;
	Int is evTail: 0;

	## Dropped file C-string queue + last popped pointer.
	Array of Int is dropPtrs: Array();
	Int is lastDroppedPtr: 0;
	Int is clipUtf8Ptr: 0;

	## Deferred main-thread AppKit mutations queued from worker threads.
	Boolean is hasPendingTitle: false;
	String is pendingTitle: '';
	Boolean is hasPendingMinSize: false;
	Int is pendingMinW: 0;
	Int is pendingMinH: 0;
	Boolean is hasPendingClose: false;

	Function is initQueues(){
		keyBuf: Mem:alloc(bytes: 256);
		charBuf: Mem:alloc(bytes: 256);
		evBuf: Mem:alloc(bytes: 2560);
	}

	Function is destroy(){
		disposeQueues();
	}

	Function is disposeQueues(){
		if { keyBuf != 0 } then { Mem:free(ptr: keyBuf); keyBuf: 0; }
		if { charBuf != 0 } then { Mem:free(ptr: charBuf); charBuf: 0; }
		if { evBuf != 0 } then { Mem:free(ptr: evBuf); evBuf: 0; }
		times dropPtrs:length() { (Int is i)
			local Int is dp: dropPtrs:get(index: i, default: 0);
			if { dp != 0 } then { Mem:free(ptr: dp); }
		}
		dropPtrs: Array();
		if { lastDroppedPtr != 0 } then { Mem:free(ptr: lastDroppedPtr); lastDroppedPtr: 0; }
		if { clipUtf8Ptr != 0 } then { Mem:free(ptr: clipUtf8Ptr); clipUtf8Ptr: 0; }
	}

	Function of Float is scale(){
		return if({ scaleMilli > 0 }, { (scaleMilli as Float) / 1000.0 }, { 1.0 });
	}

	Function is pushKey(Int is k){
		if { keyBuf == 0 } then { return; }
		local Int is next: (keyTail + 1) & 63;
		if { next != keyHead } then {
			Mem:storeI32(ptr: keyBuf, byteOffset: keyTail * 4, val: k);
			keyTail: next;
		}
	}

	Function of Int is popKey(){
		if { keyBuf == 0 || keyHead == keyTail } then { return 0; }
		local Int is k: Mem:loadS32(ptr: keyBuf, byteOffset: keyHead * 4);
		keyHead: (keyHead + 1) & 63;
		return k;
	}

	Function is pushChar(Int is ch){
		if { charBuf == 0 } then { return; }
		local Int is next: (charTail + 1) & 63;
		if { next != charHead } then {
			Mem:storeI32(ptr: charBuf, byteOffset: charTail * 4, val: ch);
			charTail: next;
		}
	}

	Function of Int is popChar(){
		if { charBuf == 0 || charHead == charTail } then { return 0; }
		local Int is ch: Mem:loadS32(ptr: charBuf, byteOffset: charHead * 4);
		charHead: (charHead + 1) & 63;
		return ch;
	}

	Function is pushEv(Int is etype, Int is a, Int is b, Int is c, Int is d){
		if { evBuf == 0 } then { return; }
		if { etype == 3 && evHead != evTail } then {
			local Int is idx: evTail;
			local Boolean is coalesced: false;
			local Boolean is scanDone: false;
			while { !scanDone && idx != evHead } {
				idx: (idx + 127) & 127;
				local Int is base: idx * 20;
				if { Mem:loadS32(ptr: evBuf, byteOffset: base) != 3 } then {
					scanDone: true;
				} else if { Mem:loadS32(ptr: evBuf, byteOffset: base + 4) == a && Mem:loadS32(ptr: evBuf, byteOffset: base + 12) == c } then {
					local Int is prevB: Mem:loadS32(ptr: evBuf, byteOffset: base + 8);
					Mem:storeI32(ptr: evBuf, byteOffset: base + 8, val: prevB + b);
					coalesced: true;
					scanDone: true;
				}
			}
			if { coalesced } then { return; }
		}
		local Int is next: (evTail + 1) & 127;
		if { next != evHead } then {
			local Int is off: evTail * 20;
			Mem:storeI32(ptr: evBuf, byteOffset: off, val: etype);
			Mem:storeI32(ptr: evBuf, byteOffset: off + 4, val: a);
			Mem:storeI32(ptr: evBuf, byteOffset: off + 8, val: b);
			Mem:storeI32(ptr: evBuf, byteOffset: off + 12, val: c);
			Mem:storeI32(ptr: evBuf, byteOffset: off + 16, val: d);
			evTail: next;
		}
	}

	Function of Int is popEv(Int is out5I32Ptr){
		if { evBuf == 0 || evHead == evTail || out5I32Ptr == 0 } then { return 0; }
		local Int is off: evHead * 20;
		Mem:storeI32(ptr: out5I32Ptr, byteOffset: 0, val: Mem:loadS32(ptr: evBuf, byteOffset: off));
		Mem:storeI32(ptr: out5I32Ptr, byteOffset: 4, val: Mem:loadS32(ptr: evBuf, byteOffset: off + 4));
		Mem:storeI32(ptr: out5I32Ptr, byteOffset: 8, val: Mem:loadS32(ptr: evBuf, byteOffset: off + 8));
		Mem:storeI32(ptr: out5I32Ptr, byteOffset: 12, val: Mem:loadS32(ptr: evBuf, byteOffset: off + 12));
		Mem:storeI32(ptr: out5I32Ptr, byteOffset: 16, val: Mem:loadS32(ptr: evBuf, byteOffset: off + 16));
		evHead: (evHead + 1) & 127;
		return 1;
	}

	Function is pushDroppedCstr(Int is cstrPtr){
		if { cstrPtr == 0 } then { return; }
		if { dropPtrs:length() >= 64 } then {
			local Int is old: dropPtrs:get(index: 0, default: 0);
			if { old != 0 } then { Mem:free(ptr: old); }
			dropPtrs:removeAt(index: 0);
		}
		dropPtrs:add(item: cstrPtr);
	}

	Function of Int is popDroppedCstr(){
		if { dropPtrs:length() == 0 } then { return 0; }
		if { lastDroppedPtr != 0 } then { Mem:free(ptr: lastDroppedPtr); }
		lastDroppedPtr: dropPtrs:get(index: 0, default: 0);
		dropPtrs:removeAt(index: 0);
		return lastDroppedPtr;
	}
}
