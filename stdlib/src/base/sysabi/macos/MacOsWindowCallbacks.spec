#! Package base:sysabi:macos
#! Flat C-ABI callbacks registered with CoreGraphics and Objective-C runtime (`CGDataProvider`, `NSMenuItem`, `NSView` drag/drop).

Class is MacOsWindowCallbacks{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]]
	];

	## Shared flat callback state block (256 bytes):
	##   [0]   fnMsgSend
	##   [8]   selTag
	##   [16]  selWindow
	##   [24]  selDraggingPasteboard
	##   [32]  selPropertyListForType
	##   [40]  selCount
	##   [48]  selObjectAtIndex
	##   [56]  selUtf8String
	##   [64]  nsFilenamesPboardType
	##   [72]  menuQueuePtr (64 * 8 bytes)
	##   [80]  menuQHead
	##   [88]  menuQTail
	##   [96]  dropQueuePtr (64 * 16 bytes: [i*16]=nsWindow, [i*16+8]=cstrPtr)
	##   [104] dropQHead
	##   [112] dropQTail
	##   [120] selSendEvent
	##   [128] selInLiveResize
	##   [136] nsApp
	##   [144] fnSwapcontext
	##   [152] mainCtxPtr
	##   [160] evCtxPtr
	##   [168] pendingEv
	##   [176] inSendEvent
	##   [184] liveResizeWin
	##   [192] yieldedDuringResize
	held Int is stateBuf: MacOsWindowCallbacks:allocState();

	local held Function of Int is allocState(){
		local Int is p: Mem:alloc(bytes: 256);
		if { p == 0 } then { return 0; }
		Mem:set(dst: p, byteVal: 0, bytes: 256);
		local Int is mq: Mem:alloc(bytes: 512);
		if { mq != 0 } then { Mem:set(dst: mq, byteVal: 0, bytes: 512); }
		local Int is dq: Mem:alloc(bytes: 1024);
		if { dq != 0 } then { Mem:set(dst: dq, byteVal: 0, bytes: 1024); }
		Mem:storeI64(ptr: p, byteOffset: 72, val: mq);
		Mem:storeI64(ptr: p, byteOffset: 96, val: dq);
		return p;
	}

	## CGDataProviderReleaseDataCallback: frees pixel buffer allocated by `Mem:alloc`.
	held Function is freePixelsCb(Int is info, Int is data, Int is size){
		if { data != 0 } then {
			Mem:free(ptr: data);
		}
	}

	## NSDraggingDestination `draggingEntered:` -> `NSDragOperationCopy` (1).
	held Function of Int is dragEnteredCb(Int is selfObj, Int is cmdSel, Int is sender){
		return 1;
	}

	## NSDraggingDestination `draggingUpdated:` -> `NSDragOperationCopy` (1).
	held Function of Int is dragUpdatedCb(Int is selfObj, Int is cmdSel, Int is sender){
		return 1;
	}

	## NSDraggingDestination `performDragOperation:`: copies dropped file paths into the flat drop queue.
	held Function of Int is performDropCb(Int is selfObj, Int is cmdSel, Int is sender){
		local Int is st: MacOsWindowCallbacks:stateBuf;
		if { st == 0 || selfObj == 0 || sender == 0 } then { return 0; }
		local Int is ms: Mem:loadI64(ptr: st, byteOffset: 0);
		local Int is dq: Mem:loadI64(ptr: st, byteOffset: 96);
		if { ms == 0 || dq == 0 } then { return 0; }
		local Int is nswin: DynLib:callPtr(ms, selfObj as RawPtr, Mem:loadI64(ptr: st, byteOffset: 16) as RawPtr) as Int;
		local Int is pb: DynLib:callPtr(ms, sender as RawPtr, Mem:loadI64(ptr: st, byteOffset: 24) as RawPtr) as Int;
		if { nswin == 0 || pb == 0 } then { return 0; }
		local Int is ptype: Mem:loadI64(ptr: st, byteOffset: 64);
		if { ptype == 0 } then { return 0; }
		local Int is list: DynLib:callPtr(ms, pb as RawPtr, Mem:loadI64(ptr: st, byteOffset: 32) as RawPtr, ptype as RawPtr) as Int;
		if { list == 0 } then { return 0; }
		local Int is count: DynLib:callI64(ms, list as RawPtr, Mem:loadI64(ptr: st, byteOffset: 40) as RawPtr);
		local Int is selObjAt: Mem:loadI64(ptr: st, byteOffset: 48);
		local Int is selUtf8: Mem:loadI64(ptr: st, byteOffset: 56);
		local Int is i: 0;
		while { i < count } {
			local Int is item: DynLib:callPtr(ms, list as RawPtr, selObjAt as RawPtr, i) as Int;
			if { item != 0 } then {
				local Int is u8: DynLib:callPtr(ms, item as RawPtr, selUtf8 as RawPtr) as Int;
				if { u8 != 0 && Mem:loadByte(ptr: u8, byteOffset: 0) != 0 } then {
					local Int is slen: Mem:cstrLen(cstrAddr: u8);
					local Int is copy: Mem:alloc(bytes: slen + 1);
					if { copy != 0 } then {
						Mem:copy(dst: copy, src: u8, bytes: slen + 1);
						local Int is head: Mem:loadI64(ptr: st, byteOffset: 104);
						local Int is tail: Mem:loadI64(ptr: st, byteOffset: 112);
						local Int is next: (tail + 1) & 63;
						if { next != head } then {
							Mem:storeI64(ptr: dq, byteOffset: tail * 16, val: nswin);
							Mem:storeI64(ptr: dq, byteOffset: tail * 16 + 8, val: copy);
							Mem:storeI64(ptr: st, byteOffset: 112, val: next);
						} else {
							Mem:free(ptr: copy);
						}
					}
				}
			}
			i: i + 1;
		}
		return if({ count > 0 }, { 1 }, { 0 });
	}

	## NSMenuItem target action `onMenuItem:`: enqueues `[sender tag]` into the flat menu queue.
	held Function is menuActionCb(Int is selfObj, Int is cmdSel, Int is sender){
		local Int is st: MacOsWindowCallbacks:stateBuf;
		if { st == 0 || sender == 0 } then { return; }
		local Int is ms: Mem:loadI64(ptr: st, byteOffset: 0);
		local Int is selTag: Mem:loadI64(ptr: st, byteOffset: 8);
		local Int is mq: Mem:loadI64(ptr: st, byteOffset: 72);
		if { ms == 0 || selTag == 0 || mq == 0 } then { return; }
		local Int is tag: DynLib:callI64(ms, sender as RawPtr, selTag as RawPtr);
		if { tag == 0 } then { return; }
		local Int is head: Mem:loadI64(ptr: st, byteOffset: 80);
		local Int is tail: Mem:loadI64(ptr: st, byteOffset: 88);
		local Int is next: (tail + 1) & 63;
		if { next != head } then {
			Mem:storeI64(ptr: mq, byteOffset: tail * 8, val: tag);
			Mem:storeI64(ptr: st, byteOffset: 88, val: next);
		}
	}

	## Dedicated fiber entry point for `[NSApp sendEvent:]` so AppKit's modal live-resize
	## runloop can yield back to Spec's render loop on every frame.
	held Function is sendEventFiberProc(){
		while { true } {
			local Int is st: MacOsWindowCallbacks:stateBuf;
			if { st == 0 } then { return; }
			local Int is ev: Mem:loadI64(ptr: st, byteOffset: 168);
			if { ev != 0 } then {
				Mem:storeI64(ptr: st, byteOffset: 168, val: 0);
				Mem:storeI64(ptr: st, byteOffset: 176, val: 1);
				Mem:storeI64(ptr: st, byteOffset: 192, val: 0);
				local Int is ms: Mem:loadI64(ptr: st, byteOffset: 0);
				local Int is app: Mem:loadI64(ptr: st, byteOffset: 136);
				local Int is selSe: Mem:loadI64(ptr: st, byteOffset: 120);
				if { ms != 0 && app != 0 && selSe != 0 } then {
					DynLib:callVoid(ms, app as RawPtr, selSe as RawPtr, ev as RawPtr);
				}
				Mem:storeI64(ptr: st, byteOffset: 176, val: 0);
				Mem:storeI64(ptr: st, byteOffset: 192, val: 0);
			}
			local Int is fnSwap: Mem:loadI64(ptr: st, byteOffset: 144);
			local Int is evCtx: Mem:loadI64(ptr: st, byteOffset: 160);
			local Int is mainCtx: Mem:loadI64(ptr: st, byteOffset: 152);
			if { fnSwap == 0 || evCtx == 0 || mainCtx == 0 } then { return; }
			DynLib:callI32(fnSwap, evCtx as RawPtr, mainCtx as RawPtr);
		}
	}

	## CFRunLoopObserver callback (`kCFRunLoopBeforeWaiting`): yields to Spec during live window resize.
	held Function is runloopObserverCb(Int is observer, Int is activity, Int is info){
		local Int is st: MacOsWindowCallbacks:stateBuf;
		if { st == 0 || Mem:loadI64(ptr: st, byteOffset: 176) == 0 } then { return; }
		local Int is win: Mem:loadI64(ptr: st, byteOffset: 184);
		if { win == 0 } then { return; }
		local Int is ms: Mem:loadI64(ptr: st, byteOffset: 0);
		local Int is selLr: Mem:loadI64(ptr: st, byteOffset: 128);
		if { ms == 0 || selLr == 0 } then { return; }
		local Int is lr: DynLib:callI8(ms, win as RawPtr, selLr as RawPtr);
		if { lr != 0 } then {
			Mem:storeI64(ptr: st, byteOffset: 192, val: 1);
			local Int is fnSwap: Mem:loadI64(ptr: st, byteOffset: 144);
			local Int is evCtx: Mem:loadI64(ptr: st, byteOffset: 160);
			local Int is mainCtx: Mem:loadI64(ptr: st, byteOffset: 152);
			if { fnSwap != 0 && evCtx != 0 && mainCtx != 0 } then {
				DynLib:callI32(fnSwap, evCtx as RawPtr, mainCtx as RawPtr);
			}
		}
	}
}
