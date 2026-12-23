#! Package base:sysabi:linux
#! Dynamic Wayland, xkbcommon, libdecor, and libc symbol/interface/listener table for [LinuxWindowAbi].

Class is LinuxWaylandRuntime{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'linux', [LinuxLibc, LinuxWindowLayout]]
	];

	# Flat 64-bit slot indices in `rtBuf` (160 slots = 1280 bytes):
	# Wayland client functions (0..12)
	held Int is FN_WL_DISPLAY_CONNECT: 0;
	held Int is FN_WL_DISPLAY_DISCONNECT: 1;
	held Int is FN_WL_DISPLAY_ROUNDTRIP: 2;
	held Int is FN_WL_DISPLAY_FLUSH: 3;
	held Int is FN_WL_DISPLAY_DISPATCH_PENDING: 4;
	held Int is FN_WL_DISPLAY_PREPARE_READ: 5;
	held Int is FN_WL_DISPLAY_READ_EVENTS: 6;
	held Int is FN_WL_DISPLAY_CANCEL_READ: 7;
	held Int is FN_WL_DISPLAY_GET_FD: 8;
	held Int is FN_WL_PROXY_MARSHAL_FLAGS: 9;
	held Int is FN_WL_PROXY_ADD_LISTENER: 10;
	held Int is FN_WL_PROXY_DESTROY: 11;
	held Int is FN_WL_PROXY_GET_VERSION: 12;

	# Core wl_interface* symbols from libwayland-client (13..27)
	held Int is IFACE_WL_REGISTRY: 13;
	held Int is IFACE_WL_COMPOSITOR: 14;
	held Int is IFACE_WL_SHM: 15;
	held Int is IFACE_WL_SHM_POOL: 16;
	held Int is IFACE_WL_BUFFER: 17;
	held Int is IFACE_WL_SURFACE: 18;
	held Int is IFACE_WL_SEAT: 19;
	held Int is IFACE_WL_KEYBOARD: 20;
	held Int is IFACE_WL_POINTER: 21;
	held Int is IFACE_WL_TOUCH: 22;
	held Int is IFACE_WL_DATA_DEVICE_MANAGER: 23;
	held Int is IFACE_WL_DATA_DEVICE: 24;
	held Int is IFACE_WL_DATA_SOURCE: 25;
	held Int is IFACE_WL_DATA_OFFER: 26;
	held Int is IFACE_WL_OUTPUT: 27;

	# xkbcommon functions (28..37)
	held Int is FN_XKB_CONTEXT_NEW: 28;
	held Int is FN_XKB_CONTEXT_UNREF: 29;
	held Int is FN_XKB_KEYMAP_NEW_FROM_STRING: 30;
	held Int is FN_XKB_KEYMAP_UNREF: 31;
	held Int is FN_XKB_STATE_NEW: 32;
	held Int is FN_XKB_STATE_UNREF: 33;
	held Int is FN_XKB_STATE_UPDATE_MASK: 34;
	held Int is FN_XKB_STATE_KEY_GET_ONE_SYM: 35;
	held Int is FN_XKB_STATE_KEY_GET_UTF8: 36;
	held Int is FN_XKB_STATE_MOD_NAME_IS_ACTIVE: 37;

	# libdecor functions (38..52)
	held Int is FN_LIBDECOR_NEW: 38;
	held Int is FN_LIBDECOR_UNREF: 39;
	held Int is FN_LIBDECOR_DECORATE: 40;
	held Int is FN_LIBDECOR_FRAME_UNREF: 41;
	held Int is FN_LIBDECOR_FRAME_SET_TITLE: 42;
	held Int is FN_LIBDECOR_FRAME_SET_APP_ID: 43;
	held Int is FN_LIBDECOR_FRAME_SET_VISIBILITY: 44;
	held Int is FN_LIBDECOR_FRAME_MAP: 45;
	held Int is FN_LIBDECOR_FRAME_COMMIT: 46;
	held Int is FN_LIBDECOR_FRAME_MOVE: 47;
	held Int is FN_LIBDECOR_FRAME_GET_XDG_TOPLEVEL: 48;
	held Int is FN_LIBDECOR_DISPATCH: 49;
	held Int is FN_LIBDECOR_STATE_NEW: 50;
	held Int is FN_LIBDECOR_STATE_FREE: 51;
	held Int is FN_LIBDECOR_CFG_GET_CONTENT_SIZE: 52;

	# libc functions (53..64)
	held Int is FN_MMAP: 53;
	held Int is FN_MUNMAP: 54;
	held Int is FN_MKSTEMP: 55;
	held Int is FN_UNLINK: 56;
	held Int is FN_FTRUNCATE: 57;
	held Int is FN_POSIX_FALLOCATE: 58;
	held Int is FN_CLOSE: 59;
	held Int is FN_PIPE: 60;
	held Int is FN_READ: 61;
	held Int is FN_WRITE: 62;
	held Int is FN_POLL: 63;
	held Int is FN_GETENV: 64;

	# Custom protocol wl_interface* defs (65..79)
	held Int is IFACE_XDG_WM_BASE: 65;
	held Int is IFACE_XDG_SURFACE: 66;
	held Int is IFACE_XDG_TOPLEVEL: 67;
	held Int is IFACE_ZXDG_DECO_MGR: 68;
	held Int is IFACE_ZXDG_DECO: 69;
	held Int is IFACE_WP_CURSOR_MGR: 70;
	held Int is IFACE_WP_CURSOR_DEV: 71;
	held Int is IFACE_XDG_ICON_MGR: 72;
	held Int is IFACE_XDG_ICON: 73;
	held Int is IFACE_WP_FRAC_MGR: 74;
	held Int is IFACE_WP_FRAC_SCALE: 75;
	held Int is IFACE_WP_VIEWPORTER: 76;
	held Int is IFACE_WP_VIEWPORT: 77;
	held Int is IFACE_ZWP_GESTURES: 78;
	held Int is IFACE_ZWP_PINCH: 79;

	# Listener vtables (80..97)
	held Int is LST_REGISTRY: 80;
	held Int is LST_SEAT: 81;
	held Int is LST_KEYBOARD: 82;
	held Int is LST_POINTER: 83;
	held Int is LST_TOUCH: 84;
	held Int is LST_PINCH: 85;
	held Int is LST_DATA_OFFER: 86;
	held Int is LST_DATA_DEVICE: 87;
	held Int is LST_DATA_SOURCE: 88;
	held Int is LST_OUTPUT: 89;
	held Int is LST_SURFACE: 90;
	held Int is LST_FRAC_SCALE: 91;
	held Int is LST_XDG_WM_BASE: 92;
	held Int is LST_XDG_SURFACE: 93;
	held Int is LST_XDG_TOPLEVEL: 94;
	held Int is LST_ZXDG_DECO: 95;
	held Int is LST_LIBDECOR: 96;
	held Int is LST_LIBDECOR_FRAME: 97;

	# Shared static C-string constants & flags (98..131)
	held Int is STR_MIME_UTF8: 98;
	held Int is STR_MIME_PLAIN: 99;
	held Int is STR_MIME_UTF8_STR: 100;
	held Int is STR_MIME_URI_LIST: 101;
	held Int is STR_MOD_SHIFT: 102;
	held Int is STR_MOD_CTRL: 103;
	held Int is STR_MOD_MOD1: 104;
	held Int is STR_MOD_MOD4: 105;
	held Int is STR_ENV_SPEC_SCALE: 106;
	held Int is STR_ENV_GDK_SCALE: 107;
	held Int is STR_ENV_QT_SCALE: 108;
	held Int is STR_DEFAULT_APP_ID: 109;
	held Int is STR_DEFAULT_TITLE: 110;
	held Int is FLAG_PHYSICAL_DPI: 111;
	held Int is FLAG_LIBS_LOADED: 112;
	held Int is FLAG_LIBS_OK: 113;
	held Int is FLAG_DECOR_LOADED: 114;
	held Int is FLAG_DECOR_OK: 115;
	held Int is FLAG_LISTENERS_INSTALLED: 116;
	held Int is STR_SHM_TMPL: 117;
	held Int is STR_FILE_PREFIX: 118;
	held Int is STR_LOCALHOST_PREFIX: 119;
	held Int is STR_IF_COMPOSITOR: 120;
	held Int is STR_IF_SHM: 121;
	held Int is STR_IF_SEAT: 122;
	held Int is STR_IF_DATA_MGR: 123;
	held Int is STR_IF_OUTPUT: 124;
	held Int is STR_IF_XDG_WM_BASE: 125;
	held Int is STR_IF_DECO_MGR: 126;
	held Int is STR_IF_CURSOR_MGR: 127;
	held Int is STR_IF_ICON_MGR: 128;
	held Int is STR_IF_FRAC_MGR: 129;
	held Int is STR_IF_VIEWPORTER: 130;
	held Int is STR_IF_GESTURES: 131;

	held Int is rtBuf: LinuxWaylandRuntime:allocRtBuf();
	held LinuxWaylandRuntime is shared: ();

	SpinLock is initLock: ();

	local held Function of Int is allocRtBuf(){
		local Int is p: Mem:alloc(bytes: 1280);
		if { p != 0 } then { Mem:set(dst: p, byteVal: 0, bytes: 1280); }
		return p;
	}

	## Returns the 64-bit value stored at [slot] in the flat runtime table.
	held Function of Int is get(Int is slot){
		local Int is b: LinuxWaylandRuntime:rtBuf;
		if { b == 0 } then { return 0; }
		return Mem:loadI64(ptr: b, byteOffset: slot * 8);
	}

	## Stores [val] at [slot] in the flat runtime table.
	held Function is set(Int is slot, Int is val){
		local Int is b: LinuxWaylandRuntime:rtBuf;
		if { b != 0 } then { Mem:storeI64(ptr: b, byteOffset: slot * 8, val: val); }
	}

	local Function of Int is dupCstr(String is s){
		local Int is len: s:byteLength();
		local Int is p: Mem:alloc(bytes: len + 1);
		if { p == 0 } then { return 0; }
		if { len > 0 } then {
			Mem:copy(dst: p, src: LinuxLibc:shared:cstrOf(s: s), bytes: len);
		}
		Mem:storeByte(ptr: p, byteOffset: len, val: 0);
		return p;
	}

	local Function is writeMsg(Int is arr, Int is idx, String is name, String is sig, Int is typesPtr){
		local Int is off: idx * 24;
		Mem:storeI64(ptr: arr, byteOffset: off, val: dupCstr(s: name));
		Mem:storeI64(ptr: arr, byteOffset: off + 8, val: dupCstr(s: sig));
		Mem:storeI64(ptr: arr, byteOffset: off + 16, val: typesPtr);
	}

	local Function of Int is makeIface(String is name, Int is version, Int is reqCount, Int is reqs, Int is evtCount, Int is evts){
		local Int is p: Mem:alloc(bytes: 40);
		if { p == 0 } then { return 0; }
		Mem:set(dst: p, byteVal: 0, bytes: 40);
		Mem:storeI64(ptr: p, byteOffset: 0, val: dupCstr(s: name));
		Mem:storeI32(ptr: p, byteOffset: 8, val: version);
		Mem:storeI32(ptr: p, byteOffset: 12, val: reqCount);
		Mem:storeI64(ptr: p, byteOffset: 16, val: reqs);
		Mem:storeI32(ptr: p, byteOffset: 24, val: evtCount);
		Mem:storeI64(ptr: p, byteOffset: 32, val: evts);
		return p;
	}

	local Function of Int is allocTypes(Int is count){
		local Int is p: Mem:alloc(bytes: count * 8);
		if { p != 0 } then { Mem:set(dst: p, byteVal: 0, bytes: count * 8); }
		return p;
	}

	local Function is initStaticStrings(){
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_MIME_UTF8, val: dupCstr(s: 'text/plain;charset=utf-8'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_MIME_PLAIN, val: dupCstr(s: 'text/plain'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_MIME_UTF8_STR, val: dupCstr(s: 'UTF8_STRING'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_MIME_URI_LIST, val: dupCstr(s: 'text/uri-list'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_MOD_SHIFT, val: dupCstr(s: 'Shift'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_MOD_CTRL, val: dupCstr(s: 'Control'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_MOD_MOD1, val: dupCstr(s: 'Mod1'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_MOD_MOD4, val: dupCstr(s: 'Mod4'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_ENV_SPEC_SCALE, val: dupCstr(s: 'SPEC_UI_SCALE'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_ENV_GDK_SCALE, val: dupCstr(s: 'GDK_SCALE'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_ENV_QT_SCALE, val: dupCstr(s: 'QT_SCALE_FACTOR'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_DEFAULT_APP_ID, val: dupCstr(s: 'spec.suit'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_DEFAULT_TITLE, val: dupCstr(s: 'Suit'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_SHM_TMPL, val: dupCstr(s: '/tmp/spec_suit_shm_XXXXXX'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_FILE_PREFIX, val: dupCstr(s: 'file://'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_LOCALHOST_PREFIX, val: dupCstr(s: 'localhost/'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_COMPOSITOR, val: dupCstr(s: 'wl_compositor'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_SHM, val: dupCstr(s: 'wl_shm'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_SEAT, val: dupCstr(s: 'wl_seat'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_DATA_MGR, val: dupCstr(s: 'wl_data_device_manager'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_OUTPUT, val: dupCstr(s: 'wl_output'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_XDG_WM_BASE, val: dupCstr(s: 'xdg_wm_base'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_DECO_MGR, val: dupCstr(s: 'zxdg_decoration_manager_v1'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_CURSOR_MGR, val: dupCstr(s: 'wp_cursor_shape_manager_v1'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_ICON_MGR, val: dupCstr(s: 'xdg_toplevel_icon_manager_v1'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_FRAC_MGR, val: dupCstr(s: 'wp_fractional_scale_manager_v1'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_VIEWPORTER, val: dupCstr(s: 'wp_viewporter'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:STR_IF_GESTURES, val: dupCstr(s: 'zwp_pointer_gestures_v1'));
	}

	local Function is initXdgInterfaces(Int is nullTypes){
		local Int is xdgSurfTypes: allocTypes(count: 2);
		local Int is xdgTopTypes: allocTypes(count: 1);
		local Int is zxdgDecoTypes: allocTypes(count: 2);

		local Int is wmReqs: Mem:alloc(bytes: 4 * 24);
		writeMsg(arr: wmReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: wmReqs, idx: 1, name: 'create_positioner', sig: 'n', typesPtr: nullTypes);
		writeMsg(arr: wmReqs, idx: 2, name: 'get_xdg_surface', sig: 'no', typesPtr: xdgSurfTypes);
		writeMsg(arr: wmReqs, idx: 3, name: 'pong', sig: 'u', typesPtr: nullTypes);
		local Int is wmEvts: Mem:alloc(bytes: 24);
		writeMsg(arr: wmEvts, idx: 0, name: 'ping', sig: 'u', typesPtr: nullTypes);
		local Int is xdgWmIface: makeIface(name: 'xdg_wm_base', version: 1, reqCount: 4, reqs: wmReqs, evtCount: 1, evts: wmEvts);

		local Int is xsReqs: Mem:alloc(bytes: 5 * 24);
		writeMsg(arr: xsReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: xsReqs, idx: 1, name: 'get_toplevel', sig: 'n', typesPtr: xdgTopTypes);
		writeMsg(arr: xsReqs, idx: 2, name: 'get_popup', sig: 'n?oo', typesPtr: nullTypes);
		writeMsg(arr: xsReqs, idx: 3, name: 'set_window_geometry', sig: 'iiii', typesPtr: nullTypes);
		writeMsg(arr: xsReqs, idx: 4, name: 'ack_configure', sig: 'u', typesPtr: nullTypes);
		local Int is xsEvts: Mem:alloc(bytes: 24);
		writeMsg(arr: xsEvts, idx: 0, name: 'configure', sig: 'u', typesPtr: nullTypes);
		local Int is xdgSurfIface: makeIface(name: 'xdg_surface', version: 1, reqCount: 5, reqs: xsReqs, evtCount: 1, evts: xsEvts);

		local Int is xtReqs: Mem:alloc(bytes: 14 * 24);
		writeMsg(arr: xtReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 1, name: 'set_parent', sig: '?o', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 2, name: 'set_title', sig: 's', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 3, name: 'set_app_id', sig: 's', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 4, name: 'show_window_menu', sig: 'ouii', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 5, name: 'move', sig: 'ou', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 6, name: 'resize', sig: 'ouu', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 7, name: 'set_max_size', sig: 'ii', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 8, name: 'set_min_size', sig: 'ii', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 9, name: 'set_maximized', sig: '', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 10, name: 'unset_maximized', sig: '', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 11, name: 'set_fullscreen', sig: '?o', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 12, name: 'unset_fullscreen', sig: '', typesPtr: nullTypes);
		writeMsg(arr: xtReqs, idx: 13, name: 'set_minimized', sig: '', typesPtr: nullTypes);
		local Int is xtEvts: Mem:alloc(bytes: 4 * 24);
		writeMsg(arr: xtEvts, idx: 0, name: 'configure', sig: 'iia', typesPtr: nullTypes);
		writeMsg(arr: xtEvts, idx: 1, name: 'close', sig: '', typesPtr: nullTypes);
		writeMsg(arr: xtEvts, idx: 2, name: 'configure_bounds', sig: 'ii', typesPtr: nullTypes);
		writeMsg(arr: xtEvts, idx: 3, name: 'wm_capabilities', sig: 'a', typesPtr: nullTypes);
		local Int is xdgTopIface: makeIface(name: 'xdg_toplevel', version: 1, reqCount: 14, reqs: xtReqs, evtCount: 4, evts: xtEvts);

		local Int is dmReqs: Mem:alloc(bytes: 2 * 24);
		writeMsg(arr: dmReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: dmReqs, idx: 1, name: 'get_toplevel_decoration', sig: 'no', typesPtr: zxdgDecoTypes);
		local Int is decoMgrIface: makeIface(name: 'zxdg_decoration_manager_v1', version: 1, reqCount: 2, reqs: dmReqs, evtCount: 0, evts: 0);

		local Int is dReqs: Mem:alloc(bytes: 3 * 24);
		writeMsg(arr: dReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: dReqs, idx: 1, name: 'set_mode', sig: 'u', typesPtr: nullTypes);
		writeMsg(arr: dReqs, idx: 2, name: 'unset_mode', sig: '', typesPtr: nullTypes);
		local Int is dEvts: Mem:alloc(bytes: 24);
		writeMsg(arr: dEvts, idx: 0, name: 'configure', sig: 'u', typesPtr: nullTypes);
		local Int is decoIface: makeIface(name: 'zxdg_toplevel_decoration_v1', version: 1, reqCount: 3, reqs: dReqs, evtCount: 1, evts: dEvts);

		Mem:storeI64(ptr: xdgSurfTypes, byteOffset: 0, val: xdgSurfIface);
		Mem:storeI64(ptr: xdgSurfTypes, byteOffset: 8, val: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SURFACE));
		Mem:storeI64(ptr: xdgTopTypes, byteOffset: 0, val: xdgTopIface);
		Mem:storeI64(ptr: zxdgDecoTypes, byteOffset: 0, val: decoIface);
		Mem:storeI64(ptr: zxdgDecoTypes, byteOffset: 8, val: xdgTopIface);

		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_XDG_WM_BASE, val: xdgWmIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_XDG_SURFACE, val: xdgSurfIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_XDG_TOPLEVEL, val: xdgTopIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_ZXDG_DECO_MGR, val: decoMgrIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_ZXDG_DECO, val: decoIface);
	}

	local Function is initExtensionInterfaces(Int is nullTypes){
		local Int is curDevTypes: allocTypes(count: 2);
		local Int is cmReqs: Mem:alloc(bytes: 3 * 24);
		writeMsg(arr: cmReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: cmReqs, idx: 1, name: 'get_pointer', sig: 'no', typesPtr: curDevTypes);
		writeMsg(arr: cmReqs, idx: 2, name: 'get_tablet_tool_v2', sig: 'no', typesPtr: nullTypes);
		local Int is curMgrIface: makeIface(name: 'wp_cursor_shape_manager_v1', version: 1, reqCount: 3, reqs: cmReqs, evtCount: 0, evts: 0);
		local Int is cdReqs: Mem:alloc(bytes: 2 * 24);
		writeMsg(arr: cdReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: cdReqs, idx: 1, name: 'set_shape', sig: 'uu', typesPtr: nullTypes);
		local Int is curDevIface: makeIface(name: 'wp_cursor_shape_device_v1', version: 1, reqCount: 2, reqs: cdReqs, evtCount: 0, evts: 0);
		Mem:storeI64(ptr: curDevTypes, byteOffset: 0, val: curDevIface);
		Mem:storeI64(ptr: curDevTypes, byteOffset: 8, val: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_POINTER));

		local Int is iconCreateTypes: allocTypes(count: 1);
		local Int is iconSetTypes: allocTypes(count: 2);
		local Int is iconBufTypes: allocTypes(count: 2);
		local Int is imReqs: Mem:alloc(bytes: 3 * 24);
		writeMsg(arr: imReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: imReqs, idx: 1, name: 'create_icon', sig: 'n', typesPtr: iconCreateTypes);
		writeMsg(arr: imReqs, idx: 2, name: 'set_icon', sig: 'oo', typesPtr: iconSetTypes);
		local Int is imEvts: Mem:alloc(bytes: 2 * 24);
		writeMsg(arr: imEvts, idx: 0, name: 'icon_size', sig: 'i', typesPtr: nullTypes);
		writeMsg(arr: imEvts, idx: 1, name: 'done', sig: '', typesPtr: nullTypes);
		local Int is iconMgrIface: makeIface(name: 'xdg_toplevel_icon_manager_v1', version: 1, reqCount: 3, reqs: imReqs, evtCount: 2, evts: imEvts);
		local Int is icReqs: Mem:alloc(bytes: 3 * 24);
		writeMsg(arr: icReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: icReqs, idx: 1, name: 'set_name', sig: 's', typesPtr: nullTypes);
		writeMsg(arr: icReqs, idx: 2, name: 'add_buffer', sig: 'oi', typesPtr: iconBufTypes);
		local Int is iconIface: makeIface(name: 'xdg_toplevel_icon_v1', version: 1, reqCount: 3, reqs: icReqs, evtCount: 0, evts: 0);
		Mem:storeI64(ptr: iconCreateTypes, byteOffset: 0, val: iconIface);
		Mem:storeI64(ptr: iconSetTypes, byteOffset: 0, val: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_XDG_TOPLEVEL));
		Mem:storeI64(ptr: iconSetTypes, byteOffset: 8, val: iconIface);
		Mem:storeI64(ptr: iconBufTypes, byteOffset: 0, val: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_BUFFER));

		local Int is fracGetTypes: allocTypes(count: 2);
		local Int is fmReqs: Mem:alloc(bytes: 2 * 24);
		writeMsg(arr: fmReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: fmReqs, idx: 1, name: 'get_fractional_scale', sig: 'no', typesPtr: fracGetTypes);
		local Int is fracMgrIface: makeIface(name: 'wp_fractional_scale_manager_v1', version: 1, reqCount: 2, reqs: fmReqs, evtCount: 0, evts: 0);
		local Int is fsReqs: Mem:alloc(bytes: 24);
		writeMsg(arr: fsReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		local Int is fsEvts: Mem:alloc(bytes: 24);
		writeMsg(arr: fsEvts, idx: 0, name: 'preferred_scale', sig: 'u', typesPtr: nullTypes);
		local Int is fracScaleIface: makeIface(name: 'wp_fractional_scale_v1', version: 1, reqCount: 1, reqs: fsReqs, evtCount: 1, evts: fsEvts);
		Mem:storeI64(ptr: fracGetTypes, byteOffset: 0, val: fracScaleIface);
		Mem:storeI64(ptr: fracGetTypes, byteOffset: 8, val: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SURFACE));

		local Int is vpSurfTypes: allocTypes(count: 2);
		local Int is vpmReqs: Mem:alloc(bytes: 2 * 24);
		writeMsg(arr: vpmReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: vpmReqs, idx: 1, name: 'get_viewport', sig: 'no', typesPtr: vpSurfTypes);
		local Int is vpMgrIface: makeIface(name: 'wp_viewporter', version: 1, reqCount: 2, reqs: vpmReqs, evtCount: 0, evts: 0);
		local Int is vpReqs: Mem:alloc(bytes: 3 * 24);
		writeMsg(arr: vpReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		writeMsg(arr: vpReqs, idx: 1, name: 'set_source', sig: 'ffff', typesPtr: nullTypes);
		writeMsg(arr: vpReqs, idx: 2, name: 'set_destination', sig: 'ii', typesPtr: nullTypes);
		local Int is vpIface: makeIface(name: 'wp_viewport', version: 1, reqCount: 3, reqs: vpReqs, evtCount: 0, evts: 0);
		Mem:storeI64(ptr: vpSurfTypes, byteOffset: 0, val: vpIface);
		Mem:storeI64(ptr: vpSurfTypes, byteOffset: 8, val: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SURFACE));

		local Int is pinchTypes: allocTypes(count: 2);
		local Int is swipeTypes: allocTypes(count: 2);
		local Int is holdTypes: allocTypes(count: 2);
		local Int is gReqs: Mem:alloc(bytes: 4 * 24);
		writeMsg(arr: gReqs, idx: 0, name: 'get_swipe_gesture', sig: 'no', typesPtr: swipeTypes);
		writeMsg(arr: gReqs, idx: 1, name: 'get_pinch_gesture', sig: 'no', typesPtr: pinchTypes);
		writeMsg(arr: gReqs, idx: 2, name: 'release', sig: '', typesPtr: nullTypes);
		writeMsg(arr: gReqs, idx: 3, name: 'get_hold_gesture', sig: 'no', typesPtr: holdTypes);
		local Int is gestIface: makeIface(name: 'zwp_pointer_gestures_v1', version: 3, reqCount: 4, reqs: gReqs, evtCount: 0, evts: 0);
		local Int is pReqs: Mem:alloc(bytes: 24);
		writeMsg(arr: pReqs, idx: 0, name: 'destroy', sig: '', typesPtr: nullTypes);
		local Int is pEvts: Mem:alloc(bytes: 3 * 24);
		writeMsg(arr: pEvts, idx: 0, name: 'begin', sig: 'uuou', typesPtr: nullTypes);
		writeMsg(arr: pEvts, idx: 1, name: 'update', sig: 'uffff', typesPtr: nullTypes);
		writeMsg(arr: pEvts, idx: 2, name: 'end', sig: 'uui', typesPtr: nullTypes);
		local Int is pinchIface: makeIface(name: 'zwp_pointer_gesture_pinch_v1', version: 1, reqCount: 1, reqs: pReqs, evtCount: 3, evts: pEvts);
		Mem:storeI64(ptr: pinchTypes, byteOffset: 0, val: pinchIface);
		Mem:storeI64(ptr: pinchTypes, byteOffset: 8, val: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_POINTER));

		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WP_CURSOR_MGR, val: curMgrIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WP_CURSOR_DEV, val: curDevIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_XDG_ICON_MGR, val: iconMgrIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_XDG_ICON, val: iconIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WP_FRAC_MGR, val: fracMgrIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WP_FRAC_SCALE, val: fracScaleIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WP_VIEWPORTER, val: vpMgrIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WP_VIEWPORT, val: vpIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_ZWP_GESTURES, val: gestIface);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_ZWP_PINCH, val: pinchIface);
	}

	local Function is loadWaylandSymbols(Int is wl){
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_CONNECT, val: DynLib:sym(handle: wl, name: 'wl_display_connect'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_DISCONNECT, val: DynLib:sym(handle: wl, name: 'wl_display_disconnect'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_ROUNDTRIP, val: DynLib:sym(handle: wl, name: 'wl_display_roundtrip'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_FLUSH, val: DynLib:sym(handle: wl, name: 'wl_display_flush'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_DISPATCH_PENDING, val: DynLib:sym(handle: wl, name: 'wl_display_dispatch_pending'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_PREPARE_READ, val: DynLib:sym(handle: wl, name: 'wl_display_prepare_read'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_READ_EVENTS, val: DynLib:sym(handle: wl, name: 'wl_display_read_events'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_CANCEL_READ, val: DynLib:sym(handle: wl, name: 'wl_display_cancel_read'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_GET_FD, val: DynLib:sym(handle: wl, name: 'wl_display_get_fd'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS, val: DynLib:sym(handle: wl, name: 'wl_proxy_marshal_flags'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_PROXY_ADD_LISTENER, val: DynLib:sym(handle: wl, name: 'wl_proxy_add_listener'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_PROXY_DESTROY, val: DynLib:sym(handle: wl, name: 'wl_proxy_destroy'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WL_PROXY_GET_VERSION, val: DynLib:sym(handle: wl, name: 'wl_proxy_get_version'));

		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_REGISTRY, val: DynLib:sym(handle: wl, name: 'wl_registry_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_COMPOSITOR, val: DynLib:sym(handle: wl, name: 'wl_compositor_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_SHM, val: DynLib:sym(handle: wl, name: 'wl_shm_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_SHM_POOL, val: DynLib:sym(handle: wl, name: 'wl_shm_pool_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_BUFFER, val: DynLib:sym(handle: wl, name: 'wl_buffer_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_SURFACE, val: DynLib:sym(handle: wl, name: 'wl_surface_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_SEAT, val: DynLib:sym(handle: wl, name: 'wl_seat_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_KEYBOARD, val: DynLib:sym(handle: wl, name: 'wl_keyboard_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_POINTER, val: DynLib:sym(handle: wl, name: 'wl_pointer_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_TOUCH, val: DynLib:sym(handle: wl, name: 'wl_touch_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_DATA_DEVICE_MANAGER, val: DynLib:sym(handle: wl, name: 'wl_data_device_manager_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_DATA_DEVICE, val: DynLib:sym(handle: wl, name: 'wl_data_device_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_DATA_SOURCE, val: DynLib:sym(handle: wl, name: 'wl_data_source_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_DATA_OFFER, val: DynLib:sym(handle: wl, name: 'wl_data_offer_interface'));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:IFACE_WL_OUTPUT, val: DynLib:sym(handle: wl, name: 'wl_output_interface'));
	}

	local Function is loadLibcAndXkb(){
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_MMAP, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_MMAP));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_MUNMAP, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_MUNMAP));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_MKSTEMP, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_MKSTEMP));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_UNLINK, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_UNLINK));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_FTRUNCATE, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_FTRUNCATE));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_POSIX_FALLOCATE, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_POSIX_FALLOCATE));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_CLOSE, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_CLOSE));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_PIPE, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_PIPE));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_READ, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_READ));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_WRITE, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_WRITE));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_POLL, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_POLL));
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_GETENV, val: LinuxLibc:shared:sym(name: LinuxWindowLayout:SYM_GETENV));

		local Int is xkb: DynLib:open(path: 'libxkbcommon.so.0');
		if { xkb != 0 } then {
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_CONTEXT_NEW, val: DynLib:sym(handle: xkb, name: 'xkb_context_new'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_CONTEXT_UNREF, val: DynLib:sym(handle: xkb, name: 'xkb_context_unref'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_KEYMAP_NEW_FROM_STRING, val: DynLib:sym(handle: xkb, name: 'xkb_keymap_new_from_string'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_KEYMAP_UNREF, val: DynLib:sym(handle: xkb, name: 'xkb_keymap_unref'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_STATE_NEW, val: DynLib:sym(handle: xkb, name: 'xkb_state_new'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_STATE_UNREF, val: DynLib:sym(handle: xkb, name: 'xkb_state_unref'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_STATE_UPDATE_MASK, val: DynLib:sym(handle: xkb, name: 'xkb_state_update_mask'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_STATE_KEY_GET_ONE_SYM, val: DynLib:sym(handle: xkb, name: 'xkb_state_key_get_one_sym'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_STATE_KEY_GET_UTF8, val: DynLib:sym(handle: xkb, name: 'xkb_state_key_get_utf8'));
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_XKB_STATE_MOD_NAME_IS_ACTIVE, val: DynLib:sym(handle: xkb, name: 'xkb_state_mod_name_is_active'));
		}
	}

	## Loads `libwayland-client.so.0`, `libxkbcommon.so.0`, and `libc.so.6` symbols once.
	Function of Boolean is initLibs(){
		initLock:lock();
		if { LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FLAG_LIBS_LOADED) == 0 } then {
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FLAG_LIBS_LOADED, val: 1);
			local Int is wl: DynLib:open(path: 'libwayland-client.so.0');
			if { wl != 0 } then {
				loadWaylandSymbols(wl: wl);
				loadLibcAndXkb();
				initStaticStrings();
				local Int is nullTypes: allocTypes(count: 4);
				initXdgInterfaces(nullTypes: nullTypes);
				initExtensionInterfaces(nullTypes: nullTypes);
				local Int is fConn: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_CONNECT);
				local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
				local Int is surfIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SURFACE);
				local Int is okFlag: if({ fConn != 0 && fMarshal != 0 && surfIf != 0 }, { 1 }, { 0 });
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FLAG_LIBS_OK, val: okFlag);
			}
		}
		local Boolean is ok: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FLAG_LIBS_OK) != 0;
		initLock:unlock();
		return ok;
	}

	## Loads `libdecor-0.so.0` symbols on demand for compositors without `zxdg_decoration_manager_v1`.
	Function of Boolean is initLibdecor(){
		initLock:lock();
		if { LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FLAG_DECOR_LOADED) == 0 } then {
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FLAG_DECOR_LOADED, val: 1);
			local Int is d: DynLib:open(path: 'libdecor-0.so.0');
			if { d != 0 } then {
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_NEW, val: DynLib:sym(handle: d, name: 'libdecor_new'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_UNREF, val: DynLib:sym(handle: d, name: 'libdecor_unref'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_DECORATE, val: DynLib:sym(handle: d, name: 'libdecor_decorate'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_UNREF, val: DynLib:sym(handle: d, name: 'libdecor_frame_unref'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_TITLE, val: DynLib:sym(handle: d, name: 'libdecor_frame_set_title'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_APP_ID, val: DynLib:sym(handle: d, name: 'libdecor_frame_set_app_id'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_VISIBILITY, val: DynLib:sym(handle: d, name: 'libdecor_frame_set_visibility'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_MAP, val: DynLib:sym(handle: d, name: 'libdecor_frame_map'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_COMMIT, val: DynLib:sym(handle: d, name: 'libdecor_frame_commit'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_MOVE, val: DynLib:sym(handle: d, name: 'libdecor_frame_move'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_GET_XDG_TOPLEVEL, val: DynLib:sym(handle: d, name: 'libdecor_frame_get_xdg_toplevel'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_DISPATCH, val: DynLib:sym(handle: d, name: 'libdecor_dispatch'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_STATE_NEW, val: DynLib:sym(handle: d, name: 'libdecor_state_new'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_STATE_FREE, val: DynLib:sym(handle: d, name: 'libdecor_state_free'));
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FN_LIBDECOR_CFG_GET_CONTENT_SIZE, val: DynLib:sym(handle: d, name: 'libdecor_configuration_get_content_size'));
				local Int is fNew: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_NEW);
				local Int is fDec: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_DECORATE);
				local Int is fDisp: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_DISPATCH);
				local Int is fSt: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_STATE_NEW);
				local Int is okFlag: if({ fNew != 0 && fDec != 0 && fDisp != 0 && fSt != 0 }, { 1 }, { 0 });
				LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FLAG_DECOR_OK, val: okFlag);
			}
		}
		local Boolean is ok: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FLAG_DECOR_OK) != 0;
		initLock:unlock();
		return ok;
	}
}
