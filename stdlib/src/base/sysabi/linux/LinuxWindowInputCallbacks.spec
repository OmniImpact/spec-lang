#! Package base:sysabi:linux
#! Flat C-ABI Wayland input, seat, clipboard, and drag-and-drop callbacks for [LinuxWindowAbi].

Class is LinuxWindowInputCallbacks{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'linux', [LinuxWaylandRuntime, LinuxWindowLayout, LinuxWindowState]]
	];

	local held Function of Int is evdevToAscii(Int is key){
		if { key == 1 } then { return 27; }
		if { key == 14 } then { return 8; }
		if { key == 15 } then { return 9; }
		if { key == 28 } then { return 13; }
		if { key == 102 } then { return 1005; }
		if { key == 103 } then { return 1001; }
		if { key == 104 } then { return 1007; }
		if { key == 105 } then { return 1003; }
		if { key == 106 } then { return 1004; }
		if { key == 107 } then { return 1006; }
		if { key == 108 } then { return 1002; }
		if { key == 109 } then { return 1008; }
		if { key == 111 } then { return 127; }
		if { key == 16 } then { return 113; }
		if { key == 17 } then { return 119; }
		if { key == 18 } then { return 101; }
		if { key == 30 } then { return 97; }
		if { key == 31 } then { return 115; }
		if { key == 32 } then { return 100; }
		return 0;
	}

	local held Function of Int is xkbSymToNav(Int is sym, Int is fallback){
		if { sym == 65307 } then { return 27; }
		if { sym == 65293 } then { return 13; }
		if { sym == 65288 } then { return 8; }
		if { sym == 65289 } then { return 9; }
		if { sym == 65535 } then { return 127; }
		if { sym == 65362 } then { return 1001; }
		if { sym == 65364 } then { return 1002; }
		if { sym == 65361 } then { return 1003; }
		if { sym == 65363 } then { return 1004; }
		if { sym == 65360 } then { return 1005; }
		if { sym == 65367 } then { return 1006; }
		if { sym == 65365 } then { return 1007; }
		if { sym == 65366 } then { return 1008; }
		if { sym >= 32 && sym < 127 } then { return sym; }
		return fallback;
	}

	local held Function of Int is decodeUtf8Char(Int is buf, Int is ulen){
		local Int is cp: Mem:loadByte(ptr: buf, byteOffset: 0);
		if { ulen >= 2 && (cp & 224) == 192 } then {
			return ((cp & 31) << 6) | (Mem:loadByte(ptr: buf, byteOffset: 1) & 63);
		}
		if { ulen >= 3 && (cp & 240) == 224 } then {
			return ((cp & 15) << 12) | ((Mem:loadByte(ptr: buf, byteOffset: 1) & 63) << 6) | (Mem:loadByte(ptr: buf, byteOffset: 2) & 63);
		}
		if { ulen >= 4 && (cp & 248) == 240 } then {
			local Int is b1: Mem:loadByte(ptr: buf, byteOffset: 1) & 63;
			local Int is b2: Mem:loadByte(ptr: buf, byteOffset: 2) & 63;
			local Int is b3: Mem:loadByte(ptr: buf, byteOffset: 3) & 63;
			return ((cp & 7) << 18) | (b1 << 12) | (b2 << 6) | b3;
		}
		return cp;
	}

	## `wl_keyboard.keymap`
	held Function is kbKeymap(Int is data, Int is kb, Int is fmt, Int is fd, Int is sz){
		local Int is fClose: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_CLOSE);
		local Int is fd32: LinuxWindowState:signExtend32(v: fd);
		local Int is sz32: sz & 4294967295;
		local Int is fmt32: fmt & 4294967295;
		local Int is fCtxNew: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_CONTEXT_NEW);
		local Int is fMapNew: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_KEYMAP_NEW_FROM_STRING);
		local Int is fStNew: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_STATE_NEW);
		if { data != 0 && fmt32 == 1 && fd32 >= 0 && sz32 > 0 && fCtxNew != 0 && fMapNew != 0 && fStNew != 0 } then {
			local Int is fMmap: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_MMAP);
			local Int is fMunmap: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_MUNMAP);
			local Int is mapStr: DynLib:callPtr(fMmap, 0 as RawPtr, sz32, LinuxWindowLayout:PROT_READ, LinuxWindowLayout:MAP_PRIVATE, fd32, 0) as Int;
			if { mapStr != 0 && mapStr != -1 } then {
				local Int is oldSt: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_XKB_STATE);
				local Int is fStUnref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_STATE_UNREF);
				if { oldSt != 0 && fStUnref != 0 } then { DynLib:callVoid(fStUnref, oldSt as RawPtr); }
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_XKB_STATE, val: 0);
				local Int is oldKm: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_XKB_KEYMAP);
				local Int is fKmUnref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_KEYMAP_UNREF);
				if { oldKm != 0 && fKmUnref != 0 } then { DynLib:callVoid(fKmUnref, oldKm as RawPtr); }
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_XKB_KEYMAP, val: 0);
				local Int is ctx: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_XKB_CTX);
				if { ctx == 0 } then {
					ctx: DynLib:callPtr(fCtxNew, 0) as Int;
					LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_XKB_CTX, val: ctx);
				}
				if { ctx != 0 } then {
					local Int is km: DynLib:callPtr(fMapNew, ctx as RawPtr, mapStr as RawPtr, 1, 0) as Int;
					LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_XKB_KEYMAP, val: km);
					if { km != 0 } then {
						local Int is st: DynLib:callPtr(fStNew, km as RawPtr) as Int;
						LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_XKB_STATE, val: st);
					}
				}
				if { fMunmap != 0 } then { DynLib:callI32(fMunmap, mapStr as RawPtr, sz32); }
			}
		}
		if { fd32 >= 0 && fClose != 0 } then { DynLib:callI32(fClose, fd32); }
	}

	## `wl_keyboard.enter`
	held Function is kbEnter(Int is data, Int is kb, Int is serial, Int is surf, Int is keys){
		if { data == 0 } then { return; }
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_LAST_INPUT_SERIAL, val: serial & 4294967295);
		if { surf == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SURFACE) } then {
			LinuxWindowState:pushEvent(w: data, kind: 11, a: 1, b: 0, c: 0, d: 0);
		}
	}

	## `wl_keyboard.leave`
	held Function is kbLeave(Int is data, Int is kb, Int is serial, Int is surf){
		if { data != 0 && surf == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SURFACE) } then {
			LinuxWindowState:pushEvent(w: data, kind: 11, a: 0, b: 0, c: 0, d: 0);
		}
	}

	## `wl_keyboard.key`
	held Function is kbKey(Int is data, Int is kb, Int is serial, Int is time, Int is key, Int is state){
		if { data == 0 } then { return; }
		local Int is k32: key & 4294967295;
		local Int is st32: state & 4294967295;
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_LAST_INPUT_SERIAL, val: serial & 4294967295);
		local Int is xkbSt: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_XKB_STATE);
		local Int is fSym: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_STATE_KEY_GET_ONE_SYM);
		local Int is fUtf8: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_STATE_KEY_GET_UTF8);
		local Int is mods: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_MODS);
		local Int is nav: LinuxWindowInputCallbacks:evdevToAscii(key: k32);
		if { st32 == 1 || st32 == 2 } then {
			if { xkbSt != 0 && fSym != 0 && fUtf8 != 0 } then {
				local Int is xkbCode: k32 + 8;
				local Int is sym: DynLib:callU32(fSym, xkbSt as RawPtr, xkbCode);
				nav: LinuxWindowInputCallbacks:xkbSymToNav(sym: sym, fallback: nav);
				local Int is ubuf: Mem:alloc(bytes: 16);
				if { ubuf != 0 } then {
					local Int is ulen: DynLib:callI32(fUtf8, xkbSt as RawPtr, xkbCode, ubuf as RawPtr, 16);
					local Int is b0: if({ ulen > 0 }, { Mem:loadByte(ptr: ubuf, byteOffset: 0) }, { 0 });
					if { ulen > 0 && (mods & 2) == 0 && b0 >= 32 && b0 != 127 } then {
						local Int is cp: LinuxWindowInputCallbacks:decodeUtf8Char(buf: ubuf, ulen: ulen);
						LinuxWindowState:pushChar(w: data, cp: cp);
						LinuxWindowState:pushEvent(w: data, kind: 5, a: cp, b: mods, c: 0, d: 0);
					}
					Mem:free(ptr: ubuf);
				}
			}
			if { nav > 0 } then {
				LinuxWindowState:pushKey(w: data, code: nav);
				LinuxWindowState:pushEvent(w: data, kind: 4, a: nav, b: st32, c: mods, d: 0);
			}
		} else if { st32 == 0 } then {
			if { xkbSt != 0 && fSym != 0 } then {
				local Int is sym: DynLib:callU32(fSym, xkbSt as RawPtr, k32 + 8);
				if { sym >= 32 && sym < 127 } then { nav: sym; }
			}
			if { nav > 0 } then {
				LinuxWindowState:pushEvent(w: data, kind: 4, a: nav, b: 0, c: mods, d: 0);
			}
		}
	}

	## `wl_keyboard.modifiers`
	held Function is kbMods(Int is data, Int is kb, Int is serial, Int is dep, Int is lat, Int is lck, Int is grp){
		if { data == 0 } then { return; }
		local Int is xkbSt: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_XKB_STATE);
		local Int is fUpd: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_STATE_UPDATE_MASK);
		if { xkbSt == 0 || fUpd == 0 } then { return; }
		DynLib:callI32(fUpd, xkbSt as RawPtr, dep & 4294967295, lat & 4294967295, lck & 4294967295, 0, 0, grp & 4294967295);
		local Int is fMod: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_STATE_MOD_NAME_IS_ACTIVE);
		if { fMod != 0 } then {
			local Int is m: 0;
			if { DynLib:callI32(fMod, xkbSt as RawPtr, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MOD_SHIFT) as RawPtr, 3) > 0 } then { m: m | 1; }
			if { DynLib:callI32(fMod, xkbSt as RawPtr, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MOD_CTRL) as RawPtr, 3) > 0 } then { m: m | 2; }
			if { DynLib:callI32(fMod, xkbSt as RawPtr, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MOD_MOD1) as RawPtr, 3) > 0 } then { m: m | 4; }
			if { DynLib:callI32(fMod, xkbSt as RawPtr, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MOD_MOD4) as RawPtr, 3) > 0 } then { m: m | 8; }
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_MODS, val: m);
		}
	}

	## `wl_keyboard.repeat_info`
	held Function is kbRepeat(Int is data, Int is kb, Int is rate, Int is delay){}

	## `wl_pointer.enter`
	held Function is ptrEnter(Int is data, Int is ptr, Int is serial, Int is surf, Int is sx, Int is sy){
		if { data == 0 } then { return; }
		if { surf == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SURFACE) } then {
			local Int is px: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: sx));
			local Int is py: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: sy));
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_ON_SURF, val: 1);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_LAST_PTR_SERIAL, val: serial & 4294967295);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_X, val: px);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_Y, val: py);
			LinuxWindowState:pushEvent(w: data, kind: 10, a: 1, b: px, c: py, d: 0);
		} else {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_ON_SURF, val: 0);
		}
	}

	## `wl_pointer.leave`
	held Function is ptrLeave(Int is data, Int is ptr, Int is serial, Int is surf){
		if { data != 0 && surf == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SURFACE) } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_ON_SURF, val: 0);
			local Int is px: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PTR_X);
			local Int is py: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PTR_Y);
			LinuxWindowState:pushEvent(w: data, kind: 10, a: 0, b: px, c: py, d: 0);
		}
	}

	## `wl_pointer.motion`
	held Function is ptrMotion(Int is data, Int is ptr, Int is time, Int is sx, Int is sy){
		if { data != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PTR_ON_SURF) != 0 } then {
			local Int is px: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: sx));
			local Int is py: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: sy));
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_X, val: px);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_Y, val: py);
			LinuxWindowState:pushEvent(w: data, kind: 1, a: px, b: py, c: 0, d: 0);
		}
	}

	## `wl_pointer.button`
	held Function is ptrButton(Int is data, Int is ptr, Int is serial, Int is time, Int is button, Int is state){
		if { data == 0 } then { return; }
		local Int is b32: button & 4294967295;
		local Int is st32: state & 4294967295;
		local Int is onSurf: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PTR_ON_SURF);
		local Int is px: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PTR_X);
		local Int is py: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PTR_Y);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_LAST_INPUT_SERIAL, val: serial & 4294967295);
		if { onSurf != 0 || st32 == 0 } then {
			LinuxWindowState:pushEvent(w: data, kind: 2, a: b32, b: st32, c: px, d: py);
		}
		if { b32 == 272 } then {
			if { st32 == 1 && onSurf != 0 } then {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_DOWN, val: 1);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_HAS_CLICK, val: 1);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_CLICK_X, val: px);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_CLICK_Y, val: py);
			} else if { st32 == 0 } then {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PTR_DOWN, val: 0);
			}
		} else if { b32 == 273 && st32 == 1 && onSurf != 0 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_HAS_RCLICK, val: 1);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_RCLICK_X, val: px);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_RCLICK_Y, val: py);
		}
	}

	local held Function is clearAxisSlot(Int is w, Int is a){
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_AXIS_HAS_V0 + a, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_AXIS_PEND_V0_F64 + a, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_AXIS_HAS_DISC0 + a, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_AXIS_PEND_DISC0 + a, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_AXIS_HAS_V120_0 + a, val: 0);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_AXIS_PEND_V120_0 + a, val: 0);
	}

	local held Function is flushAxisSlot(Int is w, Int is a, Int is sm){
		local Int is hasV: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_AXIS_HAS_V0 + a);
		local Int is hasD: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_AXIS_HAS_DISC0 + a);
		local Int is has120: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_AXIS_HAS_V120_0 + a);
		if { hasV == 0 && hasD == 0 && has120 == 0 } then { return; }
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_PTR_ON_SURF) != 0 } then {
			local Int is src: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_AXIS_SOURCE);
			local Boolean is isTouchpad: src == 1 || src == 2;
			local Boolean is isWheel: !isTouchpad && (src == 0 || src == 3 || hasD != 0 || has120 != 0);
			local Int is effAxis: a;
			if { effAxis == 0 && isWheel && (LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_MODS) & 1) != 0 } then { effAxis: 1; }
			local Int is outDelta: 0;
			local Int is outPrecise: 0;
			if { isWheel && has120 != 0 } then {
				local Int is curRem: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_WHEEL_REM_120_0 + a);
				local Int is pend120: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_AXIS_PEND_V120_0 + a);
				local Int is rem: curRem + pend120;
				outDelta: rem / 60;
				LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_WHEEL_REM_120_0 + a, val: rem - outDelta * 60);
			} else if { isWheel && hasD != 0 } then {
				outDelta: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_AXIS_PEND_DISC0 + a) * 2;
			} else if { hasV != 0 } then {
				local Int is scaled: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_AXIS_PEND_V0_F64 + a) * sm;
				local Int is remSlot: if({ effAxis == 0 }, { LinuxWindowState:W_SCROLL_REM_Y_F64 }, { LinuxWindowState:W_SCROLL_REM_X_F64 });
				local Int is total: LinuxWindowState:getI(w: w, slot: remSlot) + scaled;
				outDelta: total / 256000;
				LinuxWindowState:setI(w: w, slot: remSlot, val: total - outDelta * 256000);
				outPrecise: 1;
			}
			if { outDelta != 0 } then {
				LinuxWindowState:pushEvent(w: w, kind: 3, a: effAxis, b: outDelta, c: outPrecise, d: 0);
				local Int is scSlot: if({ effAxis == 0 }, { LinuxWindowState:W_SCROLL_Y }, { LinuxWindowState:W_SCROLL_X });
				LinuxWindowState:setI(w: w, slot: scSlot, val: LinuxWindowState:getI(w: w, slot: scSlot) + outDelta);
			}
		}
		LinuxWindowInputCallbacks:clearAxisSlot(w: w, a: a);
	}

	local held Function is flushAxisFrame(Int is w){
		if { w == 0 } then { return; }
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_PINCH_ON_SURF) != 0 } then {
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SCROLL_REM_X_F64, val: 0);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SCROLL_REM_Y_F64, val: 0);
			LinuxWindowInputCallbacks:clearAxisSlot(w: w, a: 0);
			LinuxWindowInputCallbacks:clearAxisSlot(w: w, a: 1);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_AXIS_SOURCE, val: -1);
			return;
		}
		local Int is sm: LinuxWindowState:effectiveScaleMilli(w: w);
		if { sm <= 0 } then { sm: 1000; }
		LinuxWindowInputCallbacks:flushAxisSlot(w: w, a: 0, sm: sm);
		LinuxWindowInputCallbacks:flushAxisSlot(w: w, a: 1, sm: sm);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_AXIS_SOURCE, val: -1);
	}

	## `wl_pointer.axis`
	held Function is ptrAxis(Int is data, Int is ptr, Int is time, Int is axis, Int is val){
		local Int is a32: axis & 4294967295;
		if { data != 0 && a32 < 2 } then {
			local Int is v32: LinuxWindowState:signExtend32(v: val);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_AXIS_HAS_V0 + a32, val: 1);
			local Int is cur: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_AXIS_PEND_V0_F64 + a32);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_AXIS_PEND_V0_F64 + a32, val: cur + v32);
			if { LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SEAT_VERSION) < 5 } then {
				LinuxWindowInputCallbacks:flushAxisFrame(w: data);
			}
		}
	}

	## `wl_pointer.frame`
	held Function is ptrFrame(Int is data, Int is ptr){
		LinuxWindowInputCallbacks:flushAxisFrame(w: data);
	}

	## `wl_pointer.axis_source`
	held Function is ptrAxisSrc(Int is data, Int is ptr, Int is src){
		if { data != 0 } then { LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_AXIS_SOURCE, val: src & 4294967295); }
	}

	## `wl_pointer.axis_stop`
	held Function is ptrAxisStop(Int is data, Int is ptr, Int is time, Int is axis){
		if { data == 0 } then { return; }
		local Int is a32: axis & 4294967295;
		if { a32 == 0 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_SCROLL_REM_Y_F64, val: 0);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_WHEEL_REM_120_0, val: 0);
		} else if { a32 == 1 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_SCROLL_REM_X_F64, val: 0);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_WHEEL_REM_120_1, val: 0);
		}
	}

	## `wl_pointer.axis_discrete`
	held Function is ptrAxisDisc(Int is data, Int is ptr, Int is axis, Int is disc){
		local Int is a32: axis & 4294967295;
		if { data != 0 && a32 < 2 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_AXIS_HAS_DISC0 + a32, val: 1);
			local Int is cur: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_AXIS_PEND_DISC0 + a32);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_AXIS_PEND_DISC0 + a32, val: cur + LinuxWindowState:signExtend32(v: disc));
		}
	}

	## `wl_pointer.axis_value120`
	held Function is ptrAxisV120(Int is data, Int is ptr, Int is axis, Int is v120){
		local Int is a32: axis & 4294967295;
		if { data != 0 && a32 < 2 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_AXIS_HAS_V120_0 + a32, val: 1);
			local Int is cur: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_AXIS_PEND_V120_0 + a32);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_AXIS_PEND_V120_0 + a32, val: cur + LinuxWindowState:signExtend32(v: v120));
		}
	}

	## `wl_pointer.axis_relative_direction`
	held Function is ptrAxisRel(Int is data, Int is ptr, Int is axis, Int is dir){}

	## `wl_touch.down`
	held Function is touchDown(Int is data, Int is touch, Int is serial, Int is time, Int is surf, Int is id, Int is sx, Int is sy){
		if { data == 0 } then { return; }
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_LAST_INPUT_SERIAL, val: serial & 4294967295);
		if { surf == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SURFACE) } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_TOUCH_ON_SURF, val: 1);
			local Int is tx: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: sx));
			local Int is ty: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: sy));
			LinuxWindowState:pushEvent(w: data, kind: 6, a: LinuxWindowState:signExtend32(v: id), b: tx, c: ty, d: 0);
		}
	}

	## `wl_touch.up`
	held Function is touchUp(Int is data, Int is touch, Int is serial, Int is time, Int is id){
		if { data != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_TOUCH_ON_SURF) != 0 } then {
			LinuxWindowState:pushEvent(w: data, kind: 7, a: LinuxWindowState:signExtend32(v: id), b: 0, c: 0, d: 0);
		}
	}

	## `wl_touch.motion`
	held Function is touchMotion(Int is data, Int is touch, Int is time, Int is id, Int is sx, Int is sy){
		if { data != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_TOUCH_ON_SURF) != 0 } then {
			local Int is tx: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: sx));
			local Int is ty: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: sy));
			LinuxWindowState:pushEvent(w: data, kind: 8, a: LinuxWindowState:signExtend32(v: id), b: tx, c: ty, d: 0);
		}
	}

	## `wl_touch.frame`
	held Function is touchFrame(Int is data, Int is touch){}

	## `wl_touch.cancel`
	held Function is touchCancel(Int is data, Int is touch){
		if { data != 0 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_TOUCH_ON_SURF, val: 0);
			LinuxWindowState:pushEvent(w: data, kind: 9, a: 0, b: 0, c: 0, d: 0);
		}
	}

	## `wl_touch.shape`
	held Function is touchShape(Int is data, Int is touch, Int is id, Int is maj, Int is min){}

	## `wl_touch.orientation`
	held Function is touchOrientation(Int is data, Int is touch, Int is id, Int is ori){}

	## `zwp_pointer_gesture_pinch_v1.begin`
	held Function is pinchBegin(Int is data, Int is pinch, Int is serial, Int is time, Int is surf, Int is fingers){
		if { data == 0 } then { return; }
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_LAST_INPUT_SERIAL, val: serial & 4294967295);
		if { surf == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SURFACE) } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PINCH_ON_SURF, val: 1);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PINCH_DX_REM_F64, val: 0);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PINCH_DY_REM_F64, val: 0);
			LinuxWindowState:pushEvent(w: data, kind: 12, a: 0, b: 1000, c: fingers & 4294967295, d: 0);
		}
	}

	## `zwp_pointer_gesture_pinch_v1.update`
	held Function is pinchUpdate(Int is data, Int is pinch, Int is time, Int is dxF, Int is dyF, Int is scaleF, Int is rotF){
		if { data == 0 || LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PINCH_ON_SURF) == 0 } then { return; }
		local Int is sc32: LinuxWindowState:signExtend32(v: scaleF);
		local Int is scalePermille: if({ sc32 >= 0 }, { (sc32 * 1000 + 128) / 256 }, { (sc32 * 1000 - 128) / 256 });
		local Int is sm: LinuxWindowState:effectiveScaleMilli(w: data);
		if { sm <= 0 } then { sm: 1000; }
		local Int is fdx: LinuxWindowState:signExtend32(v: dxF) * sm + LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PINCH_DX_REM_F64);
		local Int is fdy: LinuxWindowState:signExtend32(v: dyF) * sm + LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PINCH_DY_REM_F64);
		local Int is dx: fdx / 256000;
		local Int is dy: fdy / 256000;
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PINCH_DX_REM_F64, val: fdx - dx * 256000);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PINCH_DY_REM_F64, val: fdy - dy * 256000);
		LinuxWindowState:pushEvent(w: data, kind: 12, a: 1, b: scalePermille, c: dx, d: dy);
	}

	## `zwp_pointer_gesture_pinch_v1.end`
	held Function is pinchEnd(Int is data, Int is pinch, Int is serial, Int is time, Int is cancelled){
		if { data != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PINCH_ON_SURF) != 0 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PINCH_ON_SURF, val: 0);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PINCH_DX_REM_F64, val: 0);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PINCH_DY_REM_F64, val: 0);
			LinuxWindowState:pushEvent(w: data, kind: 12, a: 2, b: 1000, c: LinuxWindowState:signExtend32(v: cancelled), d: 0);
		}
	}

	## Binds `zwp_pointer_gesture_pinch_v1` once both `pointer_gestures` and `pointer` exist.
	held Function is ensurePinchGesture(Int is w){
		if { w == 0 } then { return; }
		local Int is gest: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_POINTER_GESTURES);
		local Int is ptr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_POINTER);
		if { gest == 0 || ptr == 0 || LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_PINCH_GESTURE) != 0 } then { return; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is pinchIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_ZWP_PINCH);
		local Int is pg: DynLib:callVarI64(fMarshal, 5, gest as RawPtr, 1, pinchIface as RawPtr, 1, 0, 0 as RawPtr, ptr as RawPtr);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_PINCH_GESTURE, val: pg);
		if { pg != 0 } then {
			LinuxWindowState:proxyAddListener(proxy: pg, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_PINCH), data: w);
		}
	}

	## Binds `wl_data_device` once both `data_mgr` and `seat` exist.
	held Function is ensureDataDevice(Int is w){
		if { w == 0 } then { return; }
		local Int is dm: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_MGR);
		local Int is seat: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SEAT);
		local Int is ddIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_DATA_DEVICE);
		if { dm == 0 || seat == 0 || ddIface == 0 || LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_DEVICE) != 0 } then { return; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is v: LinuxWindowState:proxyVersion(proxy: dm);
		local Int is dd: DynLib:callVarI64(fMarshal, 5, dm as RawPtr, 1, ddIface as RawPtr, v, 0, 0 as RawPtr, seat as RawPtr);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DATA_DEVICE, val: dd);
		if { dd != 0 } then {
			LinuxWindowState:proxyAddListener(proxy: dd, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_DATA_DEVICE), data: w);
		}
	}

	## `wl_seat.capabilities`
	held Function is seatCaps(Int is data, Int is seat, Int is caps){
		if { data == 0 } then { return; }
		local Int is c32: caps & 4294967295;
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is sv: LinuxWindowState:proxyVersion(proxy: seat);
		local Int is ptrIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_POINTER);
		if { (c32 & 1) != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_POINTER) == 0 && ptrIface != 0 } then {
			local Int is p: DynLib:callVarI64(fMarshal, 5, seat as RawPtr, 0, ptrIface as RawPtr, sv, 0, 0 as RawPtr);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_POINTER, val: p);
			if { p != 0 } then {
				LinuxWindowState:proxyAddListener(proxy: p, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_POINTER), data: data);
				LinuxWindowInputCallbacks:ensurePinchGesture(w: data);
			}
		}
		local Int is kbIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_KEYBOARD);
		if { (c32 & 2) != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_KEYBOARD) == 0 && kbIface != 0 } then {
			local Int is k: DynLib:callVarI64(fMarshal, 5, seat as RawPtr, 1, kbIface as RawPtr, sv, 0, 0 as RawPtr);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_KEYBOARD, val: k);
			if { k != 0 } then {
				LinuxWindowState:proxyAddListener(proxy: k, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_KEYBOARD), data: data);
			}
		}
		local Int is tchIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_TOUCH);
		if { (c32 & 4) != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_TOUCH) == 0 && tchIface != 0 } then {
			local Int is t: DynLib:callVarI64(fMarshal, 5, seat as RawPtr, 2, tchIface as RawPtr, sv, 0, 0 as RawPtr);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_TOUCH, val: t);
			if { t != 0 } then {
				LinuxWindowState:proxyAddListener(proxy: t, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_TOUCH), data: data);
			}
		}
	}

	## `wl_seat.name`
	held Function is seatName(Int is data, Int is seat, Int is name){}

	## `wl_data_offer.offer`
	held Function is dataOfferOffer(Int is data, Int is offer, Int is mime){
		if { data == 0 || mime == 0 } then { return; }
		if { offer == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PENDING_OFFER) } then {
			if { LinuxWindowState:cstrEq(a: mime, b: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_UTF8)) } then {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PEND_HAS_UTF8, val: 1);
			} else if { LinuxWindowState:cstrEq(a: mime, b: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_PLAIN)) } then {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PEND_HAS_PLAIN, val: 1);
			} else if { LinuxWindowState:cstrEq(a: mime, b: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_UTF8_STR)) } then {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PEND_HAS_PLAIN, val: 1);
			} else if { LinuxWindowState:cstrEq(a: mime, b: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_URI_LIST)) } then {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PEND_HAS_URI, val: 1);
			}
		} else if { offer == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DND_OFFER) } then {
			if { LinuxWindowState:cstrEq(a: mime, b: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_URI_LIST)) } then {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_HAS_URI, val: 1);
			}
		}
	}

	## `wl_data_offer.source_actions`
	held Function is dataOfferSrcActions(Int is data, Int is offer, Int is actions){}

	## `wl_data_offer.action`
	held Function is dataOfferAction(Int is data, Int is offer, Int is action){}

	## `wl_data_device.data_offer`
	held Function is dataDevOffer(Int is data, Int is dev, Int is id){
		if { data == 0 || id == 0 } then { return; }
		local Int is pend: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PENDING_OFFER);
		local Int is cur: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_CURRENT_OFFER);
		local Int is dnd: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DND_OFFER);
		if { pend != 0 && pend != cur && pend != dnd } then { LinuxWindowState:proxyDestroy(proxy: pend); }
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PENDING_OFFER, val: id);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PEND_HAS_UTF8, val: 0);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PEND_HAS_PLAIN, val: 0);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PEND_HAS_URI, val: 0);
		LinuxWindowState:proxyAddListener(proxy: id, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_DATA_OFFER), data: data);
	}

	## `wl_data_device.enter`
	held Function is dataDevEnter(Int is data, Int is dev, Int is serial, Int is surf, Int is x, Int is y, Int is id){
		if { data == 0 } then {
			if { id != 0 } then { LinuxWindowState:proxyDestroy(proxy: id); }
			return;
		}
		local Int is oldDnd: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DND_OFFER);
		if { oldDnd != 0 && oldDnd != id } then { LinuxWindowState:proxyDestroy(proxy: oldDnd); }
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_OFFER, val: id);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_SERIAL, val: serial & 4294967295);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_X, val: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: x)));
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_Y, val: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: y)));
		if { id != 0 && id == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PENDING_OFFER) } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_HAS_URI, val: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PEND_HAS_URI));
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PENDING_OFFER, val: 0);
		} else {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_HAS_URI, val: 0);
		}
		if { id != 0 } then {
			local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
			local Int is ov: LinuxWindowState:proxyVersion(proxy: id);
			local Int is mime: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_URI_LIST);
			DynLib:callVarI64(fMarshal, 5, id as RawPtr, 0, 0 as RawPtr, ov, 0, serial & 4294967295, mime as RawPtr);
			if { ov >= 3 } then {
				DynLib:callVarI64(fMarshal, 5, id as RawPtr, 4, 0 as RawPtr, ov, 0, 7, 1);
			}
		}
	}

	## `wl_data_device.leave`
	held Function is dataDevLeave(Int is data, Int is dev){
		if { data == 0 } then { return; }
		local Int is dnd: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DND_OFFER);
		if { dnd != 0 } then {
			LinuxWindowState:proxyDestroy(proxy: dnd);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_OFFER, val: 0);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_HAS_URI, val: 0);
		}
	}

	## `wl_data_device.motion`
	held Function is dataDevMotion(Int is data, Int is dev, Int is time, Int is x, Int is y){
		if { data == 0 } then { return; }
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_X, val: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: x)));
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_Y, val: LinuxWindowState:scaleFixed(w: data, fixedVal: LinuxWindowState:signExtend32(v: y)));
		local Int is dnd: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DND_OFFER);
		if { dnd != 0 } then {
			local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
			local Int is ov: LinuxWindowState:proxyVersion(proxy: dnd);
			local Int is ser: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DND_SERIAL);
			local Int is mime: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_URI_LIST);
			DynLib:callVarI64(fMarshal, 5, dnd as RawPtr, 0, 0 as RawPtr, ov, 0, ser, mime as RawPtr);
		}
	}

	## Reads all bytes from pipe fd [rfd] into a newly allocated NUL-terminated buffer (`outLenPtr` receives byte length).
	held Function of Int is readPipeAll(Int is rfd, Int is outLenPtr){
		local Int is fRead: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_READ);
		if { fRead == 0 || rfd < 0 } then { return 0; }
		local Int is cap: 512;
		local Int is len: 0;
		local Int is buf: Mem:alloc(bytes: cap);
		if { buf == 0 } then { return 0; }
		local Boolean is reading: true;
		while { reading } {
			if { len + 1 >= cap } then {
				local Int is nextCap: cap * 2;
				local Int is nb: Mem:alloc(bytes: nextCap);
				if { nb == 0 } then {
					reading: false;
				} else {
					Mem:copy(dst: nb, src: buf, bytes: len);
					Mem:free(ptr: buf);
					buf: nb;
					cap: nextCap;
				}
			}
			if { reading } then {
				local Int is n: DynLib:callI64(fRead, rfd, (buf + len) as RawPtr, cap - 1 - len);
				if { n <= 0 } then { reading: false; } else { len: len + n; }
			}
		}
		Mem:storeByte(ptr: buf, byteOffset: len, val: 0);
		if { outLenPtr != 0 } then { Mem:storeI64(ptr: outLenPtr, byteOffset: 0, val: len); }
		return buf;
	}

	## `wl_data_device.drop`
	held Function is dataDevDrop(Int is data, Int is dev){
		if { data == 0 } then { return; }
		local Int is dnd: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DND_OFFER);
		if { dnd == 0 } then { return; }
		local Int is fPipe: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_PIPE);
		local Int is fClose: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_CLOSE);
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is fds: Mem:alloc(bytes: 8);
		if { fds != 0 && fPipe != 0 && DynLib:callI32(fPipe, fds as RawPtr) == 0 } then {
			local Int is rfd: Mem:loadS32(ptr: fds, byteOffset: 0);
			local Int is wfd: Mem:loadS32(ptr: fds, byteOffset: 4);
			local Int is ov: LinuxWindowState:proxyVersion(proxy: dnd);
			local Int is mime: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_URI_LIST);
			DynLib:callVarI64(fMarshal, 5, dnd as RawPtr, 1, 0 as RawPtr, ov, 0, mime as RawPtr, wfd);
			DynLib:callI32(fClose, wfd);
			LinuxWindowState:displayFlush(display: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DISPLAY));
			local Int is lenBox: Mem:alloc(bytes: 8);
			local Int is buf: LinuxWindowInputCallbacks:readPipeAll(rfd: rfd, outLenPtr: lenBox);
			if { buf != 0 } then {
				local Int is blen: if({ lenBox != 0 }, { Mem:loadI64(ptr: lenBox, byteOffset: 0) }, { 0 });
				LinuxWindowState:pushUriList(w: data, data: buf, len: blen);
				Mem:free(ptr: buf);
			}
			if { lenBox != 0 } then { Mem:free(ptr: lenBox); }
			DynLib:callI32(fClose, rfd);
			if { ov >= 3 } then {
				DynLib:callVarI64(fMarshal, 5, dnd as RawPtr, 3, 0 as RawPtr, ov, 0);
			}
		}
		if { fds != 0 } then { Mem:free(ptr: fds); }
		LinuxWindowState:proxyDestroy(proxy: dnd);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_OFFER, val: 0);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DND_HAS_URI, val: 0);
	}

	## `wl_data_device.selection`
	held Function is dataDevSelection(Int is data, Int is dev, Int is id){
		if { data == 0 } then { return; }
		local Int is cur: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_CURRENT_OFFER);
		if { cur != 0 && cur != id } then { LinuxWindowState:proxyDestroy(proxy: cur); }
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_CURRENT_OFFER, val: id);
		if { id != 0 && id == LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PENDING_OFFER) } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_OFFER_HAS_UTF8, val: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PEND_HAS_UTF8));
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_OFFER_HAS_PLAIN, val: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PEND_HAS_PLAIN));
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PENDING_OFFER, val: 0);
		} else {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_OFFER_HAS_UTF8, val: 0);
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_OFFER_HAS_PLAIN, val: 0);
		}
	}

	## `wl_data_source.target`
	held Function is dataSrcTarget(Int is data, Int is src, Int is mime){}

	## `wl_data_source.send`
	held Function is dataSrcSend(Int is data, Int is src, Int is mime, Int is fd){
		local Int is fd32: LinuxWindowState:signExtend32(v: fd);
		local Int is fWrite: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WRITE);
		local Int is fClose: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_CLOSE);
		if { data != 0 && fd32 >= 0 && fWrite != 0 } then {
			local Int is clip: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_CLIP_OUT);
			if { clip != 0 } then {
				local Int is len: Mem:cstrLen(cstrAddr: clip);
				local Int is off: 0;
				local Boolean is writing: true;
				while { writing && off < len } {
					local Int is n: DynLib:callI64(fWrite, fd32, (clip + off) as RawPtr, len - off);
					if { n <= 0 } then { writing: false; } else { off: off + n; }
				}
			}
		}
		if { fd32 >= 0 && fClose != 0 } then { DynLib:callI32(fClose, fd32); }
	}

	## `wl_data_source.cancelled`
	held Function is dataSrcCancelled(Int is data, Int is src){
		if { data != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DATA_SOURCE) == src } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DATA_SOURCE, val: 0);
		}
		if { src != 0 } then { LinuxWindowState:proxyDestroy(proxy: src); }
	}

	## `wl_data_source.dnd_drop_performed`
	held Function is dataSrcDndDrop(Int is data, Int is src){}

	## `wl_data_source.dnd_finished`
	held Function is dataSrcDndFin(Int is data, Int is src){}

	## `wl_data_source.action`
	held Function is dataSrcAction(Int is data, Int is src, Int is action){}
}
