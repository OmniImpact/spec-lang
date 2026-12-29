#! Package base:sysabi:macos
#! Pure-Spec macOS implementation of [WindowAbi] via AppKit, QuartzCore, CoreGraphics, and Objective-C runtime (`DynLib`).

Class of WindowAbi is MacOsWindowAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', WindowAbi],
		['base', 'sysabi', 'macos', [MacOsLibSystem, MacOsObjc, MacOsWindowCallbacks, MacOsWindowMenu, MacOsWindowState]]
	];

	MacOsObjc is objc: ();
	MacOsWindowMenu is menu: ();
	Array of MacOsWindowState is windows: Array();
	SpinLock is pendingLock: ();
	Int is fnPthreadMainNp: 0;
	Boolean is cursorHidden: false;
	Boolean is hasPendingCursor: false;
	Int is pendingCursorKind: 0;
	Int is activeFiberEv: 0;

	local Function of Boolean is isMainThread(){
		if { fnPthreadMainNp == 0 } then {
			fnPthreadMainNp: MacOsLibSystem:shared:sym(name: 'pthread_main_np');
		}
		if { fnPthreadMainNp == 0 } then { return true; }
		return DynLib:callI32(fnPthreadMainNp) != 0;
	}

	local Function is flushPendingMainThreadOps(){
		local Boolean is doCursor: false;
		local Int is curKind: 0;
		pendingLock:lock();
		if { hasPendingCursor } then {
			doCursor: true;
			curKind: pendingCursorKind;
			hasPendingCursor: false;
		}
		pendingLock:unlock();
		if { doCursor } then { setCursor(handle: 0, kind: curKind); }
		local Int is i: 0;
		while { i < windows:length() } {
			local MacOsWindowState is w: windows:get(index: i);
			local Boolean is doTitle: false;
			local String is nextTitle: '';
			local Boolean is doMin: false;
			local Int is nextMinW: 0;
			local Int is nextMinH: 0;
			local Boolean is doClose: false;
			pendingLock:lock();
			if { w:hasPendingTitle } then {
				doTitle: true;
				nextTitle: w:pendingTitle;
				w:hasPendingTitle: false;
			}
			if { w:hasPendingMinSize } then {
				doMin: true;
				nextMinW: w:pendingMinW;
				nextMinH: w:pendingMinH;
				w:hasPendingMinSize: false;
			}
			if { w:hasPendingClose } then {
				doClose: true;
				w:hasPendingClose: false;
			}
			pendingLock:unlock();
			if { doTitle && w:nswindow != 0 && !w:closed } then {
				objc:m1Ptr(obj: w:nswindow, name: 'setTitle:', arg: objc:nsStr(s: nextTitle));
			}
			if { doMin && w:nswindow != 0 && !w:closed } then {
				setMinSize(handle: i + 1, minW: nextMinW, minH: nextMinH);
			}
			if { doClose } then {
				:close(handle: i + 1);
			}
			i: i + 1;
		}
	}

	local Function of Int is cstrOf(String is s){
		return MacOsLibSystem:shared:cstrOf(s: s);
	}

	local Function of Int is roundPx(Float is v){
		return Math:toInt(value: if({ v >= 0.0 }, { v + 0.5 }, { v - 0.5 }));
	}

	local Function of Int is findIdx(Int is handle){
		if { handle <= 0 || handle > windows:length() } then { return -1; }
		return handle - 1;
	}

	local Function of Int is findByNsWindowIdx(Int is nswin){
		if { nswin == 0 } then { return -1; }
		local Int is i: 0;
		while { i < windows:length() } {
			local MacOsWindowState is w: windows:get(index: i);
			if { !w:closed && w:nswindow == nswin } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	local Function of Boolean is cursorOverContent(MacOsWindowState is w){
		if { w:nswindow == 0 || w:contentView == 0 } then { return false; }
		local Int is evCls: objc:cls(name: 'NSEvent');
		local Int is winCls: objc:cls(name: 'NSWindow');
		if { evCls == 0 || winCls == 0 } then { return false; }
		local Int is ptBuf: Mem:alloc(bytes: 80);
		if { ptBuf == 0 } then { return false; }
		objc:m0PairF64(obj: evCls, name: 'mouseLocation', out16: ptBuf);
		local Int is topWnum: DynLib:callI64(
			objc:fnMsgSend, winCls as RawPtr,
			objc:sel(name: 'windowNumberAtPoint:belowWindowWithWindowNumber:') as RawPtr,
			DynLib:structVal(ptr: ptBuf, layout: 'f64,f64'), 0
		);
		local Int is myWnum: objc:m0I64(obj: w:nswindow, name: 'windowNumber');
		if { topWnum != myWnum } then {
			Mem:free(ptr: ptBuf);
			return false;
		}
		local Int is wfBuf: ptBuf + 16;
		local Int is crBuf: ptBuf + 48;
		objc:m0RectF64(obj: w:nswindow, name: 'frame', out32: wfBuf);
		DynLib:callStruct(
			objc:fnMsgSend, crBuf, 'f64,f64,f64,f64',
			w:nswindow as RawPtr, objc:sel(name: 'contentRectForFrameRect:') as RawPtr,
			DynLib:structVal(ptr: wfBuf, layout: 'f64,f64,f64,f64')
		);
		local Float is mx: Mem:loadF64(ptr: ptBuf, byteOffset: 0);
		local Float is my: Mem:loadF64(ptr: ptBuf, byteOffset: 8);
		local Float is cx: Mem:loadF64(ptr: crBuf, byteOffset: 0);
		local Float is cy: Mem:loadF64(ptr: crBuf, byteOffset: 8);
		local Float is cw: Mem:loadF64(ptr: crBuf, byteOffset: 16);
		local Float is ch: Mem:loadF64(ptr: crBuf, byteOffset: 24);
		Mem:free(ptr: ptBuf);
		return mx >= cx && mx < cx + cw && my >= cy && my < cy + ch;
	}

	local Function is syncMetrics(MacOsWindowState is w){
		if { w:nswindow == 0 || w:contentView == 0 } then { return; }
		local Float is sf: objc:m0F64(obj: w:nswindow, name: 'backingScaleFactor');
		if { sf <= 0.0 } then { sf: 1.0; }
		w:scaleMilli: roundPx(v: sf * 1000.0);
		local Int is crBuf: Mem:alloc(bytes: 32);
		if { crBuf != 0 } then {
			objc:m0RectF64(obj: w:contentView, name: 'bounds', out32: crBuf);
			local Float is bw: Mem:loadF64(ptr: crBuf, byteOffset: 16);
			local Float is bh: Mem:loadF64(ptr: crBuf, byteOffset: 24);
			Mem:free(ptr: crBuf);
			if { bw > 0.0 && bh > 0.0 } then {
				local Int is pw: roundPx(v: bw * sf);
				local Int is ph: roundPx(v: bh * sf);
				if { pw > 0 && ph > 0 } then {
					w:width: pw;
					w:height: ph;
				}
			}
		}
		local Int is layer: if({ w:useVulkan }, { w:metalLayer }, { objc:m0(obj: w:contentView, name: 'layer') });
		if { layer != 0 } then {
			objc:m1F64Void(obj: layer, name: 'setContentsScale:', arg: sf);
			if { objc:gravityTopLeft != 0 } then {
				objc:m1Ptr(obj: layer, name: 'setContentsGravity:', arg: objc:gravityTopLeft);
			}
			objc:m1Bool(obj: layer, name: 'setMasksToBounds:', arg: 1);
			if { w:useVulkan && w:width > 0 && w:height > 0 } then {
				objc:m1SizeVoid(obj: layer, name: 'setDrawableSize:', w: w:width as Float, h: w:height as Float);
			}
		}
	}

	local Function of Int is createDropView(Int is frameBuf){
		local Int is dropCls: objc:cls(name: 'SpecMacDropView');
		if { dropCls == 0 && objc:fnAllocClassPair != 0 && objc:fnAddMethod != 0 && objc:fnRegClassPair != 0 } then {
			local Int is nsviewCls: objc:cls(name: 'NSView');
			if { nsviewCls != 0 } then {
				dropCls: DynLib:callPtr(
					objc:fnAllocClassPair, nsviewCls as RawPtr, cstrOf(s: 'SpecMacDropView') as RawPtr, 0
				) as Int;
				if { dropCls != 0 } then {
					local RawPtr is dragEnt: MacOsWindowCallbacks:dragEnteredCb;
					local RawPtr is dragUpd: MacOsWindowCallbacks:dragUpdatedCb;
					local RawPtr is dragPerf: MacOsWindowCallbacks:performDropCb;
					DynLib:callI8(
						objc:fnAddMethod, dropCls as RawPtr, objc:sel(name: 'draggingEntered:') as RawPtr,
						dragEnt, cstrOf(s: 'Q@:@') as RawPtr
					);
					DynLib:callI8(
						objc:fnAddMethod, dropCls as RawPtr, objc:sel(name: 'draggingUpdated:') as RawPtr,
						dragUpd, cstrOf(s: 'Q@:@') as RawPtr
					);
					DynLib:callI8(
						objc:fnAddMethod, dropCls as RawPtr, objc:sel(name: 'performDragOperation:') as RawPtr,
						dragPerf, cstrOf(s: 'c@:@') as RawPtr
					);
					DynLib:callVoid(objc:fnRegClassPair, dropCls as RawPtr);
				}
			}
		}
		if { dropCls == 0 } then { return 0; }
		local Int is view: objc:m0(obj: dropCls, name: 'alloc');
		view: DynLib:callPtr(
			objc:fnMsgSend, view as RawPtr, objc:sel(name: 'initWithFrame:') as RawPtr,
			DynLib:structVal(ptr: frameBuf, layout: 'f64,f64,f64,f64')
		) as Int;
		if { view != 0 && objc:filenamesPboardType != 0 } then {
			local Int is arr: objc:m1Ptr(obj: objc:cls(name: 'NSArray'), name: 'arrayWithObject:', arg: objc:filenamesPboardType);
			if { arr != 0 } then { objc:m1Ptr(obj: view, name: 'registerForDraggedTypes:', arg: arr); }
		}
		return view;
	}

	local Function is drainDropQueue(){
		local Int is st: MacOsWindowCallbacks:stateBuf;
		if { st == 0 } then { return; }
		local Int is dq: Mem:loadI64(ptr: st, byteOffset: 96);
		if { dq == 0 } then { return; }
		local Int is head: Mem:loadI64(ptr: st, byteOffset: 104);
		local Int is tail: Mem:loadI64(ptr: st, byteOffset: 112);
		while { head != tail } {
			local Int is nswin: Mem:loadI64(ptr: dq, byteOffset: head * 16);
			local Int is cstr: Mem:loadI64(ptr: dq, byteOffset: head * 16 + 8);
			head: (head + 1) & 63;
			Mem:storeI64(ptr: st, byteOffset: 104, val: head);
			local Int is mIdx: findByNsWindowIdx(nswin: nswin);
			if { mIdx >= 0 } then {
				local MacOsWindowState is mw: windows:get(index: mIdx);
				mw:pushDroppedCstr(cstrPtr: cstr);
				mw:pushEv(etype: 13, a: mw:pointerX, b: mw:pointerY, c: 0, d: 0);
			} else if { cstr != 0 } then {
				Mem:free(ptr: cstr);
			}
		}
	}

	replace Function of Int is openEx(Int is titleCstr, Int is width, Int is height, Int is decorated, Int is useVulkan){
		if { !objc:ensureInit() } then { return -1; }
		local Int is wpx: if({ width > 0 }, { width }, { 800 });
		local Int is hpx: if({ height > 0 }, { height }, { 600 });
		local Int is frameBuf: Mem:alloc(bytes: 32);
		if { frameBuf == 0 } then { return -1; }
		Mem:storeF64(ptr: frameBuf, byteOffset: 0, val: 100.0);
		Mem:storeF64(ptr: frameBuf, byteOffset: 8, val: 100.0);
		Mem:storeF64(ptr: frameBuf, byteOffset: 16, val: wpx as Float);
		Mem:storeF64(ptr: frameBuf, byteOffset: 24, val: hpx as Float);

		local Int is style: if({ decorated != 0 }, { 15 }, { 0 });
		local Int is win: objc:m0(obj: objc:cls(name: 'NSWindow'), name: 'alloc');
		win: DynLib:callPtr(
			objc:fnMsgSend, win as RawPtr,
			objc:sel(name: 'initWithContentRect:styleMask:backing:defer:') as RawPtr,
			DynLib:structVal(ptr: frameBuf, layout: 'f64,f64,f64,f64'), style, 2, 0
		) as Int;
		if { win == 0 } then {
			Mem:free(ptr: frameBuf);
			return -1;
		}
		objc:m1Bool(obj: win, name: 'setReleasedWhenClosed:', arg: 0);
		objc:m1Bool(obj: win, name: 'setAcceptsMouseMovedEvents:', arg: 1);
		if { decorated == 0 } then {
			objc:m1Bool(obj: win, name: 'setOpaque:', arg: 0);
			local Int is clsColor: objc:cls(name: 'NSColor');
			if { clsColor != 0 } then {
				local Int is clearCol: objc:m0(obj: clsColor, name: 'clearColor');
				if { clearCol != 0 } then { objc:m1Ptr(obj: win, name: 'setBackgroundColor:', arg: clearCol); }
			}
			objc:m1Bool(obj: win, name: 'setHasShadow:', arg: 0);
			objc:m1Bool(obj: win, name: 'setMovableByWindowBackground:', arg: 1);
		}
		if { titleCstr != 0 && Mem:loadByte(ptr: titleCstr, byteOffset: 0) != 0 } then {
			objc:m1Ptr(obj: win, name: 'setTitle:', arg: objc:nsStrFromCstr(cstr: titleCstr));
		}

		local Int is cv: createDropView(frameBuf: frameBuf);
		Mem:free(ptr: frameBuf);
		if { cv != 0 } then {
			objc:m1Ptr(obj: win, name: 'setContentView:', arg: cv);
			objc:m0(obj: cv, name: 'release');
		} else {
			cv: objc:m0(obj: win, name: 'contentView');
		}
		objc:m1Bool(obj: cv, name: 'setWantsLayer:', arg: 1);
		objc:m1Bool(obj: cv, name: 'setAcceptsTouchEvents:', arg: 1);
		objc:m1Bool(obj: cv, name: 'setWantsRestingTouches:', arg: 0);
		local Int is layer: 0;
		if { useVulkan != 0 } then {
			local Int is clsMetal: objc:cls(name: 'CAMetalLayer');
			if { clsMetal != 0 } then {
				layer: objc:m0(obj: clsMetal, name: 'layer');
				objc:m1Ptr(obj: cv, name: 'setLayer:', arg: layer);
			}
		} else {
			layer: objc:m0(obj: cv, name: 'layer');
		}

		objc:m1Ptr(obj: win, name: 'makeKeyAndOrderFront:', arg: 0);
		objc:m1Bool(obj: objc:nsApp, name: 'activateIgnoringOtherApps:', arg: 1);

		local MacOsWindowState is sw: ();
		sw:initQueues();
		sw:nswindow: win;
		sw:contentView: cv;
		sw:metalLayer: layer;
		sw:width: wpx;
		sw:height: hpx;
		sw:decorated: decorated != 0;
		sw:useVulkan: useVulkan != 0;
		sw:scaleMilli: 1000;
		syncMetrics(w: sw);
		windows:add(item: sw);
		return windows:length();
	}

	replace Function of Int is displayHandle(Int is handle){
		return 0;
	}

	replace Function of Int is surfaceHandle(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):metalLayer; }
		return 0;
	}

	replace Function of Int is dpi(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then {
			local MacOsWindowState is w: windows:get(index: idx);
			if { w:scaleMilli > 0 } then {
				return (w:scaleMilli * 96 + 500) / 1000;
			}
		}
		return 96;
	}

	replace Function is setPhysicalDpi(Int is enabled){
	}

	local Function of Int is translateMods(Int is flags){
		local Int is m: 0;
		if { (flags & (1 << 17)) != 0 } then { m: m | 1; }
		if { (flags & (1 << 18)) != 0 } then { m: m | 2; }
		if { (flags & (1 << 19)) != 0 } then { m: m | 4; }
		if { (flags & (1 << 20)) != 0 } then { m: m | 8; }
		return m;
	}

	local Function of Int is translateKeycode(Int is kc, Int is ev){
		if { kc == 36 || kc == 76 } then { return 13; }
		if { kc == 48 } then { return 9; }
		if { kc == 51 } then { return 8; }
		if { kc == 53 } then { return 27; }
		if { kc == 117 } then { return 127; }
		if { kc == 126 } then { return 1001; }
		if { kc == 125 } then { return 1002; }
		if { kc == 123 } then { return 1003; }
		if { kc == 124 } then { return 1004; }
		if { kc == 115 } then { return 1005; }
		if { kc == 119 } then { return 1006; }
		if { kc == 116 } then { return 1007; }
		if { kc == 121 } then { return 1008; }
		if { ev != 0 } then {
			local Int is chars: objc:m0(obj: ev, name: 'charactersIgnoringModifiers');
			local Int is u8: if({ chars != 0 }, { objc:m0(obj: chars, name: 'UTF8String') }, { 0 });
			if { u8 != 0 } then {
				local Int is c: Mem:loadByte(ptr: u8, byteOffset: 0);
				if { c >= 65 && c <= 90 } then { c: c + 32; }
				if { c >= 32 && c < 127 } then { return c; }
			}
		}
		return 0;
	}

	local Function is updateTouchCentroid(MacOsWindowState is target, Int is ev, Float is sf){
		local Int is touches: DynLib:callPtr(
			objc:fnMsgSend, ev as RawPtr, objc:sel(name: 'touchesMatchingPhase:inView:') as RawPtr, 7, 0 as RawPtr
		) as Int;
		if { touches == 0 } then {
			target:touchCentroidValid: false;
			target:touchCount: 0;
			return;
		}
		local Int is count: objc:m0I64(obj: touches, name: 'count');
		if { count < 2 } then {
			target:touchCentroidValid: false;
			target:touchCount: 0;
			return;
		}
		local Int is arr: objc:m0(obj: touches, name: 'allObjects');
		if { arr == 0 } then {
			target:touchCentroidValid: false;
			target:touchCount: 0;
			return;
		}
		local Int is pairBuf: Mem:alloc(bytes: 32);
		if { pairBuf == 0 } then { return; }
		local Float is sumX: 0.0;
		local Float is sumY: 0.0;
		local Int is validCount: 0;
		local Int is i: 0;
		while { i < count } {
			local Int is touch: objc:m1I64(obj: arr, name: 'objectAtIndex:', arg: i);
			if { touch != 0 } then {
				objc:m0PairF64(obj: touch, name: 'normalizedPosition', out16: pairBuf);
				objc:m0PairF64(obj: touch, name: 'deviceSize', out16: pairBuf + 16);
				local Float is dw: Mem:loadF64(ptr: pairBuf, byteOffset: 16);
				local Float is dh: Mem:loadF64(ptr: pairBuf, byteOffset: 24);
				if { dw > 0.0 && dh > 0.0 } then {
					sumX: sumX + Mem:loadF64(ptr: pairBuf, byteOffset: 0) * dw;
					sumY: sumY + (1.0 - Mem:loadF64(ptr: pairBuf, byteOffset: 8)) * dh;
					validCount: validCount + 1;
				}
			}
			i: i + 1;
		}
		Mem:free(ptr: pairBuf);
		if { validCount < 2 } then {
			target:touchCentroidValid: false;
			target:touchCount: 0;
			return;
		}
		local Float is cx: sumX / (validCount as Float);
		local Float is cy: sumY / (validCount as Float);
		if { target:touchCentroidValid && target:touchCount == validCount } then {
			target:pinchPendingDx: target:pinchPendingDx + (cx - target:touchCx) * sf * 2.5;
			target:pinchPendingDy: target:pinchPendingDy + (cy - target:touchCy) * sf * 2.5;
		}
		target:touchCx: cx;
		target:touchCy: cy;
		target:touchCount: validCount;
		target:touchCentroidValid: true;
	}

	local Function is handleMouseEvent(MacOsWindowState is target, Int is ev, Int is etype, Int is evWin, Float is sf){
		local Int is ptBuf: Mem:alloc(bytes: 16);
		if { ptBuf == 0 } then { return; }
		objc:m0PairF64(obj: ev, name: 'locationInWindow', out16: ptBuf);
		local Int is px: roundPx(v: Mem:loadF64(ptr: ptBuf, byteOffset: 0) * sf);
		local Int is py: target:height - roundPx(v: Mem:loadF64(ptr: ptBuf, byteOffset: 8) * sf);
		Mem:free(ptr: ptBuf);
		local Boolean is ownWin: evWin == target:nswindow;
		local Boolean is inBounds: ownWin && px >= 0 && px < target:width && py >= 0 && py < target:height;
		if { etype == 5 } then {
			if { inBounds && cursorOverContent(w: target) } then {
				target:pointerX: px;
				target:pointerY: py;
				if { target:pointerOnSurface == 0 } then {
					target:pointerOnSurface: 1;
					target:pushEv(etype: 10, a: 1, b: px, c: py, d: 0);
				}
				target:pushEv(etype: 1, a: px, b: py, c: 0, d: 0);
			} else if { target:pointerOnSurface != 0 } then {
				target:pointerOnSurface: 0;
				target:pushEv(etype: 10, a: 0, b: -1, c: -1, d: 0);
				target:pushEv(etype: 1, a: -1, b: -1, c: 0, d: 0);
			}
		} else if { etype == 1 || etype == 3 || etype == 25 } then {
			if { inBounds } then {
				target:pointerX: px;
				target:pointerY: py;
				if { target:pointerOnSurface == 0 } then {
					target:pointerOnSurface: 1;
					target:pushEv(etype: 10, a: 1, b: px, c: py, d: 0);
				}
				if { etype == 1 } then {
					target:pointerDown: 1;
					if { target:lastMouseDownEv != 0 } then { objc:m0(obj: target:lastMouseDownEv, name: 'release'); }
					target:lastMouseDownEv: objc:m0(obj: ev, name: 'retain');
					target:clickPending: true;
					target:clickX: px;
					target:clickY: py;
					target:pushEv(etype: 2, a: 272, b: 1, c: px, d: py);
				} else if { etype == 3 } then {
					target:rclickPending: true;
					target:rclickX: px;
					target:rclickY: py;
					target:pushEv(etype: 2, a: 273, b: 1, c: px, d: py);
				} else {
					target:pushEv(etype: 2, a: 274, b: 1, c: px, d: py);
				}
			}
		} else if { ownWin || target:pointerDown != 0 } then {
			target:pointerX: px;
			target:pointerY: py;
			if { etype == 2 } then {
				target:pointerDown: 0;
				target:pushEv(etype: 2, a: 272, b: 0, c: px, d: py);
			} else if { etype == 4 } then {
				target:pushEv(etype: 2, a: 273, b: 0, c: px, d: py);
			} else if { etype == 26 } then {
				target:pushEv(etype: 2, a: 274, b: 0, c: px, d: py);
			} else {
				target:pushEv(etype: 1, a: px, b: py, c: 0, d: 0);
			}
		}
	}

	local Function is handleKeyDown(MacOsWindowState is target, Int is ev){
		local Int is kc: objc:m0I64(obj: ev, name: 'keyCode') & 65535;
		local Int is tk: translateKeycode(kc: kc, ev: ev);
		if { tk != 0 } then {
			target:pushKey(k: tk);
			target:pushEv(etype: 4, a: tk, b: 1, c: target:mods, d: 0);
		}
		if { (target:mods & 10) == 0 && tk < 1000 } then {
			local Int is chars: objc:m0(obj: ev, name: 'characters');
			local Int is u8: if({ chars != 0 }, { objc:m0(obj: chars, name: 'UTF8String') }, { 0 });
			if { u8 != 0 } then {
				local Int is b0: Mem:loadByte(ptr: u8, byteOffset: 0);
				if { b0 >= 32 && b0 != 127 } then {
					local Int is cp: b0;
					local Int is b1: Mem:loadByte(ptr: u8, byteOffset: 1);
					if { (cp & 224) == 192 && b1 != 0 } then {
						cp: ((cp & 31) << 6) | (b1 & 63);
					} else if { (cp & 240) == 224 && b1 != 0 } then {
						local Int is b2: Mem:loadByte(ptr: u8, byteOffset: 2);
						if { b2 != 0 } then { cp: ((cp & 15) << 12) | ((b1 & 63) << 6) | (b2 & 63); }
					} else if { (cp & 248) == 240 && b1 != 0 } then {
						local Int is b2: Mem:loadByte(ptr: u8, byteOffset: 2);
						local Int is b3: Mem:loadByte(ptr: u8, byteOffset: 3);
						if { b2 != 0 && b3 != 0 } then {
							cp: ((cp & 7) << 18) | ((b1 & 63) << 12) | ((b2 & 63) << 6) | (b3 & 63);
						}
					}
					if { cp < 63232 || cp > 63743 } then {
						target:pushChar(ch: cp);
						target:pushEv(etype: 5, a: cp, b: target:mods, c: 0, d: 0);
					}
				}
			}
		}
	}

	local Function is handleMagnify(MacOsWindowState is target, Int is ev, Float is sf){
		local Int is phase: objc:m0I64(obj: ev, name: 'phase');
		local Float is mag: objc:m0F64(obj: ev, name: 'magnification');
		if { phase == 1 || (!target:pinchActive && phase != 8 && phase != 16) } then {
			target:pinchActive: true;
			target:pinchScale: 1.0;
			target:touchCentroidValid: false;
			target:touchCount: 0;
			target:pinchDxRem: 0.0;
			target:pinchDyRem: 0.0;
			target:pinchPendingDx: 0.0;
			target:pinchPendingDy: 0.0;
			target:pushEv(etype: 12, a: 0, b: 1000, c: 2, d: 0);
			updateTouchCentroid(target: target, ev: ev, sf: sf);
		}
		if { phase == 4 || (phase == 0 && target:pinchActive) } then {
			updateTouchCentroid(target: target, ev: ev, sf: sf);
			target:pinchScale: target:pinchScale * (1.0 + mag);
			if { target:pinchScale < 0.05 } then { target:pinchScale: 0.05; }
			local Int is permille: roundPx(v: target:pinchScale * 1000.0);
			local Float is totalDx: target:pinchPendingDx + target:pinchDxRem;
			local Float is totalDy: target:pinchPendingDy + target:pinchDyRem;
			local Int is dx: Math:toInt(value: totalDx);
			local Int is dy: Math:toInt(value: totalDy);
			target:pinchDxRem: totalDx - (dx as Float);
			target:pinchDyRem: totalDy - (dy as Float);
			target:pinchPendingDx: 0.0;
			target:pinchPendingDy: 0.0;
			target:pushEv(etype: 12, a: 1, b: permille, c: dx, d: dy);
		}
		if { (phase == 8 || phase == 16) && target:pinchActive } then {
			target:pinchActive: false;
			target:touchCentroidValid: false;
			target:touchCount: 0;
			target:pinchDxRem: 0.0;
			target:pinchDyRem: 0.0;
			target:pinchPendingDx: 0.0;
			target:pinchPendingDy: 0.0;
			target:pushEv(etype: 12, a: 2, b: 1000, c: if({ phase == 16 }, { 1 }, { 0 }), d: 0);
		}
	}

	local Function is handleScrollWheel(MacOsWindowState is target, Int is ev, Float is sf){
		if { target:pinchActive } then {
			target:scrollRemX: 0.0;
			target:scrollRemY: 0.0;
			return;
		}
		local Float is dx: objc:m0F64(obj: ev, name: 'scrollingDeltaX');
		local Float is dy: objc:m0F64(obj: ev, name: 'scrollingDeltaY');
		local Int is precise: if({ objc:m0Bool(obj: ev, name: 'hasPreciseScrollingDeltas') }, { 1 }, { 0 });
		local Int is idy: 0;
		local Int is idx: 0;
		if { precise != 0 } then {
			target:scrollRemY: target:scrollRemY + dy * sf;
			target:scrollRemX: target:scrollRemX + dx * sf;
			idy: Math:toInt(value: target:scrollRemY);
			idx: Math:toInt(value: target:scrollRemX);
			target:scrollRemY: target:scrollRemY - (idy as Float);
			target:scrollRemX: target:scrollRemX - (idx as Float);
		} else {
			target:scrollRemY: 0.0;
			target:scrollRemX: 0.0;
			idy: roundPx(v: dy);
			if { idy == 0 && dy != 0.0 } then { idy: if({ dy > 0.0 }, { 1 }, { -1 }); }
			idx: roundPx(v: dx);
			if { idx == 0 && dx != 0.0 } then { idx: if({ dx > 0.0 }, { 1 }, { -1 }); }
		}
		target:scrollX: target:scrollX + idx;
		target:scrollY: target:scrollY + idy;
		if { idy != 0 } then {
			local Int is axis: if({ (target:mods & 1) != 0 }, { 1 }, { 0 });
			target:pushEv(etype: 3, a: axis, b: -idy, c: precise, d: 0);
		}
		if { idx != 0 } then {
			target:pushEv(etype: 3, a: 1, b: -idx, c: precise, d: 0);
		}
	}

	local Function of Boolean is resumeLiveResizeFiber(){
		local Int is cbSt: MacOsWindowCallbacks:stateBuf;
		if { !objc:fiberReady || cbSt == 0 || Mem:loadI64(ptr: cbSt, byteOffset: 192) == 0 } then {
			return false;
		}
		# Resume live-resize fiber WITHOUT an active outer autorelease pool,
		# so CoreFoundation's per-callout pool on the fiber stack stays LIFO-nested.
		Mem:storeI64(ptr: cbSt, byteOffset: 192, val: 0);
		local Int is fnSwap: Mem:loadI64(ptr: cbSt, byteOffset: 144);
		local Int is mainCtx: Mem:loadI64(ptr: cbSt, byteOffset: 152);
		local Int is evCtx: Mem:loadI64(ptr: cbSt, byteOffset: 160);
		DynLib:callI32(fnSwap, mainCtx as RawPtr, evCtx as RawPtr);
		if { Mem:loadI64(ptr: cbSt, byteOffset: 192) != 0 } then {
			local Int is rPool: objc:pushAutoreleasePool();
			flushPendingMainThreadOps();
			times windows:length() { (Int is rwi)
				local MacOsWindowState is rw: windows:get(index: rwi);
				if { !rw:closed } then { syncMetrics(w: rw); }
			}
			objc:popAutoreleasePool(pool: rPool);
			return true;
		}
		if { activeFiberEv != 0 } then {
			objc:m0(obj: activeFiberEv, name: 'release');
			activeFiberEv: 0;
		}
		return false;
	}

	local Function of Boolean is isWindowAlive(MacOsWindowState is w){
		if { w:closed || w:nswindow == 0 } then { return false; }
		if { objc:m0Bool(obj: w:nswindow, name: 'isVisible') } then { return true; }
		return objc:m0Bool(obj: w:nswindow, name: 'isMiniaturized');
	}

	replace Function of Int is pollTimeout(Int is handle, Int is timeoutMs){
		local Int is wIdx: findIdx(handle: handle);
		if { wIdx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: wIdx);
		if { w:closed } then { return 0; }
		if { resumeLiveResizeFiber() } then { return 1; }
		local Int is cbSt: MacOsWindowCallbacks:stateBuf;
		local Int is pool: objc:pushAutoreleasePool();
		flushPendingMainThreadOps();
		if { !isWindowAlive(w: w) } then {
			w:closed: true;
			objc:popAutoreleasePool(pool: pool);
			return 0;
		}
		local Int is clsDate: objc:cls(name: 'NSDate');
		local Int is until: if({ timeoutMs > 0 }, {
			objc:m1F64Ptr(obj: clsDate, name: 'dateWithTimeIntervalSinceNow:', arg: (timeoutMs as Float) / 1000.0)
		}, {
			objc:m0(obj: clsDate, name: 'distantPast')
		});
		local Boolean is draining: true;
		while { draining } {
			local Int is ev: DynLib:callPtr(
				objc:fnMsgSend, objc:nsApp as RawPtr,
				objc:sel(name: 'nextEventMatchingMask:untilDate:inMode:dequeue:') as RawPtr,
				-1, until as RawPtr, objc:defaultMode as RawPtr, 1
			) as Int;
			if { ev == 0 } then {
				draining: false;
			} else {
				until: objc:m0(obj: clsDate, name: 'distantPast');
				local Int is etype: objc:m0I64(obj: ev, name: 'type');
				local Int is mflags: objc:m0I64(obj: ev, name: 'modifierFlags');
				local Int is evWin: objc:m0(obj: ev, name: 'window');
				local Int is tIdx: findByNsWindowIdx(nswin: evWin);
				if { tIdx < 0 } then {
					local Int is kw: objc:m0(obj: objc:nsApp, name: 'keyWindow');
					if { kw != 0 } then { tIdx: findByNsWindowIdx(nswin: kw); }
				}
				local MacOsWindowState is target: if({ tIdx >= 0 }, { windows:get(index: tIdx) }, { w });
				target:mods: translateMods(flags: mflags);
				syncMetrics(w: target);
				local Float is sf: target:scale();

				if { etype == 1 || etype == 2 || etype == 3 || etype == 4 || etype == 5 || etype == 6 || etype == 7 || etype == 25 || etype == 26 || etype == 27 } then {
					handleMouseEvent(target: target, ev: ev, etype: etype, evWin: evWin, sf: sf);
				} else if { etype == 10 } then {
					handleKeyDown(target: target, ev: ev);
				} else if { etype == 11 } then {
					local Int is tkUp: translateKeycode(kc: objc:m0I64(obj: ev, name: 'keyCode') & 65535, ev: ev);
					if { tkUp != 0 } then { target:pushEv(etype: 4, a: tkUp, b: 0, c: target:mods, d: 0); }
				} else if { etype == 29 } then {
					if { target:pinchActive } then { updateTouchCentroid(target: target, ev: ev, sf: sf); }
				} else if { etype == 30 } then {
					handleMagnify(target: target, ev: ev, sf: sf);
				} else if { etype == 22 } then {
					handleScrollWheel(target: target, ev: ev, sf: sf);
				}

				if { etype == 10 && (target:mods & 8) != 0 } then {
					local Int is mm: objc:m0(obj: objc:nsApp, name: 'mainMenu');
					if { mm != 0 } then {
						DynLib:callI8(objc:fnMsgSend, mm as RawPtr, objc:sel(name: 'performKeyEquivalent:') as RawPtr, ev as RawPtr);
					}
				} else if { etype != 10 && etype != 11 && etype != 22 } then {
					if { objc:fiberReady && cbSt != 0 } then {
						# Retain ev and pop outer autorelease pool before swapcontext so
						# CoreFoundation's per-callout pool on the fiber stack is never corrupted.
						objc:m0(obj: ev, name: 'retain');
						objc:popAutoreleasePool(pool: pool);
						Mem:storeI64(ptr: cbSt, byteOffset: 168, val: ev);
						Mem:storeI64(ptr: cbSt, byteOffset: 184, val: target:nswindow);
						local Int is fnSwap2: Mem:loadI64(ptr: cbSt, byteOffset: 144);
						local Int is mainCtx2: Mem:loadI64(ptr: cbSt, byteOffset: 152);
						local Int is evCtx2: Mem:loadI64(ptr: cbSt, byteOffset: 160);
						DynLib:callI32(fnSwap2, mainCtx2 as RawPtr, evCtx2 as RawPtr);
						pool: objc:pushAutoreleasePool();
						if { Mem:loadI64(ptr: cbSt, byteOffset: 192) != 0 } then {
							activeFiberEv: ev;
							draining: false;
						} else {
							objc:m0(obj: ev, name: 'release');
						}
					} else {
						objc:m1Ptr(obj: objc:nsApp, name: 'sendEvent:', arg: ev);
					}
				}
			}
		}
		drainDropQueue();
		objc:m0(obj: objc:nsApp, name: 'updateWindows');
		times windows:length() { (Int is wi)
			local MacOsWindowState is mw: windows:get(index: wi);
			if { !mw:closed } then {
				syncMetrics(w: mw);
				if { mw:pointerOnSurface != 0 && mw:pointerDown == 0 && !cursorOverContent(w: mw) } then {
					mw:pointerOnSurface: 0;
					mw:pushEv(etype: 10, a: 0, b: -1, c: -1, d: 0);
					mw:pushEv(etype: 1, a: -1, b: -1, c: 0, d: 0);
				}
			}
		}
		if { !isWindowAlive(w: w) } then {
			w:closed: true;
			objc:popAutoreleasePool(pool: pool);
			return 0;
		}
		objc:popAutoreleasePool(pool: pool);
		return 1;
	}

	replace Function of Int is poll(Int is handle){
		return pollTimeout(handle: handle, timeoutMs: 0);
	}

	replace Function of Int is close(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { !isMainThread() } then {
			pendingLock:lock();
			w:hasPendingClose: true;
			pendingLock:unlock();
			return 0;
		}
		if { w:nswindow != 0 } then {
			if { !w:closed } then {
				objc:m1Ptr(obj: w:nswindow, name: 'close', arg: 0);
			}
			objc:m0(obj: w:nswindow, name: 'release');
			w:nswindow: 0;
		}
		w:closed: true;
		if { w:lastMouseDownEv != 0 } then {
			objc:m0(obj: w:lastMouseDownEv, name: 'release');
			w:lastMouseDownEv: 0;
		}
		w:disposeQueues();
		return 0;
	}

	replace Function of Int is nextKey(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):popKey(); }
		return 0;
	}

	replace Function of Int is nextChar(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):popChar(); }
		return 0;
	}

	replace Function of Int is width(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):width; }
		return 0;
	}

	replace Function of Int is height(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):height; }
		return 0;
	}

	replace Function of Int is pointerX(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):pointerX; }
		return 0;
	}

	replace Function of Int is pointerY(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):pointerY; }
		return 0;
	}

	replace Function of Int is pollClick(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then {
			local MacOsWindowState is w: windows:get(index: idx);
			if { w:clickPending } then {
				w:clickPending: false;
				return 1;
			}
		}
		return 0;
	}

	replace Function of Int is clickX(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):clickX; }
		return 0;
	}

	replace Function of Int is clickY(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):clickY; }
		return 0;
	}

	replace Function of Int is pollRightClick(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then {
			local MacOsWindowState is w: windows:get(index: idx);
			if { w:rclickPending } then {
				w:rclickPending: false;
				return 1;
			}
		}
		return 0;
	}

	replace Function of Int is rightClickX(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):rclickX; }
		return 0;
	}

	replace Function of Int is rightClickY(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):rclickY; }
		return 0;
	}

	replace Function of Int is pollEvent(Int is handle, Int is out5I32Ptr){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):popEv(out5I32Ptr: out5I32Ptr); }
		return 0;
	}

	replace Function of Int is pollScrollY(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then {
			local MacOsWindowState is w: windows:get(index: idx);
			local Int is v: w:scrollY;
			w:scrollY: 0;
			return v;
		}
		return 0;
	}

	replace Function of Int is pollScrollX(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then {
			local MacOsWindowState is w: windows:get(index: idx);
			local Int is v: w:scrollX;
			w:scrollX: 0;
			return v;
		}
		return 0;
	}

	replace Function of Int is pointerDown(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):pointerDown; }
		return 0;
	}

	replace Function of Int is setTitle(Int is handle, Int is titleCstr){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 || titleCstr == 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:closed || w:nswindow == 0 } then { return 0; }
		if { !isMainThread() } then {
			local String is owned: MacOsLibSystem:shared:cstrToOwnedStr(addr: titleCstr);
			pendingLock:lock();
			w:pendingTitle: owned;
			w:hasPendingTitle: true;
			pendingLock:unlock();
			return 1;
		}
		objc:m1Ptr(obj: w:nswindow, name: 'setTitle:', arg: objc:nsStrFromCstr(cstr: titleCstr));
		return 1;
	}

	replace Function of Int is mods(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):mods; }
		return 0;
	}

	replace Function of Int is setCursor(Int is handle, Int is kind){
		if { !isMainThread() } then {
			pendingLock:lock();
			pendingCursorKind: kind;
			hasPendingCursor: true;
			pendingLock:unlock();
			return 1;
		}
		local Int is cls: objc:cls(name: 'NSCursor');
		if { cls == 0 } then { return 0; }
		if { kind == 11 } then {
			if { !cursorHidden } then {
				objc:m0(obj: cls, name: 'hide');
				cursorHidden: true;
			}
			return 1;
		}
		if { cursorHidden } then {
			objc:m0(obj: cls, name: 'unhide');
			cursorHidden: false;
		}
		local String is selName: 'arrowCursor';
		if { kind == 1 } then { selName: 'IBeamCursor'; }
		else if { kind == 2 } then { selName: 'pointingHandCursor'; }
		else if { kind == 3 || kind == 5 || kind == 6 } then { selName: 'resizeLeftRightCursor'; }
		else if { kind == 4 } then { selName: 'resizeUpDownCursor'; }
		else if { kind == 7 } then { selName: 'crosshairCursor'; }
		else if { kind == 8 } then { selName: 'openHandCursor'; }
		else if { kind == 10 } then { selName: 'operationNotAllowedCursor'; }
		local Int is cur: objc:m0(obj: cls, name: selName);
		if { cur != 0 } then { objc:m0(obj: cur, name: 'set'); }
		return 1;
	}

	replace Function of Int is setCustomCursor(Int is handle, Int is pixelsAddr, Int is width, Int is height, Int is hotX, Int is hotY){
		if { pixelsAddr == 0 || width <= 0 || height <= 0 } then {
			return setCursor(handle: handle, kind: 0);
		}
		local Int is clsCur: objc:cls(name: 'NSCursor');
		if { clsCur == 0 } then { return 0; }
		if { cursorHidden } then {
			objc:m0(obj: clsCur, name: 'unhide');
			cursorHidden: false;
		}
		local Int is idx: findIdx(handle: handle);
		local Float is sf: if({ idx >= 0 }, { windows:get(index: idx):scale() }, { 1.0 });
		local Int is nsimg: objc:createNsImageFromArgb(
			pixelsAddr: pixelsAddr, width: width, height: height,
			ptW: (width as Float) / sf, ptH: (height as Float) / sf
		);
		if { nsimg == 0 } then { return 0; }
		local Int is hotBuf: Mem:alloc(bytes: 16);
		if { hotBuf != 0 } then {
			Mem:storeF64(ptr: hotBuf, byteOffset: 0, val: (hotX as Float) / sf);
			Mem:storeF64(ptr: hotBuf, byteOffset: 8, val: (hotY as Float) / sf);
			local Int is nscur: DynLib:callPtr(
				objc:fnMsgSend, objc:m0(obj: clsCur, name: 'alloc') as RawPtr,
				objc:sel(name: 'initWithImage:hotSpot:') as RawPtr,
				nsimg as RawPtr, DynLib:structVal(ptr: hotBuf, layout: 'f64,f64')
			) as Int;
			Mem:free(ptr: hotBuf);
			if { nscur != 0 } then {
				objc:m0(obj: nscur, name: 'set');
				objc:m0(obj: nscur, name: 'release');
			}
		}
		objc:m0(obj: nsimg, name: 'release');
		return 1;
	}

	replace Function of Int is setMinSize(Int is handle, Int is minW, Int is minH){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:closed || w:nswindow == 0 } then { return 0; }
		if { !isMainThread() } then {
			pendingLock:lock();
			w:pendingMinW: minW;
			w:pendingMinH: minH;
			w:hasPendingMinSize: true;
			pendingLock:unlock();
			return 1;
		}
		w:minW: minW;
		w:minH: minH;
		local Float is sf: w:scale();
		local Float is ptW: if({ minW > 0 }, { (minW as Float) / sf }, { 0.0 });
		local Float is ptH: if({ minH > 0 }, { (minH as Float) / sf }, { 0.0 });
		objc:m1SizeVoid(obj: w:nswindow, name: 'setContentMinSize:', w: ptW, h: ptH);
		return 1;
	}

	replace Function of Int is setAppId(Int is handle, Int is appIdCstr){
		return 1;
	}

	replace Function of Int is setIcon(Int is handle, Int is pixelsAddr, Int is width, Int is height){
		if { objc:nsApp == 0 || pixelsAddr == 0 || width <= 0 || height <= 0 } then { return 0; }
		local Int is clsBundle: objc:cls(name: 'NSBundle');
		if { clsBundle != 0 } then {
			local Int is mb: objc:m0(obj: clsBundle, name: 'mainBundle');
			if { mb != 0 } then {
				local Int is hasFile: objc:m1Ptr(obj: mb, name: 'objectForInfoDictionaryKey:', arg: objc:nsStr(s: 'CFBundleIconFile'));
				local Int is hasName: objc:m1Ptr(obj: mb, name: 'objectForInfoDictionaryKey:', arg: objc:nsStr(s: 'CFBundleIconName'));
				if { hasFile != 0 || hasName != 0 } then { return 1; }
			}
		}
		local Int is nsimg: objc:createNsImageFromArgb(
			pixelsAddr: pixelsAddr, width: width, height: height, ptW: width as Float, ptH: height as Float
		);
		if { nsimg == 0 } then { return 0; }
		objc:m1Ptr(obj: objc:nsApp, name: 'setApplicationIconImage:', arg: nsimg);
		objc:m0(obj: nsimg, name: 'release');
		return 1;
	}

	replace Function of Int is setClipboard(Int is handle, Int is textCstr){
		if { textCstr == 0 || objc:pbStringType == 0 } then { return 0; }
		local Int is pb: objc:m0(obj: objc:cls(name: 'NSPasteboard'), name: 'generalPasteboard');
		if { pb == 0 } then { return 0; }
		objc:m0(obj: pb, name: 'clearContents');
		local Int is ns: objc:nsStrFromCstr(cstr: textCstr);
		DynLib:callI8(
			objc:fnMsgSend, pb as RawPtr, objc:sel(name: 'setString:forType:') as RawPtr,
			ns as RawPtr, objc:pbStringType as RawPtr
		);
		return 1;
	}

	replace Function of Int is getClipboard(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 || objc:pbStringType == 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		local Int is pb: objc:m0(obj: objc:cls(name: 'NSPasteboard'), name: 'generalPasteboard');
		if { pb == 0 } then { return 0; }
		local Int is ns: objc:m1Ptr(obj: pb, name: 'stringForType:', arg: objc:pbStringType);
		local Int is u8: if({ ns != 0 }, { objc:m0(obj: ns, name: 'UTF8String') }, { 0 });
		if { u8 == 0 } then { return 0; }
		if { w:clipUtf8Ptr != 0 } then { Mem:free(ptr: w:clipUtf8Ptr); w:clipUtf8Ptr: 0; }
		local Int is slen: Mem:cstrLen(cstrAddr: u8);
		local Int is copy: Mem:alloc(bytes: slen + 1);
		if { copy == 0 } then { return 0; }
		Mem:copy(dst: copy, src: u8, bytes: slen + 1);
		w:clipUtf8Ptr: copy;
		return copy;
	}

	replace Function of Int is popDroppedFile(Int is handle){
		drainDropQueue();
		local Int is idx: findIdx(handle: handle);
		if { idx >= 0 } then { return windows:get(index: idx):popDroppedCstr(); }
		return 0;
	}

	replace Function of Int is setInterceptClose(Int is handle, Int is enabled){
		return 0;
	}

	replace Function of Int is consumeCloseRequest(Int is handle){
		return 0;
	}

	local Function of Int is screenForWindowIdx(Int is idx){
		local Int is scr: 0;
		if { idx >= 0 } then {
			local Int is nswin: windows:get(index: idx):nswindow;
			if { nswin != 0 } then { scr: objc:m0(obj: nswin, name: 'screen'); }
		}
		if { scr == 0 } then {
			local Int is clsScr: objc:cls(name: 'NSScreen');
			if { clsScr != 0 } then { scr: objc:m0(obj: clsScr, name: 'mainScreen'); }
		}
		return scr;
	}

	local Function of Int is screenDim(Int is handle, Int is fieldOffset, Int is fallback){
		local Int is idx: findIdx(handle: handle);
		local Int is scr: screenForWindowIdx(idx: idx);
		if { scr == 0 } then { return fallback; }
		local Int is frBuf: Mem:alloc(bytes: 32);
		if { frBuf == 0 } then { return fallback; }
		objc:m0RectF64(obj: scr, name: 'frame', out32: frBuf);
		local Float is dim: Mem:loadF64(ptr: frBuf, byteOffset: fieldOffset);
		Mem:free(ptr: frBuf);
		local Float is sf: objc:m0F64(obj: scr, name: 'backingScaleFactor');
		if { sf <= 0.0 } then {
			sf: if({ idx >= 0 }, { windows:get(index: idx):scale() }, { 1.0 });
		}
		local Int is px: roundPx(v: dim * sf);
		return if({ px > 0 }, { px }, { fallback });
	}

	replace Function of Int is screenWidth(Int is handle){
		return screenDim(handle: handle, fieldOffset: 16, fallback: 1920);
	}

	replace Function of Int is screenHeight(Int is handle){
		return screenDim(handle: handle, fieldOffset: 24, fallback: 1080);
	}

	replace Function of Int is screenRefreshRateHz(Int is handle){
		return if({ handle == 0 }, { 0 }, { 0 });
	}

	replace Function of Int is setSize(Int is handle, Int is width, Int is height){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 || width <= 0 || height <= 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:closed || w:nswindow == 0 } then { return 0; }
		local Float is sf: w:scale();
		local Float is ptW: (width as Float) / sf;
		local Float is ptH: (height as Float) / sf;
		if { ptW < 1.0 } then { ptW: 1.0; }
		if { ptH < 1.0 } then { ptH: 1.0; }
		objc:m1SizeVoid(obj: w:nswindow, name: 'setContentSize:', w: ptW, h: ptH);
		syncMetrics(w: w);
		return 1;
	}

	replace Function of Int is center(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:closed || w:nswindow == 0 } then { return 0; }
		objc:m0(obj: w:nswindow, name: 'center');
		return 1;
	}

	replace Function of Int is maximize(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:closed || w:nswindow == 0 } then { return 0; }
		if { !objc:m0Bool(obj: w:nswindow, name: 'isZoomed') } then {
			objc:m1Ptr(obj: w:nswindow, name: 'zoom:', arg: 0);
		}
		syncMetrics(w: w);
		return 1;
	}

	replace Function of Int is startMove(Int is handle){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:nswindow == 0 || w:lastMouseDownEv == 0 } then { return 0; }
		objc:m1Ptr(obj: w:nswindow, name: 'performWindowDragWithEvent:', arg: w:lastMouseDownEv);
		return 1;
	}

	replace Function of Int is setDecorated(Int is handle, Int is enabled){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:closed || w:nswindow == 0 } then { return 0; }
		# NSWindowStyleMaskTitled=1, NSWindowStyleMaskClosable=2, NSWindowStyleMaskMiniaturizable=4, NSWindowStyleMaskResizable=8
		local Int is mask: if({ enabled != 0 }, { 15 }, { 0 });
		objc:m1I64(obj: w:nswindow, name: 'setStyleMask:', arg: mask);
		return 1;
	}

	replace Function of Int is setAlwaysOnTop(Int is handle, Int is enabled){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:closed || w:nswindow == 0 } then { return 0; }
		# NSFloatingWindowLevel=3, NSNormalWindowLevel=0
		local Int is level: if({ enabled != 0 }, { 3 }, { 0 });
		objc:m1I64(obj: w:nswindow, name: 'setLevel:', arg: level);
		return 1;
	}

	replace Function of Int is setOpacity(Int is handle, Int is percent){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:closed || w:nswindow == 0 } then { return 0; }
		local Int is pct: percent;
		if { pct < 0 } then { pct: 0; }
		if { pct > 100 } then { pct: 100; }
		local Float is alpha: (pct as Float) / 100.0;
		objc:m1F64Void(obj: w:nswindow, name: 'setAlphaValue:', arg: alpha);
		return 1;
	}

	replace Function of Int is supportsOsMenuBar(){
		return 1;
	}

	replace Function of Int is menuBegin(Int is appTitleCstr){
		return menu:begin(objc: objc, appTitleCstr: appTitleCstr);
	}

	replace Function of Int is menuAddMenu(Int is titleCstr){
		return menu:addMenu(objc: objc, titleCstr: titleCstr);
	}

	replace Function of Int is menuAddItem(
		Int is parentMenuHandle, Int is itemUid, Int is labelCstr, Int is kind,
		Int is checked, Int is enabled, Int is iconPixelsAddr, Int is iconW, Int is iconH, Int is hasSubmenu
	){
		return menu:addItem(
			objc: objc, parentMenuHandle: parentMenuHandle, itemUid: itemUid, labelCstr: labelCstr,
			kind: kind, checked: checked, enabled: enabled,
			iconPixelsAddr: iconPixelsAddr, iconW: iconW, iconH: iconH, hasSubmenu: hasSubmenu
		);
	}

	replace Function of Int is menuUpdateItem(Int is itemUid, Int is labelCstr, Int is checked, Int is enabled){
		return menu:updateItem(objc: objc, itemUid: itemUid, labelCstr: labelCstr, checked: checked, enabled: enabled);
	}

	replace Function of Int is menuCommit(){
		return menu:commit(objc: objc);
	}

	replace Function of Int is pollMenuAction(){
		local Int is tag: menu:pollAction();
		if { tag == -1 } then {
			local Boolean is closedAny: false;
			times windows:length() { (Int is wi)
				local MacOsWindowState is mw: windows:get(index: wi);
				if { !mw:closed && mw:nswindow != 0 } then {
					objc:m1Ptr(obj: mw:nswindow, name: 'performClose:', arg: 0);
					closedAny: true;
				}
			}
			if { !closedAny && objc:nsApp != 0 } then {
				objc:m1Ptr(obj: objc:nsApp, name: 'terminate:', arg: 0);
			}
			return 0;
		}
		return tag;
	}

	replace Function of Int is present(Int is handle, Int is pixelsAddr, Int is width, Int is height){
		local Int is idx: findIdx(handle: handle);
		if { idx < 0 || pixelsAddr == 0 || width <= 0 || height <= 0 } then { return 0; }
		local MacOsWindowState is w: windows:get(index: idx);
		if { w:contentView == 0 } then { return 0; }
		local Int is layer: objc:m0(obj: w:contentView, name: 'layer');
		if { layer == 0 } then { return 0; }
		objc:m1F64Void(obj: layer, name: 'setContentsScale:', arg: w:scale());
		# kCGBitmapByteOrder32Little (8192) | (decorated ? kCGImageAlphaNoneSkipFirst (6) : kCGImageAlphaPremultipliedFirst (2))
		local Int is bmpInfo: if({ w:decorated }, { 8198 }, { 8194 });
		local Int is img: objc:createCgImageFromArgb(
			pixelsAddr: pixelsAddr, width: width, height: height, bitmapInfo: bmpInfo, interp: false
		);
		if { img == 0 } then { return 0; }
		objc:m1Ptr(obj: layer, name: 'setContents:', arg: img);
		objc:releaseCgImage(img: img);
		local Int is cbSt: MacOsWindowCallbacks:stateBuf;
		if { cbSt != 0 && Mem:loadI64(ptr: cbSt, byteOffset: 192) != 0 } then {
			local Int is clsTx: objc:cls(name: 'CATransaction');
			if { clsTx != 0 } then { objc:m0(obj: clsTx, name: 'flush'); }
		}
		return 1;
	}
}
