#! Package base:sysabi:linux
#! Optional KWin D-Bus scripting bridge for always-on-top (`window.keepAbove`) on KDE Plasma Wayland.

Class is LinuxKWinAbove{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]]
	];

	held Int is DBUS_BUS_SESSION: 0;
	held Int is DBUS_TYPE_INVALID: 0;
	held Int is DBUS_TYPE_STRING: 115;
	held Int is DBUS_MESSAGE_TYPE_ERROR: 3;
	held Int is DBUS_TIMEOUT_MS: 2000;
	held Int is DBUS_ERROR_BYTES: 64;
	held Int is OPEN_WRITE_FLAGS: 577;
	held Int is FILE_MODE_0600: 384;

	# Flat 8-byte slot indices (32 slots = 256 bytes):
	held Int is S_CHECKED: 0;
	held Int is S_AVAIL: 1;
	held Int is S_CONN: 2;
	held Int is S_FN_ERR_INIT: 3;
	held Int is S_FN_ERR_FREE: 4;
	held Int is S_FN_BUS_GET: 5;
	held Int is S_FN_SET_EXIT: 6;
	held Int is S_FN_MSG_NEW: 7;
	held Int is S_FN_MSG_APPEND: 8;
	held Int is S_FN_MSG_TYPE: 9;
	held Int is S_FN_MSG_UNREF: 10;
	held Int is S_FN_SEND_BLOCK: 11;
	held Int is S_FN_GETPID: 12;
	held Int is S_FN_OPEN: 13;
	held Int is S_FN_WRITE: 14;
	held Int is S_FN_CLOSE: 15;
	held Int is S_STR_DEST: 16;
	held Int is S_STR_PATH: 17;
	held Int is S_STR_IFACE: 18;
	held Int is S_STR_M_LOADED: 19;
	held Int is S_STR_M_UNLOAD: 20;
	held Int is S_STR_M_LOAD: 21;
	held Int is S_STR_M_START: 22;
	held Int is S_STR_PROBE: 23;
	held Int is S_STR_JS_PRE: 24;
	held Int is S_STR_JS_MID: 25;
	held Int is S_STR_JS_TRUE: 26;
	held Int is S_STR_JS_FALSE: 27;
	held Int is S_STR_TMP_PRE: 28;
	held Int is S_STR_TMP_EXT: 29;
	held Int is S_STR_PLUG_PRE: 30;
	held Int is S_STR_CAP_PRE: 31;
	held Int is SLOT_BYTES: 256;

	held Int is statePtr: LinuxKWinAbove:allocState();

	local held Function of Int is allocState(){
		local Int is p: Mem:alloc(bytes: LinuxKWinAbove:SLOT_BYTES);
		if { p != 0 } then { Mem:set(dst: p, byteVal: 0, bytes: LinuxKWinAbove:SLOT_BYTES); }
		return p;
	}

	local held Function of Int is get(Int is slot){
		local Int is p: LinuxKWinAbove:statePtr;
		return if({ p != 0 }, { Mem:loadI64(ptr: p, byteOffset: slot * 8) }, { 0 });
	}

	local held Function is set(Int is slot, Int is val){
		local Int is p: LinuxKWinAbove:statePtr;
		if { p != 0 } then { Mem:storeI64(ptr: p, byteOffset: slot * 8, val: val); }
	}

	local Function of Int is dupCstr(String is s){
		local Int is obj: Mem:objToAddr(obj: s);
		local Int is src: if({ obj != 0 }, { Mem:loadI64(ptr: obj, byteOffset: 0) }, { 0 });
		if { src == 0 } then { return 0; }
		local Int is len: Mem:cstrLen(cstrAddr: src);
		local Int is dst: Mem:alloc(bytes: len + 1);
		if { dst == 0 } then { return 0; }
		if { len > 0 } then { Mem:copy(dst: dst, src: src, bytes: len); }
		Mem:storeByte(ptr: dst, byteOffset: len, val: 0);
		return dst;
	}

	local Function is initStrings(){
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_DEST, val: dupCstr(s: 'org.kde.KWin'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_PATH, val: dupCstr(s: '/Scripting'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_IFACE, val: dupCstr(s: 'org.kde.kwin.Scripting'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_M_LOADED, val: dupCstr(s: 'isScriptLoaded'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_M_UNLOAD, val: dupCstr(s: 'unloadScript'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_M_LOAD, val: dupCstr(s: 'loadScript'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_M_START, val: dupCstr(s: 'start'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_PROBE, val: dupCstr(s: 'spec_keep_above_probe'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_JS_PRE, val: dupCstr(s: 'var wl=workspace.windowList();for(var i=0;i<wl.length;i++){var w=wl[i];if(w.pid==='));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_JS_MID, val: dupCstr(s: '){w.keepAbove='));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_JS_TRUE, val: dupCstr(s: 'true;}}'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_JS_FALSE, val: dupCstr(s: 'false;}}'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_TMP_PRE, val: dupCstr(s: '/tmp/spec_kwin_above_'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_TMP_EXT, val: dupCstr(s: '.js'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_PLUG_PRE, val: dupCstr(s: 'spec_keep_above_'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_STR_CAP_PRE, val: dupCstr(s: '&&w.caption==="'));
	}

	local Function of Int is loadLibs(){
		local Int is dbus: DynLib:open(path: 'libdbus-1.so.3');
		if { dbus == 0 } then { dbus: DynLib:open(path: 'libdbus-1.so'); }
		if { dbus == 0 } then { return 0; }
		local Int is libc: DynLib:open(path: 'libc.so.6');
		if { libc == 0 } then { return 0; }
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_ERR_INIT, val: DynLib:sym(handle: dbus, name: 'dbus_error_init'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_ERR_FREE, val: DynLib:sym(handle: dbus, name: 'dbus_error_free'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_BUS_GET, val: DynLib:sym(handle: dbus, name: 'dbus_bus_get'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_SET_EXIT, val: DynLib:sym(handle: dbus, name: 'dbus_connection_set_exit_on_disconnect'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_MSG_NEW, val: DynLib:sym(handle: dbus, name: 'dbus_message_new_method_call'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_MSG_APPEND, val: DynLib:sym(handle: dbus, name: 'dbus_message_append_args'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_MSG_TYPE, val: DynLib:sym(handle: dbus, name: 'dbus_message_get_type'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_MSG_UNREF, val: DynLib:sym(handle: dbus, name: 'dbus_message_unref'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_SEND_BLOCK, val: DynLib:sym(handle: dbus, name: 'dbus_connection_send_with_reply_and_block'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_GETPID, val: DynLib:sym(handle: libc, name: 'getpid'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_OPEN, val: DynLib:sym(handle: libc, name: 'open'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_WRITE, val: DynLib:sym(handle: libc, name: 'write'));
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_FN_CLOSE, val: DynLib:sym(handle: libc, name: 'close'));
		local Int is s: 3;
		while { s <= 15 } {
			if { LinuxKWinAbove:get(slot: s) == 0 } then { return 0; }
			s: s + 1;
		}
		return 1;
	}

	local held Function of Int is callScripting(Int is methodPtr, Int is arg1Ptr, Int is arg2Ptr, Int is argCount){
		local Int is conn: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_CONN);
		if { conn == 0 || methodPtr == 0 } then { return 0; }
		local Int is fNew: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_MSG_NEW);
		local Int is fAppend: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_MSG_APPEND);
		local Int is fType: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_MSG_TYPE);
		local Int is fUnref: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_MSG_UNREF);
		local Int is fSend: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_SEND_BLOCK);
		local Int is fErrInit: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_ERR_INIT);
		local Int is fErrFree: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_ERR_FREE);
		local Int is msg: DynLib:callPtr(
			fNew,
			LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_DEST) as RawPtr,
			LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_PATH) as RawPtr,
			LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_IFACE) as RawPtr,
			methodPtr as RawPtr
		) as Int;
		if { msg == 0 } then { return 0; }
		local Int is slot: Mem:alloc(bytes: 16);
		if { slot == 0 } then {
			DynLib:callVoid(fUnref, msg as RawPtr);
			return 0;
		}
		if { argCount == 1 } then {
			Mem:storeI64(ptr: slot, byteOffset: 0, val: arg1Ptr);
			DynLib:callVarI64(fAppend, 4, msg as RawPtr, LinuxKWinAbove:DBUS_TYPE_STRING, slot as RawPtr, LinuxKWinAbove:DBUS_TYPE_INVALID);
		} else {
			if { argCount == 2 } then {
				Mem:storeI64(ptr: slot, byteOffset: 0, val: arg1Ptr);
				Mem:storeI64(ptr: slot, byteOffset: 8, val: arg2Ptr);
				DynLib:callVarI64(
					fAppend,
					6,
					msg as RawPtr,
					LinuxKWinAbove:DBUS_TYPE_STRING,
					slot as RawPtr,
					LinuxKWinAbove:DBUS_TYPE_STRING,
					(slot + 8) as RawPtr,
					LinuxKWinAbove:DBUS_TYPE_INVALID
				);
			}
		}
		Mem:free(ptr: slot);
		local Int is err: Mem:alloc(bytes: LinuxKWinAbove:DBUS_ERROR_BYTES);
		if { err == 0 } then {
			DynLib:callVoid(fUnref, msg as RawPtr);
			return 0;
		}
		Mem:set(dst: err, byteVal: 0, bytes: LinuxKWinAbove:DBUS_ERROR_BYTES);
		DynLib:callVoid(fErrInit, err as RawPtr);
		local Int is reply: DynLib:callPtr(fSend, conn as RawPtr, msg as RawPtr, LinuxKWinAbove:DBUS_TIMEOUT_MS, err as RawPtr) as Int;
		DynLib:callVoid(fUnref, msg as RawPtr);
		DynLib:callVoid(fErrFree, err as RawPtr);
		Mem:free(ptr: err);
		if { reply == 0 } then { return 0; }
		local Int is msgType: DynLib:callI32(fType, reply as RawPtr);
		DynLib:callVoid(fUnref, reply as RawPtr);
		return if({ msgType != LinuxKWinAbove:DBUS_MESSAGE_TYPE_ERROR }, { 1 }, { 0 });
	}

	local Function of Int is ensureInit(){
		if { LinuxKWinAbove:get(slot: LinuxKWinAbove:S_CHECKED) != 0 } then {
			return LinuxKWinAbove:get(slot: LinuxKWinAbove:S_AVAIL);
		}
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_CHECKED, val: 1);
		if { loadLibs() == 0 } then { return 0; }
		initStrings();
		local Int is err: Mem:alloc(bytes: LinuxKWinAbove:DBUS_ERROR_BYTES);
		if { err == 0 } then { return 0; }
		local Int is fErrInit: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_ERR_INIT);
		local Int is fErrFree: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_ERR_FREE);
		local Int is fBusGet: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_BUS_GET);
		local Int is fSetExit: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_SET_EXIT);
		Mem:set(dst: err, byteVal: 0, bytes: LinuxKWinAbove:DBUS_ERROR_BYTES);
		DynLib:callVoid(fErrInit, err as RawPtr);
		local Int is c: DynLib:callPtr(fBusGet, LinuxKWinAbove:DBUS_BUS_SESSION, err as RawPtr) as Int;
		DynLib:callVoid(fErrFree, err as RawPtr);
		Mem:free(ptr: err);
		if { c == 0 } then { return 0; }
		DynLib:callVoid(fSetExit, c as RawPtr, 0);
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_CONN, val: c);
		local Int is ok: LinuxKWinAbove:callScripting(
			methodPtr: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_M_LOADED),
			arg1Ptr: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_PROBE),
			arg2Ptr: 0,
			argCount: 1
		);
		LinuxKWinAbove:set(slot: LinuxKWinAbove:S_AVAIL, val: ok);
		return ok;
	}

	local held Function of Int is appendCstr(Int is dst, Int is pos, Int is cap, Int is src){
		if { src == 0 } then { return pos; }
		local Int is len: Mem:cstrLen(cstrAddr: src);
		if { len <= 0 || pos + len >= cap } then { return pos; }
		Mem:copy(dst: dst + pos, src: src, bytes: len);
		return pos + len;
	}

	local held Function of Int is appendInt(Int is dst, Int is pos, Int is cap, Int is val){
		local Int is tmp: Mem:alloc(bytes: 32);
		if { tmp == 0 } then { return pos; }
		local Int is n: 0;
		local Int is v: val;
		if { v == 0 } then {
			Mem:storeByte(ptr: tmp, byteOffset: 0, val: 48);
			n: 1;
		} else {
			while { v > 0 && n < 24 } {
				Mem:storeByte(ptr: tmp, byteOffset: n, val: 48 + (v % 10));
				v: v / 10;
				n: n + 1;
			}
		}
		local Int is i: n - 1;
		local Int is p: pos;
		while { i >= 0 && p + 1 < cap } {
			Mem:storeByte(ptr: dst, byteOffset: p, val: Mem:loadByte(ptr: tmp, byteOffset: i));
			p: p + 1;
			i: i - 1;
		}
		Mem:free(ptr: tmp);
		return p;
	}

	local held Function of Int is appendJsEscaped(Int is dst, Int is pos, Int is cap, Int is src){
		if { src == 0 } then { return pos; }
		local Int is len: Mem:cstrLen(cstrAddr: src);
		local Int is i: 0;
		local Int is p: pos;
		while { i < len && p + 2 < cap } {
			local Int is b: Mem:loadByte(ptr: src, byteOffset: i);
			if { b == 92 || b == 34 } then {
				Mem:storeByte(ptr: dst, byteOffset: p, val: 92);
				Mem:storeByte(ptr: dst, byteOffset: p + 1, val: b);
				p: p + 2;
			} else {
				if { b == 10 || b == 13 } then {
					Mem:storeByte(ptr: dst, byteOffset: p, val: 92);
					Mem:storeByte(ptr: dst, byteOffset: p + 1, val: if({ b == 10 }, { 110 }, { 114 }));
					p: p + 2;
				} else {
					Mem:storeByte(ptr: dst, byteOffset: p, val: b);
					p: p + 1;
				}
			}
			i: i + 1;
		}
		return p;
	}

	local held Function of Int is writeBuffer(Int is pathPtr, Int is buf, Int is len){
		local Int is fOpen: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_OPEN);
		local Int is fWrite: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_WRITE);
		local Int is fClose: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_CLOSE);
		local Int is fd: DynLib:callI32(fOpen, pathPtr as RawPtr, LinuxKWinAbove:OPEN_WRITE_FLAGS, LinuxKWinAbove:FILE_MODE_0600);
		if { fd < 0 } then { return 0; }
		local Int is written: DynLib:callI64(fWrite, fd, buf as RawPtr, len);
		DynLib:callI32(fClose, fd);
		return if({ written == len }, { 1 }, { 0 });
	}

	## Returns `1` when KWin D-Bus scripting (`org.kde.kwin.Scripting`) is available, else `0`.
	Function of Int is isAvailable(){
		return ensureInit();
	}

	## Sets KWin `window.keepAbove` for the current process's window matching [titlePtr] when available.
	## Returns `1` if applied through KWin D-Bus scripting, or `0` if unavailable or failed.
	Function of Int is setAlwaysOnTop(Int is titlePtr, Int is enabled){
		if { ensureInit() == 0 } then { return 0; }
		local Int is pid: DynLib:callI32(LinuxKWinAbove:get(slot: LinuxKWinAbove:S_FN_GETPID));
		if { pid <= 0 } then { return 0; }
		local Int is cap: 2048;
		local Int is buf: Mem:alloc(bytes: cap);
		local Int is path: Mem:alloc(bytes: 128);
		local Int is plug: Mem:alloc(bytes: 128);
		if { buf == 0 || path == 0 || plug == 0 } then {
			if { buf != 0 } then { Mem:free(ptr: buf); }
			if { path != 0 } then { Mem:free(ptr: path); }
			if { plug != 0 } then { Mem:free(ptr: plug); }
			return 0;
		}
		local Int is pos: LinuxKWinAbove:appendCstr(dst: buf, pos: 0, cap: cap, src: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_JS_PRE));
		pos: LinuxKWinAbove:appendInt(dst: buf, pos: pos, cap: cap, val: pid);
		if { titlePtr != 0 && Mem:cstrLen(cstrAddr: titlePtr) > 0 } then {
			pos: LinuxKWinAbove:appendCstr(dst: buf, pos: pos, cap: cap, src: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_CAP_PRE));
			pos: LinuxKWinAbove:appendJsEscaped(dst: buf, pos: pos, cap: cap, src: titlePtr);
			if { pos + 1 < cap } then {
				Mem:storeByte(ptr: buf, byteOffset: pos, val: 34);
				pos: pos + 1;
			}
		}
		pos: LinuxKWinAbove:appendCstr(dst: buf, pos: pos, cap: cap, src: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_JS_MID));
		local Int is tailSlot: if({ enabled != 0 }, { LinuxKWinAbove:S_STR_JS_TRUE }, { LinuxKWinAbove:S_STR_JS_FALSE });
		pos: LinuxKWinAbove:appendCstr(dst: buf, pos: pos, cap: cap, src: LinuxKWinAbove:get(slot: tailSlot));
		Mem:storeByte(ptr: buf, byteOffset: pos, val: 0);

		local Int is pp: LinuxKWinAbove:appendCstr(dst: path, pos: 0, cap: 128, src: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_TMP_PRE));
		pp: LinuxKWinAbove:appendInt(dst: path, pos: pp, cap: 128, val: pid);
		pp: LinuxKWinAbove:appendCstr(dst: path, pos: pp, cap: 128, src: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_TMP_EXT));
		Mem:storeByte(ptr: path, byteOffset: pp, val: 0);

		local Int is gp: LinuxKWinAbove:appendCstr(dst: plug, pos: 0, cap: 128, src: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_PLUG_PRE));
		gp: LinuxKWinAbove:appendInt(dst: plug, pos: gp, cap: 128, val: pid);
		Mem:storeByte(ptr: plug, byteOffset: gp, val: 0);

		local Int is wrote: LinuxKWinAbove:writeBuffer(pathPtr: path, buf: buf, len: pos);
		local Int is ok: 0;
		if { wrote != 0 } then {
			LinuxKWinAbove:callScripting(methodPtr: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_M_UNLOAD), arg1Ptr: plug, arg2Ptr: 0, argCount: 1);
			if { LinuxKWinAbove:callScripting(methodPtr: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_M_LOAD), arg1Ptr: path, arg2Ptr: plug, argCount: 2) != 0 } then {
				ok: LinuxKWinAbove:callScripting(methodPtr: LinuxKWinAbove:get(slot: LinuxKWinAbove:S_STR_M_START), arg1Ptr: 0, arg2Ptr: 0, argCount: 0);
			}
		}
		Mem:free(ptr: buf);
		Mem:free(ptr: path);
		Mem:free(ptr: plug);
		return ok;
	}
}
