#! Package base:sysabi:linux
#! Pure-Spec Linux Wayland + libdecor + xkbcommon implementation of [WindowAbi].

Class of WindowAbi is LinuxWindowAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', WindowAbi],
		['base', 'sysabi', 'linux', [as LinuxKWinAbove(), LinuxWaylandRuntime, LinuxWindowInputCallbacks, LinuxWindowLayout, LinuxWindowShellCallbacks, LinuxWindowState]]
	];

	local Function is destroyWithFlag(Int is proxy){
		if { proxy == 0 } then { return; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		if { fMarshal != 0 } then {
			DynLib:callVarI64(fMarshal, 5, proxy as RawPtr, 0, 0 as RawPtr, 1, 1);
		}
	}

	local Function is freeWindowResources(Int is w){
		if { w == 0 } then { return; }
		LinuxWindowState:releaseShm(w: w);
		local Int is kq: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_KEY_Q);
		if { kq != 0 } then { Mem:free(ptr: kq); }
		local Int is cq: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CHAR_Q);
		if { cq != 0 } then { Mem:free(ptr: cq); }
		LinuxWindowState:dropQueueFree(w: w);
		local Int is evq: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_QUEUE);
		if { evq != 0 } then { Mem:free(ptr: evq); }
		local Int is clipOut: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CLIP_OUT);
		if { clipOut != 0 } then { Mem:free(ptr: clipOut); }
		local Int is clipIn: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CLIP_IN);
		if { clipIn != 0 } then { Mem:free(ptr: clipIn); }
		local Int is titleBuf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_TITLE);
		if { titleBuf != 0 } then { Mem:free(ptr: titleBuf); }

		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_SOURCE));
		local Int is curOff: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CURRENT_OFFER);
		local Int is pendOff: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_PENDING_OFFER);
		LinuxWindowState:proxyDestroy(proxy: curOff);
		if { pendOff != 0 && pendOff != curOff } then { LinuxWindowState:proxyDestroy(proxy: pendOff); }
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_DEVICE));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_MGR));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_TOUCH));

		local Int is xkbSt: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XKB_STATE);
		local Int is fStUnref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_STATE_UNREF);
		if { xkbSt != 0 && fStUnref != 0 } then { DynLib:callVoid(fStUnref, xkbSt as RawPtr); }
		local Int is xkbKm: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XKB_KEYMAP);
		local Int is fKmUnref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_KEYMAP_UNREF);
		if { xkbKm != 0 && fKmUnref != 0 } then { DynLib:callVoid(fKmUnref, xkbKm as RawPtr); }
		local Int is xkbCtx: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XKB_CTX);
		local Int is fCtxUnref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_XKB_CONTEXT_UNREF);
		if { xkbCtx != 0 && fCtxUnref != 0 } then { DynLib:callVoid(fCtxUnref, xkbCtx as RawPtr); }

		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CUSTOM_CUR_BUF));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CUSTOM_CUR_SURF));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CURSOR_DEV));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CURSOR_MGR));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_DECORATION));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_TOPLEVEL));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_SURFACE));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DECOR_MGR));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_WM_BASE));

		local Int is frame: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAME);
		local Int is fFrUnref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_UNREF);
		if { frame != 0 && fFrUnref != 0 } then { DynLib:callVoid(fFrUnref, frame as RawPtr); }
		local Int is decor: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DECOR);
		local Int is fDecUnref: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_UNREF);
		if { decor != 0 && fDecUnref != 0 } then { DynLib:callVoid(fDecUnref, decor as RawPtr); }

		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_PINCH_GESTURE));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_POINTER_GESTURES));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_POINTER));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_KEYBOARD));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SEAT));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_VIEWPORT));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_VIEWPORTER));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAC_SCALE));
		destroyWithFlag(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAC_MGR));

		local Int is outs: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUTS_PTR);
		local Int is outsLen: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUTS_LEN);
		if { outs != 0 } then {
			local Int is i: 0;
			while { i < outsLen } {
				local Int is o: Mem:loadI64(ptr: outs, byteOffset: i * 8);
				if { o != 0 } then {
					LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: o, slot: LinuxWindowState:O_WL_OUTPUT));
					Mem:free(ptr: o);
				}
				i: i + 1;
			}
			Mem:free(ptr: outs);
		}
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURFACE));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_COMPOSITOR));
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_REGISTRY));
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		local Int is fDisc: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_DISCONNECT);
		if { disp != 0 && fDisc != 0 } then { DynLib:callVoid(fDisc, disp as RawPtr); }
		Mem:free(ptr: w);
	}

	local Function of Boolean is initXdgShell(Int is w, Int is titlePtr, Int is decorated, Int is lw, Int is lh){
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		local Int is surf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURFACE);
		local Int is wmBase: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_WM_BASE);
		local Int is decoMgr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DECOR_MGR);

		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_USE_XDG, val: 1);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_PENDING_W, val: lw);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_PENDING_H, val: lh);
		LinuxWindowState:proxyAddListener(proxy: wmBase, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_XDG_WM_BASE), data: w);

		local Int is xsIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_XDG_SURFACE);
		local Int is xs: DynLib:callVarI64(fMarshal, 5, wmBase as RawPtr, 2, xsIf as RawPtr, 1, 0, 0 as RawPtr, surf as RawPtr);
		if { xs == 0 } then { return false; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_XDG_SURFACE, val: xs);
		LinuxWindowState:proxyAddListener(proxy: xs, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_XDG_SURFACE), data: w);

		local Int is xtIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_XDG_TOPLEVEL);
		local Int is xt: DynLib:callVarI64(fMarshal, 5, xs as RawPtr, 1, xtIf as RawPtr, 1, 0, 0 as RawPtr);
		if { xt == 0 } then { return false; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_XDG_TOPLEVEL, val: xt);
		LinuxWindowState:proxyAddListener(proxy: xt, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_XDG_TOPLEVEL), data: w);
		DynLib:callVarI64(fMarshal, 5, xt as RawPtr, 2, 0 as RawPtr, 1, 0, titlePtr as RawPtr);
		local Int is defApp: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_DEFAULT_APP_ID);
		DynLib:callVarI64(fMarshal, 5, xt as RawPtr, 3, 0 as RawPtr, 1, 0, defApp as RawPtr);

		local Int is xdIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_ZXDG_DECO);
		local Int is xd: DynLib:callVarI64(fMarshal, 5, decoMgr as RawPtr, 1, xdIf as RawPtr, 1, 0, 0 as RawPtr, xt as RawPtr);
		if { xd != 0 } then {
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_XDG_DECORATION, val: xd);
			LinuxWindowState:proxyAddListener(proxy: xd, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_ZXDG_DECO), data: w);
			DynLib:callVarI64(fMarshal, 5, xd as RawPtr, 1, 0 as RawPtr, 1, 0, if({ decorated != 0 }, { 2 }, { 1 }));
		}

		local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
		DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 6, 0 as RawPtr, sv, 0);
		LinuxWindowState:displayFlush(display: disp);

		local Int is guard: 0;
		local Boolean is waiting: true;
		while { waiting && guard < 200 } {
			local Boolean is done: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CONFIGURED) != 0
				|| LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHOULD_CLOSE) != 0;
			if { done || LinuxWindowState:displayRoundtrip(display: disp) < 0 } then {
				waiting: false;
			} else {
				guard: guard + 1;
			}
		}
		return true;
	}

	local Function of Boolean is initLibdecorShell(Int is w, Int is titlePtr, Int is decorated){
		if { !LinuxWaylandRuntime:shared:initLibdecor() } then { return false; }
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		local Int is surf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURFACE);
		local Int is fNew: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_NEW);
		local Int is fDec: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_DECORATE);
		local Int is fMap: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_MAP);
		local Int is fDisp: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_DISPATCH);
		local Int is decor: DynLib:callPtr(fNew, disp as RawPtr, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_LIBDECOR) as RawPtr) as Int;
		if { decor == 0 } then { return false; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DECOR, val: decor);
		local Int is frLst: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_LIBDECOR_FRAME);
		local Int is frame: DynLib:callPtr(fDec, decor as RawPtr, surf as RawPtr, frLst as RawPtr, w as RawPtr) as Int;
		if { frame == 0 } then { return false; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_FRAME, val: frame);
		local Int is fAppId: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_APP_ID);
		if { fAppId != 0 } then {
			local Int is defApp: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_DEFAULT_APP_ID);
			DynLib:callVoid(fAppId, frame as RawPtr, defApp as RawPtr);
		}
		local Int is fTitle: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_TITLE);
		if { fTitle != 0 } then { DynLib:callVoid(fTitle, frame as RawPtr, titlePtr as RawPtr); }
		local Int is fVis: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_VISIBILITY);
		if { decorated == 0 && fVis != 0 } then { DynLib:callVoid(fVis, frame as RawPtr, 0); }
		if { fMap != 0 } then { DynLib:callVoid(fMap, frame as RawPtr); }
		LinuxWindowState:displayFlush(display: disp);
		local Int is guard: 0;
		local Boolean is waiting: true;
		while { waiting && guard < 200 } {
			local Boolean is done: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CONFIGURED) != 0
				|| LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHOULD_CLOSE) != 0;
			if { done || DynLib:callI32(fDisp, decor as RawPtr, 16) < 0 } then {
				waiting: false;
			} else {
				guard: guard + 1;
			}
		}
		return true;
	}

	replace Function of Int is openEx(Int is titleCstr, Int is width, Int is height, Int is decorated, Int is useVulkan){
		if { !LinuxWaylandRuntime:shared:initLibs() } then { return -1; }
		LinuxWindowShellCallbacks():ensureListeners();
		local Int is titlePtr: if({ titleCstr != 0 }, { titleCstr }, { LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_DEFAULT_TITLE) });
		local Int is w: Mem:alloc(bytes: LinuxWindowState:WIN_BYTES);
		if { w == 0 } then { return -1; }
		Mem:set(dst: w, byteVal: 0, bytes: LinuxWindowState:WIN_BYTES);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_USE_VULKAN, val: if({ useVulkan != 0 }, { 1 }, { 0 }));
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHM_FD, val: -1);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_REQ_W, val: width);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_REQ_H, val: height);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_WIDTH, val: if({ width > 0 }, { width }, { 800 }));
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_HEIGHT, val: if({ height > 0 }, { height }, { 600 }));

		local Int is fConn: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_CONNECT);
		local Int is disp: DynLib:callPtr(fConn, 0 as RawPtr) as Int;
		if { disp == 0 } then { Mem:free(ptr: w); return -1; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DISPLAY, val: disp);

		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is dv: LinuxWindowState:proxyVersion(proxy: disp);
		local Int is regIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_REGISTRY);
		local Int is reg: DynLib:callVarI64(fMarshal, 5, disp as RawPtr, 1, regIf as RawPtr, dv, 0, 0 as RawPtr);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_REGISTRY, val: reg);
		LinuxWindowState:proxyAddListener(proxy: reg, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_REGISTRY), data: w);
		LinuxWindowState:displayRoundtrip(display: disp);

		local Int is comp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_COMPOSITOR);
		local Int is shm: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM);
		if { comp == 0 || shm == 0 } then { freeWindowResources(w: w); return -1; }

		local Int is cv: LinuxWindowState:proxyVersion(proxy: comp);
		local Int is surfIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SURFACE);
		local Int is surf: DynLib:callVarI64(fMarshal, 5, comp as RawPtr, 0, surfIf as RawPtr, cv, 0, 0 as RawPtr);
		if { surf == 0 } then { freeWindowResources(w: w); return -1; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SURFACE, val: surf);
		LinuxWindowState:proxyAddListener(proxy: surf, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_SURFACE), data: w);

		local Int is fracMgr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAC_MGR);
		if { fracMgr != 0 } then {
			local Int is fsIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WP_FRAC_SCALE);
			local Int is fs: DynLib:callVarI64(fMarshal, 5, fracMgr as RawPtr, 1, fsIf as RawPtr, 1, 0, 0 as RawPtr, surf as RawPtr);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_FRAC_SCALE, val: fs);
			if { fs != 0 } then {
				LinuxWindowState:proxyAddListener(proxy: fs, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_FRAC_SCALE), data: w);
			}
		}
		local Int is vpMgr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_VIEWPORTER);
		if { vpMgr != 0 } then {
			local Int is vpIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WP_VIEWPORT);
			local Int is vp: DynLib:callVarI64(fMarshal, 5, vpMgr as RawPtr, 1, vpIf as RawPtr, 1, 0, 0 as RawPtr, surf as RawPtr);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_VIEWPORT, val: vp);
		}
		LinuxWindowState:displayRoundtrip(display: disp);

		local Int is szBuf: Mem:alloc(bytes: 16);
		local Int is lw: 800;
		local Int is lh: 600;
		if { szBuf != 0 } then {
			LinuxWindowState:computeInitialLogicalSize(w: w, reqW: width, reqH: height, outBuf: szBuf);
			lw: Mem:loadI64(ptr: szBuf, byteOffset: 0);
			lh: Mem:loadI64(ptr: szBuf, byteOffset: 8);
			Mem:free(ptr: szBuf);
		}
		local Int is sm: LinuxWindowState:effectiveScaleMilli(w: w);
		if { sm <= 0 } then { sm: 1000; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_LOGICAL_W, val: lw);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_LOGICAL_H, val: lh);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_WIDTH, val: (lw * sm + 500) / 1000);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_HEIGHT, val: (lh * sm + 500) / 1000);

		local Boolean is shellOk: false;
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_WM_BASE) != 0 && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DECOR_MGR) != 0 } then {
			shellOk: initXdgShell(w: w, titlePtr: titlePtr, decorated: decorated, lw: lw, lh: lh);
		} else {
			shellOk: initLibdecorShell(w: w, titlePtr: titlePtr, decorated: decorated);
		}
		if { !shellOk } then { freeWindowResources(w: w); return -1; }
		LinuxWindowState:storeTitle(w: w, titleCstr: titlePtr);
		if { useVulkan == 0 } then { LinuxWindowState:surfacePresent(w: w); }
		LinuxWindowState:displayFlush(display: disp);
		local Int is handle: LinuxWindowState:allocSlot(win: w);
		if { handle <= 0 } then { freeWindowResources(w: w); return -1; }
		return handle;
	}

	replace Function of Int is displayHandle(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY) }, { 0 });
	}

	replace Function of Int is surfaceHandle(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURFACE) }, { 0 });
	}

	local Function of Int is pollXdgDisplay(Int is w, Int is disp, Int is t){
		local Int is fDispPend: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_DISPATCH_PENDING);
		if { fDispPend != 0 && DynLib:callI32(fDispPend, disp as RawPtr) < 0 } then {
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHOULD_CLOSE, val: 1);
			return 0;
		}
		LinuxWindowState:displayFlush(display: disp);
		local Int is fPrep: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_PREPARE_READ);
		local Int is fReadEv: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_READ_EVENTS);
		local Int is fCancel: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_CANCEL_READ);
		local Int is fGetFd: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_DISPLAY_GET_FD);
		local Int is fPoll: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_POLL);
		if { fPrep != 0 && fReadEv != 0 && fGetFd != 0 && fPoll != 0 } then {
			if { DynLib:callI32(fPrep, disp as RawPtr) == 0 } then {
				local Int is pfd: Mem:alloc(bytes: LinuxWindowLayout:SIZE_POLLFD);
				if { pfd != 0 } then {
					local Int is fd: DynLib:callI32(fGetFd, disp as RawPtr);
					local Int is ev: LinuxWindowLayout:POLLIN;
					Mem:storeI32(ptr: pfd, byteOffset: LinuxWindowLayout:OFF_POLLFD_FD, val: fd);
					Mem:storeByte(ptr: pfd, byteOffset: LinuxWindowLayout:OFF_POLLFD_EVENTS, val: ev & 255);
					Mem:storeByte(ptr: pfd, byteOffset: LinuxWindowLayout:OFF_POLLFD_EVENTS + 1, val: (ev >> 8) & 255);
					Mem:storeByte(ptr: pfd, byteOffset: LinuxWindowLayout:OFF_POLLFD_REVENTS, val: 0);
					Mem:storeByte(ptr: pfd, byteOffset: LinuxWindowLayout:OFF_POLLFD_REVENTS + 1, val: 0);
					local Int is pr: DynLib:callI32(fPoll, pfd as RawPtr, 1, t);
					local Int is rLo: Mem:loadByte(ptr: pfd, byteOffset: LinuxWindowLayout:OFF_POLLFD_REVENTS);
					local Int is rHi: Mem:loadByte(ptr: pfd, byteOffset: LinuxWindowLayout:OFF_POLLFD_REVENTS + 1);
					local Int is rev: rLo | (rHi << 8);
					Mem:free(ptr: pfd);
					if { pr > 0 && (rev & LinuxWindowLayout:POLLIN) != 0 } then {
						DynLib:callI32(fReadEv, disp as RawPtr);
						if { fDispPend != 0 } then { DynLib:callI32(fDispPend, disp as RawPtr); }
					} else if { fCancel != 0 } then {
						DynLib:callVoid(fCancel, disp as RawPtr);
					}
				} else if { fCancel != 0 } then {
					DynLib:callVoid(fCancel, disp as RawPtr);
				}
			} else if { fDispPend != 0 } then {
				DynLib:callI32(fDispPend, disp as RawPtr);
			}
		}
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHOULD_CLOSE) != 0 } then { return 0; }
		LinuxWindowState:displayFlush(display: disp);
		return 1;
	}

	replace Function of Int is pollTimeout(Int is handle, Int is timeoutMs){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHOULD_CLOSE) != 0 } then { return 0; }
		local Int is t: if({ timeoutMs < 0 }, { 0 }, { timeoutMs });
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG) != 0 } then {
			return pollXdgDisplay(w: w, disp: disp, t: t);
		}
		local Int is fDecorDisp: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_DISPATCH);
		local Int is decor: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DECOR);
		if { fDecorDisp == 0 || decor == 0 || DynLib:callI32(fDecorDisp, decor as RawPtr, t) < 0 } then {
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SHOULD_CLOSE, val: 1);
			return 0;
		}
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHOULD_CLOSE) != 0 } then { return 0; }
		LinuxWindowState:displayFlush(display: disp);
		return 1;
	}

	replace Function of Int is poll(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHOULD_CLOSE) != 0 } then { return 0; }
		local Int is defMs: if({ LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_VULKAN) != 0 }, { 0 }, {
			if({ LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG) != 0 }, { 4 }, { 16 })
		});
		return pollTimeout(handle: handle, timeoutMs: defMs);
	}

	replace Function of Int is dpi(Int is handle){
		return LinuxWindowState:effectiveDpi(w: LinuxWindowState:getWindow(handle: handle));
	}

	replace Function is setPhysicalDpi(Int is enabled){
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FLAG_PHYSICAL_DPI, val: if({ enabled != 0 }, { 1 }, { 0 }));
	}

	replace Function of Int is close(Int is handle){
		local Int is w: LinuxWindowState:takeWindow(handle: handle);
		if { w != 0 } then { freeWindowResources(w: w); }
		return 0;
	}

	replace Function of Int is nextKey(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is len: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_KEY_LEN);
		if { len <= 0 } then { return 0; }
		local Int is q: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_KEY_Q);
		local Int is ch: Mem:loadS32(ptr: q, byteOffset: 0);
		if { len > 1 } then { Mem:copy(dst: q, src: q + 4, bytes: (len - 1) * 4); }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_KEY_LEN, val: len - 1);
		return ch;
	}

	replace Function of Int is nextChar(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is len: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CHAR_LEN);
		if { len <= 0 } then { return 0; }
		local Int is q: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CHAR_Q);
		local Int is cp: Mem:loadS32(ptr: q, byteOffset: 0);
		if { len > 1 } then { Mem:copy(dst: q, src: q + 4, bytes: (len - 1) * 4); }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CHAR_LEN, val: len - 1);
		return cp;
	}

	replace Function of Int is width(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_WIDTH) }, { 0 });
	}

	replace Function of Int is height(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_HEIGHT) }, { 0 });
	}

	replace Function of Int is pointerX(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_PTR_X) }, { 0 });
	}

	replace Function of Int is pointerY(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_PTR_Y) }, { 0 });
	}

	replace Function of Int is pollClick(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_HAS_CLICK) == 0 } then { return 0; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_HAS_CLICK, val: 0);
		return 1;
	}

	replace Function of Int is clickX(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CLICK_X) }, { 0 });
	}

	replace Function of Int is clickY(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CLICK_Y) }, { 0 });
	}

	replace Function of Int is pollRightClick(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_HAS_RCLICK) == 0 } then { return 0; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_HAS_RCLICK, val: 0);
		return 1;
	}

	replace Function of Int is rightClickX(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_RCLICK_X) }, { 0 });
	}

	replace Function of Int is rightClickY(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_RCLICK_Y) }, { 0 });
	}

	replace Function of Int is pollEvent(Int is handle, Int is out5I32Ptr){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || out5I32Ptr == 0 } then { return 0; }
		local Int is q: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_QUEUE);
		local Int is head: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_HEAD);
		local Int is tail: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_TAIL);
		local Int is cap: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_EV_CAP);
		if { q == 0 || head == tail || cap <= 0 } then { return 0; }
		Mem:copy(dst: out5I32Ptr, src: q + head * 20, bytes: 20);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_EV_HEAD, val: (head + 1) % cap);
		return 1;
	}

	replace Function of Int is pollScrollY(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is dy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SCROLL_Y);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SCROLL_Y, val: 0);
		return dy;
	}

	replace Function of Int is pollScrollX(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is dx: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SCROLL_X);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_SCROLL_X, val: 0);
		return dx;
	}

	replace Function of Int is pointerDown(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_PTR_DOWN) != 0 }, { 1 }, { 0 });
	}

	replace Function of Int is setTitle(Int is handle, Int is titleCstr){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || titleCstr == 0 } then { return 0; }
		LinuxWindowState:storeTitle(w: w, titleCstr: titleCstr);
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG) != 0 } then {
			local Int is xt: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_TOPLEVEL);
			if { xt != 0 } then {
				local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
				DynLib:callVarI64(fMarshal, 5, xt as RawPtr, 2, 0 as RawPtr, 1, 0, titleCstr as RawPtr);
				LinuxWindowState:displayFlush(display: disp);
				return 1;
			}
		}
		local Int is frame: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAME);
		local Int is fTitle: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_TITLE);
		if { frame != 0 && fTitle != 0 } then {
			DynLib:callVoid(fTitle, frame as RawPtr, titleCstr as RawPtr);
			LinuxWindowState:displayFlush(display: disp);
			return 1;
		}
		return 0;
	}

	replace Function of Int is mods(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		return if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_MODS) }, { 0 });
	}

	replace Function of Int is setCursor(Int is handle, Int is kind){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is ptr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_POINTER);
		local Int is ser: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_LAST_PTR_SERIAL);
		if { ptr == 0 || ser == 0 } then { return 0; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		if { kind == 11 } then {
			DynLib:callVarI64(fMarshal, 5, ptr as RawPtr, 0, 0 as RawPtr, 1, 0, ser, 0 as RawPtr, 0, 0);
			LinuxWindowState:displayFlush(display: disp);
			return 1;
		}
		local Int is cmgr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CURSOR_MGR);
		if { cmgr == 0 } then { return 0; }
		local Int is cdev: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CURSOR_DEV);
		if { cdev == 0 } then {
			local Int is cdIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WP_CURSOR_DEV);
			cdev: DynLib:callVarI64(fMarshal, 5, cmgr as RawPtr, 1, cdIf as RawPtr, 1, 0, 0 as RawPtr, ptr as RawPtr);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CURSOR_DEV, val: cdev);
		}
		if { cdev == 0 } then { return 0; }
		local Int is shape: 1;
		if { kind == 1 } then { shape: 9; }
		else if { kind == 2 } then { shape: 4; }
		else if { kind == 3 } then { shape: 26; }
		else if { kind == 4 } then { shape: 27; }
		else if { kind == 5 } then { shape: 29; }
		else if { kind == 6 } then { shape: 28; }
		else if { kind == 7 } then { shape: 7; }
		else if { kind == 8 } then { shape: 14; }
		else if { kind == 9 } then { shape: 6; }
		else if { kind == 10 } then { shape: 19; }
		DynLib:callVarI64(fMarshal, 5, cdev as RawPtr, 1, 0 as RawPtr, 1, 0, ser, shape);
		LinuxWindowState:displayFlush(display: disp);
		return 1;
	}

	local Function of Int is createOneShotBuffer(Int is w, Int is pixelsAddr, Int is bw, Int is bh){
		if { pixelsAddr == 0 || bw <= 0 || bh <= 0 } then { return 0; }
		local Int is shm: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM);
		local Int is poolIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SHM_POOL);
		local Int is bufIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_BUFFER);
		if { shm == 0 || poolIface == 0 || bufIface == 0 } then { return 0; }
		local Int is stride: bw * 4;
		local Int is size: stride * bh;
		local Int is fd: LinuxWindowState:createShmFd(size: size, falloc: false);
		if { fd < 0 } then { return 0; }
		local Int is fMmap: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_MMAP);
		local Int is fMunmap: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_MUNMAP);
		local Int is fClose: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_CLOSE);
		local Int is prot: LinuxWindowLayout:PROT_READ | LinuxWindowLayout:PROT_WRITE;
		local Int is ptr: DynLib:callPtr(fMmap, 0 as RawPtr, size, prot, LinuxWindowLayout:MAP_SHARED, fd, 0) as Int;
		if { ptr == 0 || ptr == -1 } then { DynLib:callI32(fClose, fd); return 0; }
		Mem:copy(dst: ptr, src: pixelsAddr, bytes: size);
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is shmVer: LinuxWindowState:proxyVersion(proxy: shm);
		local Int is pool: DynLib:callVarI64(fMarshal, 5, shm as RawPtr, 0, poolIface as RawPtr, shmVer, 0, 0 as RawPtr, fd, size);
		if { pool == 0 } then {
			DynLib:callI32(fMunmap, ptr as RawPtr, size);
			DynLib:callI32(fClose, fd);
			return 0;
		}
		local Int is poolVer: LinuxWindowState:proxyVersion(proxy: pool);
		local Int is wlBuf: DynLib:callVarI64(fMarshal, 5, pool as RawPtr, 0, bufIface as RawPtr, poolVer, 0, 0 as RawPtr, 0, bw, bh, stride, 0);
		LinuxWindowState:proxyDestroy(proxy: pool);
		DynLib:callI32(fMunmap, ptr as RawPtr, size);
		DynLib:callI32(fClose, fd);
		return wlBuf;
	}

	replace Function of Int is setCustomCursor(Int is handle, Int is pixelsAddr, Int is width, Int is height, Int is hotX, Int is hotY){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is ptr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_POINTER);
		local Int is ser: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_LAST_PTR_SERIAL);
		local Int is comp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_COMPOSITOR);
		if { ptr == 0 || ser == 0 || comp == 0 } then { return 0; }
		if { pixelsAddr == 0 || width <= 0 || height <= 0 } then { return setCursor(handle: handle, kind: 0); }
		local Int is wlBuf: createOneShotBuffer(w: w, pixelsAddr: pixelsAddr, bw: width, bh: height);
		if { wlBuf == 0 } then { return 0; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is csurf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CUSTOM_CUR_SURF);
		if { csurf == 0 } then {
			local Int is compVer: LinuxWindowState:proxyVersion(proxy: comp);
			local Int is surfIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SURFACE);
			csurf: DynLib:callVarI64(fMarshal, 5, comp as RawPtr, 0, surfIf as RawPtr, compVer, 0, 0 as RawPtr);
			if { csurf == 0 } then { LinuxWindowState:proxyDestroy(proxy: wlBuf); return 0; }
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CUSTOM_CUR_SURF, val: csurf);
		}
		LinuxWindowState:proxyDestroy(proxy: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CUSTOM_CUR_BUF));
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CUSTOM_CUR_BUF, val: wlBuf);
		DynLib:callVarI64(fMarshal, 5, csurf as RawPtr, 1, 0 as RawPtr, 1, 0, wlBuf as RawPtr, 0, 0);
		DynLib:callVarI64(fMarshal, 5, csurf as RawPtr, 2, 0 as RawPtr, 1, 0, 0, 0, width, height);
		DynLib:callVarI64(fMarshal, 5, csurf as RawPtr, 6, 0 as RawPtr, 1, 0);
		DynLib:callVarI64(fMarshal, 5, ptr as RawPtr, 0, 0 as RawPtr, 1, 0, ser, csurf as RawPtr, hotX, hotY);
		LinuxWindowState:displayFlush(display: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY));
		return 1;
	}

	replace Function of Int is setMinSize(Int is handle, Int is minW, Int is minH){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG) != 0 } then {
			local Int is xt: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_TOPLEVEL);
			if { xt != 0 } then {
				local Int is sm: LinuxWindowState:effectiveScaleMilli(w: w);
				if { sm <= 0 } then { sm: 1000; }
				local Int is lminW: (minW * 1000 + sm / 2) / sm;
				local Int is lminH: (minH * 1000 + sm / 2) / sm;
				local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
				DynLib:callVarI64(fMarshal, 5, xt as RawPtr, 8, 0 as RawPtr, 1, 0, lminW, lminH);
				LinuxWindowState:displayFlush(display: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY));
				return 1;
			}
		}
		return 0;
	}

	replace Function of Int is setAppId(Int is handle, Int is appIdCstr){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || appIdCstr == 0 } then { return 0; }
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG) != 0 } then {
			local Int is xt: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_TOPLEVEL);
			if { xt != 0 } then {
				local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
				DynLib:callVarI64(fMarshal, 5, xt as RawPtr, 3, 0 as RawPtr, 1, 0, appIdCstr as RawPtr);
				LinuxWindowState:displayFlush(display: disp);
				return 1;
			}
		}
		local Int is frame: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAME);
		local Int is fAppId: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_APP_ID);
		if { frame != 0 && fAppId != 0 } then {
			DynLib:callVoid(fAppId, frame as RawPtr, appIdCstr as RawPtr);
			LinuxWindowState:displayFlush(display: disp);
			return 1;
		}
		return 0;
	}

	replace Function of Int is setIcon(Int is handle, Int is pixelsAddr, Int is width, Int is height){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || pixelsAddr == 0 || width <= 0 || height <= 0 } then { return 0; }
		local Int is top: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_TOPLEVEL);
		if { top == 0 } then {
			local Int is frame: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAME);
			local Int is fGetTop: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_GET_XDG_TOPLEVEL);
			if { frame != 0 && fGetTop != 0 } then { top: DynLib:callPtr(fGetTop, frame as RawPtr) as Int; }
		}
		local Int is iconMgr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_ICON_MGR);
		if { iconMgr == 0 || top == 0 } then { return 0; }
		local Int is wlBuf: createOneShotBuffer(w: w, pixelsAddr: pixelsAddr, bw: width, bh: height);
		if { wlBuf == 0 } then { return 0; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is icIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_XDG_ICON);
		local Int is icon: DynLib:callVarI64(fMarshal, 5, iconMgr as RawPtr, 1, icIf as RawPtr, 1, 0, 0 as RawPtr);
		if { icon != 0 } then {
			DynLib:callVarI64(fMarshal, 5, icon as RawPtr, 2, 0 as RawPtr, 1, 0, wlBuf as RawPtr, 1);
			DynLib:callVarI64(fMarshal, 5, iconMgr as RawPtr, 2, 0 as RawPtr, 1, 0, top as RawPtr, icon as RawPtr);
			DynLib:callVarI64(fMarshal, 5, icon as RawPtr, 0, 0 as RawPtr, 1, 1);
			LinuxWindowState:displayFlush(display: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY));
			return 1;
		}
		LinuxWindowState:proxyDestroy(proxy: wlBuf);
		return 0;
	}

	replace Function of Int is setClipboard(Int is handle, Int is textCstr){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || textCstr == 0 } then { return 0; }
		local Int is oldOut: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CLIP_OUT);
		if { oldOut != 0 } then { Mem:free(ptr: oldOut); }
		local Int is slen: Mem:cstrLen(cstrAddr: textCstr);
		local Int is copy: Mem:alloc(bytes: slen + 1);
		if { copy == 0 } then { LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CLIP_OUT, val: 0); return 0; }
		Mem:copy(dst: copy, src: textCstr, bytes: slen + 1);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CLIP_OUT, val: copy);

		local Int is dm: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_MGR);
		local Int is dd: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_DEVICE);
		local Int is dsIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_DATA_SOURCE);
		if { dm == 0 || dd == 0 || dsIface == 0 } then { return 0; }
		local Int is oldDs: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_SOURCE);
		if { oldDs != 0 } then {
			LinuxWindowState:proxyDestroy(proxy: oldDs);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DATA_SOURCE, val: 0);
		}
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is dmVer: LinuxWindowState:proxyVersion(proxy: dm);
		local Int is ds: DynLib:callVarI64(fMarshal, 5, dm as RawPtr, 0, dsIface as RawPtr, dmVer, 0, 0 as RawPtr);
		if { ds == 0 } then { return 0; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DATA_SOURCE, val: ds);
		LinuxWindowState:proxyAddListener(proxy: ds, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_DATA_SOURCE), data: w);
		local Int is srcVer: LinuxWindowState:proxyVersion(proxy: ds);
		DynLib:callVarI64(fMarshal, 5, ds as RawPtr, 0, 0 as RawPtr, srcVer, 0, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_UTF8) as RawPtr);
		DynLib:callVarI64(fMarshal, 5, ds as RawPtr, 0, 0 as RawPtr, srcVer, 0, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_PLAIN) as RawPtr);
		DynLib:callVarI64(fMarshal, 5, ds as RawPtr, 0, 0 as RawPtr, srcVer, 0, LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_UTF8_STR) as RawPtr);
		local Int is devVer: LinuxWindowState:proxyVersion(proxy: dd);
		local Int is ser: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_LAST_INPUT_SERIAL);
		DynLib:callVarI64(fMarshal, 5, dd as RawPtr, 1, 0 as RawPtr, devVer, 0, ds as RawPtr, ser);
		LinuxWindowState:displayFlush(display: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY));
		return 1;
	}

	replace Function of Int is getClipboard(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is ds: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DATA_SOURCE);
		local Int is clipOut: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CLIP_OUT);
		if { ds != 0 && clipOut != 0 } then { return clipOut; }
		local Int is curOff: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CURRENT_OFFER);
		local Int is hasUtf8: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OFFER_HAS_UTF8);
		local Int is hasPlain: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OFFER_HAS_PLAIN);
		if { curOff == 0 || (hasUtf8 == 0 && hasPlain == 0) } then { return 0; }
		local Int is fPipe: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_PIPE);
		local Int is fClose: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_CLOSE);
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is fds: Mem:alloc(bytes: 8);
		if { fds == 0 || fPipe == 0 || DynLib:callI32(fPipe, fds as RawPtr) != 0 } then {
			if { fds != 0 } then { Mem:free(ptr: fds); }
			return 0;
		}
		local Int is rfd: Mem:loadS32(ptr: fds, byteOffset: 0);
		local Int is wfd: Mem:loadS32(ptr: fds, byteOffset: 4);
		Mem:free(ptr: fds);
		local Int is mime: if({ hasUtf8 != 0 }, {
			LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_UTF8)
		}, {
			LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_MIME_PLAIN)
		});
		local Int is ov: LinuxWindowState:proxyVersion(proxy: curOff);
		DynLib:callVarI64(fMarshal, 5, curOff as RawPtr, 1, 0 as RawPtr, ov, 0, mime as RawPtr, wfd);
		DynLib:callI32(fClose, wfd);
		LinuxWindowState:displayFlush(display: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY));
		local Int is buf: LinuxWindowInputCallbacks:readPipeAll(rfd: rfd, outLenPtr: 0);
		DynLib:callI32(fClose, rfd);
		if { buf == 0 } then { return 0; }
		local Int is oldIn: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CLIP_IN);
		if { oldIn != 0 } then { Mem:free(ptr: oldIn); }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CLIP_IN, val: buf);
		return buf;
	}

	replace Function of Int is popDroppedFile(Int is handle){
		return LinuxWindowState:dropQueuePop(w: LinuxWindowState:getWindow(handle: handle));
	}

	replace Function of Int is setInterceptClose(Int is handle, Int is enabled){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is flag: if({ enabled != 0 }, { 1 }, { 0 });
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_INTERCEPT_CLOSE, val: flag);
		if { flag == 0 } then { LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CLOSE_REQUESTED, val: 0); }
		return 1;
	}

	replace Function of Int is consumeCloseRequest(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CLOSE_REQUESTED) == 0 } then { return 0; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CLOSE_REQUESTED, val: 0);
		return 1;
	}

	replace Function of Int is screenWidth(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		local Int is mw: if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUT_MODE_W) }, { 0 });
		return if({ mw > 0 }, { mw }, { 1920 });
	}

	replace Function of Int is screenHeight(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		local Int is mh: if({ w != 0 }, { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUT_MODE_H) }, { 0 });
		return if({ mh > 0 }, { mh }, { 1080 });
	}

	replace Function of Int is screenRefreshRateHz(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		return LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUT_REFRESH_HZ);
	}

	replace Function of Int is setSize(Int is handle, Int is width, Int is height){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || width <= 0 || height <= 0 } then { return 0; }
		local Int is sm: LinuxWindowState:effectiveScaleMilli(w: w);
		if { sm <= 0 } then { sm: 1000; }
		local Int is lw: (width * 1000 + sm / 2) / sm;
		local Int is lh: (height * 1000 + sm / 2) / sm;
		if { lw <= 0 } then { lw: 1; }
		if { lh <= 0 } then { lh: 1; }
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_LOGICAL_W, val: lw);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_LOGICAL_H, val: lh);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_PENDING_W, val: lw);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_PENDING_H, val: lh);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_REQUESTED_W, val: lw);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_REQUESTED_H, val: lh);
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_REQUESTED_GUARD, val: 4);
		LinuxWindowState:syncBufferScaleAndSize(w: w);
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		local Int is configured: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CONFIGURED);
		local Int is useXdg: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG);
		local Int is frame: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAME);
		local Int is useVk: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_VULKAN);
		local Int is buf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_BUFFER);
		if { configured != 0 && useXdg == 0 && frame != 0 } then {
			local Int is fStNew: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_STATE_NEW);
			local Int is fCommit: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_COMMIT);
			local Int is fStFree: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_STATE_FREE);
			if { fStNew != 0 && fCommit != 0 && fStFree != 0 } then {
				if { useVk == 0 && buf != 0 } then {
					local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
					local Int is surf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURFACE);
					local Int is vp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_VIEWPORT);
					if { vp != 0 } then { DynLib:callVarI64(fMarshal, 5, vp as RawPtr, 2, 0 as RawPtr, 1, 0, lw, lh); }
					local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
					DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 1, 0 as RawPtr, sv, 0, buf as RawPtr, 0, 0);
					if { sv >= 4 } then {
						local Int is ww: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_WIDTH);
						local Int is wh: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_HEIGHT);
						DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 9, 0 as RawPtr, sv, 0, 0, 0, ww, wh);
					}
				}
				local Int is st: DynLib:callPtr(fStNew, lw, lh) as Int;
				DynLib:callVoid(fCommit, frame as RawPtr, st as RawPtr, 0 as RawPtr);
				DynLib:callVoid(fStFree, st as RawPtr);
				LinuxWindowState:displayRoundtrip(display: disp);
			}
		} else if { configured != 0 && useVk == 0 && buf != 0 } then {
			LinuxWindowState:surfacePresent(w: w);
			LinuxWindowState:displayRoundtrip(display: disp);
		}
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_REQUESTED_GUARD, val: 0);
		LinuxWindowState:displayFlush(display: disp);
		return 1;
	}

	replace Function of Int is center(Int is handle){
		return 0;
	}

	replace Function of Int is maximize(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG) != 0 } then {
			local Int is xt: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_TOPLEVEL);
			if { xt != 0 } then {
				local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
				DynLib:callVarI64(fMarshal, 5, xt as RawPtr, 9, 0 as RawPtr, 1, 0);
				LinuxWindowState:displayFlush(display: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY));
				return 1;
			}
		}
		return 0;
	}

	replace Function of Int is startMove(Int is handle){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is seat: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SEAT);
		local Int is ser: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_LAST_INPUT_SERIAL);
		if { seat == 0 || ser == 0 } then { return 0; }
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG) != 0 } then {
			local Int is xt: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_TOPLEVEL);
			if { xt != 0 } then {
				local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
				DynLib:callVarI64(fMarshal, 5, xt as RawPtr, 5, 0 as RawPtr, 1, 0, seat as RawPtr, ser);
				LinuxWindowState:displayFlush(display: disp);
				return 1;
			}
		}
		local Int is frame: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAME);
		local Int is fMove: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_MOVE);
		if { frame != 0 && fMove != 0 } then {
			DynLib:callVoid(fMove, frame as RawPtr, seat as RawPtr, ser);
			LinuxWindowState:displayFlush(display: disp);
			return 1;
		}
		return 0;
	}

	replace Function of Int is setDecorated(Int is handle, Int is enabled){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is disp: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY);
		if { LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_USE_XDG) != 0 } then {
			local Int is xd: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_DECORATION);
			if { xd != 0 } then {
				local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
				local Int is mode: if { enabled != 0 } then { 2 } else { 1 };
				DynLib:callVarI64(fMarshal, 5, xd as RawPtr, 1, 0 as RawPtr, 1, 0, mode);
				local Int is surf: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SURFACE);
				if { surf != 0 } then {
					local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
					DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 6, 0 as RawPtr, sv, 0);
				}
				LinuxWindowState:displayFlush(display: disp);
				return 1;
			}
			return 0;
		}
		local Int is frame: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAME);
		local Int is fSetVis: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_SET_VISIBILITY);
		if { frame != 0 && fSetVis != 0 } then {
			local Int is vis: if { enabled != 0 } then { 1 } else { 0 };
			DynLib:callVoid(fSetVis, frame as RawPtr, vis);
			LinuxWindowState:displayFlush(display: disp);
			return 1;
		}
		return 0;
	}

	replace Function of Int is setAlwaysOnTop(Int is handle, Int is enabled){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is titlePtr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_TITLE);
		return LinuxKWinAbove:setAlwaysOnTop(titlePtr: titlePtr, enabled: enabled);
	}

	replace Function of Int is setOpacity(Int is handle, Int is percent){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 } then { return 0; }
		local Int is p: if { percent < 0 } then { 0 } else { if { percent > 100 } then { 100 } else { percent } };
		LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OPACITY_INV, val: 100 - p);
		return 1;
	}

	replace Function of Int is supportsOsMenuBar(){ return 0; }
	replace Function of Int is menuBegin(Int is appTitleCstr){ return 0; }
	replace Function of Int is menuAddMenu(Int is titleCstr){ return 0; }
	replace Function of Int is menuAddItem(
		Int is parentMenuHandle,
		Int is itemUid,
		Int is labelCstr,
		Int is kind,
		Int is checked,
		Int is enabled,
		Int is iconPixelsAddr,
		Int is iconW,
		Int is iconH,
		Int is hasSubmenu
	){ return 0; }
	replace Function of Int is menuUpdateItem(Int is itemUid, Int is labelCstr, Int is checked, Int is enabled){ return 0; }
	replace Function of Int is menuCommit(){ return 0; }
	replace Function of Int is pollMenuAction(){ return 0; }

	local Function is copyWithOpacity(Int is dst, Int is src, Int is copyW, Int is copyH, Int is srcStridePx, Int is dstStridePx, Int is opacityPct){
		local Int is alphaNum: (opacityPct * 255) / 100;
		local Int is y: 0;
		while { y < copyH } {
			local Int is sRow: src + y * srcStridePx * 4;
			local Int is dRow: dst + y * dstStridePx * 4;
			local Int is x: 0;
			while { x < copyW } {
				local Int is off: x * 4;
				local Int is px: Mem:loadS32(ptr: sRow, byteOffset: off);
				local Int is a: (((px >> 24) & 255) * alphaNum) / 255;
				local Int is r: (((px >> 16) & 255) * alphaNum) / 255;
				local Int is g: (((px >> 8) & 255) * alphaNum) / 255;
				local Int is b: ((px & 255) * alphaNum) / 255;
				Mem:storeI32(ptr: dRow, byteOffset: off, val: (a << 24) | (r << 16) | (g << 8) | b);
				x: x + 1;
			}
			y: y + 1;
		}
	}

	replace Function of Int is present(Int is handle, Int is pixelsAddr, Int is width, Int is height){
		local Int is w: LinuxWindowState:getWindow(handle: handle);
		if { w == 0 || pixelsAddr == 0 || width <= 0 || height <= 0 } then { return 0; }
		local Int is dst: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_SHM_DATA);
		local Int is ww: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_WIDTH);
		local Int is wh: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_HEIGHT);
		if { dst == 0 || ww <= 0 || wh <= 0 } then { return 0; }
		local Int is copyW: if({ width < ww }, { width }, { ww });
		local Int is copyH: if({ height < wh }, { height }, { wh });
		local Int is opacityInv: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OPACITY_INV);
		if { opacityInv > 0 } then {
			local Int is pct: 100 - opacityInv;
			if { pct < 0 } then { pct: 0; }
			copyWithOpacity(dst: dst, src: pixelsAddr, copyW: copyW, copyH: copyH, srcStridePx: width, dstStridePx: ww, opacityPct: pct);
		} else if { copyW == width && copyW == ww } then {
			Mem:copy(dst: dst, src: pixelsAddr, bytes: copyW * copyH * 4);
		} else {
			local Int is rowBytes: copyW * 4;
			local Int is y: 0;
			while { y < copyH } {
				Mem:copy(dst: dst + y * ww * 4, src: pixelsAddr + y * width * 4, bytes: rowBytes);
				y: y + 1;
			}
		}
		LinuxWindowState:surfacePresent(w: w);
		LinuxWindowState:displayFlush(display: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DISPLAY));
		return 1;
	}
}
