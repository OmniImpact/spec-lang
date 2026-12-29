#! Package base:sysabi:linux
#! Flat C-ABI Wayland output, surface, registry, xdg-shell, and libdecor callbacks + listener table installer.

Class is LinuxWindowShellCallbacks{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'linux', [LinuxWaylandRuntime, LinuxWindowInputCallbacks, LinuxWindowState]]
	];

	## `wl_output.geometry`
	held Function is outputGeometry(Int is data, Int is out, Int is x, Int is y, Int is physW, Int is physH, Int is subp, Int is make, Int is model, Int is tr){
		local Int is pw: LinuxWindowState:signExtend32(v: physW);
		if { data != 0 && pw > 0 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:O_PHYS_W_MM, val: pw);
			LinuxWindowState:syncActiveOutput(w: LinuxWindowState:getI(w: data, slot: LinuxWindowState:O_WIN));
		}
	}

	## `wl_output.mode`
	held Function is outputMode(Int is data, Int is out, Int is flags, Int is width, Int is height, Int is refresh){
		if { data != 0 && (flags & 1) != 0 } then {
			local Int is mw: LinuxWindowState:signExtend32(v: width);
			local Int is mh: LinuxWindowState:signExtend32(v: height);
			local Int is rmhz: LinuxWindowState:signExtend32(v: refresh);
			if { mw > 0 } then { LinuxWindowState:setI(w: data, slot: LinuxWindowState:O_MODE_W, val: mw); }
			if { mh > 0 } then { LinuxWindowState:setI(w: data, slot: LinuxWindowState:O_MODE_H, val: mh); }
			if { rmhz > 0 } then { LinuxWindowState:setI(w: data, slot: LinuxWindowState:O_REFRESH_MHZ, val: rmhz); }
			LinuxWindowState:syncActiveOutput(w: LinuxWindowState:getI(w: data, slot: LinuxWindowState:O_WIN));
		}
	}

	## `wl_output.done`
	held Function is outputDone(Int is data, Int is out){}

	## `wl_output.scale`
	held Function is outputScale(Int is data, Int is out, Int is factor){
		local Int is f: LinuxWindowState:signExtend32(v: factor);
		if { data != 0 && f > 0 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:O_SCALE, val: f);
			local Int is win: LinuxWindowState:getI(w: data, slot: LinuxWindowState:O_WIN);
			LinuxWindowState:syncActiveOutput(w: win);
			if { win != 0 && LinuxWindowState:getI(w: win, slot: LinuxWindowState:W_CONFIGURED) != 0 } then {
				if { LinuxWindowState:getI(w: data, slot: LinuxWindowState:O_WL_OUTPUT) == LinuxWindowState:getI(w: win, slot: LinuxWindowState:W_ACTIVE_OUTPUT) } then {
					LinuxWindowState:syncBufferScaleAndSize(w: win);
				}
			}
		}
	}

	## `wl_surface.enter`
	held Function is surfEnter(Int is data, Int is surf, Int is out){
		if { data != 0 && out != 0 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_ACTIVE_OUTPUT, val: out);
			LinuxWindowState:syncActiveOutput(w: data);
			if { LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_CONFIGURED) != 0 } then {
				LinuxWindowState:syncBufferScaleAndSize(w: data);
			}
		}
	}

	## `wl_surface.leave`
	held Function is surfLeave(Int is data, Int is surf, Int is out){
		if { data != 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_ACTIVE_OUTPUT) == out } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_ACTIVE_OUTPUT, val: 0);
		}
	}

	## `wl_surface.preferred_buffer_scale`
	held Function is surfPrefScale(Int is data, Int is surf, Int is factor){
		local Int is f: LinuxWindowState:signExtend32(v: factor);
		if { data != 0 && f > 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SURF_PREF_SCALE) != f } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_SURF_PREF_SCALE, val: f);
			if { LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_CONFIGURED) != 0 } then {
				LinuxWindowState:syncBufferScaleAndSize(w: data);
			}
		}
	}

	## `wl_surface.preferred_buffer_transform`
	held Function is surfPrefTransform(Int is data, Int is surf, Int is tr){}

	## `wp_fractional_scale_v1.preferred_scale`
	held Function is fracPrefScale(Int is data, Int is fs, Int is scale120){
		local Int is s: scale120 & 4294967295;
		if { data != 0 && s > 0 && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_FRAC_SCALE_120) != s } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_FRAC_SCALE_120, val: s);
			if { LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_CONFIGURED) != 0 } then {
				LinuxWindowState:syncBufferScaleAndSize(w: data);
			}
		}
	}

	local held Function is bindOutputGlobal(Int is w, Int is reg, Int is name, Int is iface, Int is ver){
		local Int is outIface: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_OUTPUT);
		if { outIface == 0 } then { return; }
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is v: if({ ver < 2 }, { ver }, { 2 });
		local Int is out: DynLib:callVarI64(fMarshal, 5, reg as RawPtr, 0, outIface as RawPtr, v, 0, name, iface as RawPtr, v, 0 as RawPtr);
		if { out == 0 } then { return; }
		local Int is entry: Mem:alloc(bytes: LinuxWindowState:OUT_BYTES);
		if { entry == 0 } then { return; }
		Mem:set(dst: entry, byteVal: 0, bytes: LinuxWindowState:OUT_BYTES);
		LinuxWindowState:setI(w: entry, slot: LinuxWindowState:O_WIN, val: w);
		LinuxWindowState:setI(w: entry, slot: LinuxWindowState:O_WL_OUTPUT, val: out);
		LinuxWindowState:setI(w: entry, slot: LinuxWindowState:O_NAME, val: name);
		LinuxWindowState:setI(w: entry, slot: LinuxWindowState:O_SCALE, val: 1);
		local Int is arr: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUTS_PTR);
		local Int is len: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUTS_LEN);
		local Int is cap: LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_OUTPUTS_CAP);
		if { len >= cap } then {
			local Int is nextCap: if({ cap > 0 }, { cap * 2 }, { 4 });
			local Int is next: Mem:alloc(bytes: nextCap * 8);
			if { next != 0 } then {
				if { arr != 0 && len > 0 } then {
					Mem:copy(dst: next, src: arr, bytes: len * 8);
					Mem:free(ptr: arr);
				}
				arr: next;
				cap: nextCap;
				LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OUTPUTS_PTR, val: arr);
				LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OUTPUTS_CAP, val: cap);
			}
		}
		if { arr != 0 && len < cap } then {
			Mem:storeI64(ptr: arr, byteOffset: len * 8, val: entry);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_OUTPUTS_LEN, val: len + 1);
			LinuxWindowState:proxyAddListener(proxy: out, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_OUTPUT), data: entry);
		} else {
			Mem:free(ptr: entry);
		}
	}

	local held Function of Int is bindGlobalIface(Int is reg, Int is name, Int is iface, Int is ifaceSlot, Int is ver){
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is targetIf: LinuxWaylandRuntime:get(slot: ifaceSlot);
		return DynLib:callVarI64(fMarshal, 5, reg as RawPtr, 0, targetIf as RawPtr, ver, 0, name, iface as RawPtr, ver, 0 as RawPtr);
	}

	local held Function is bindExtensionGlobal(Int is w, Int is reg, Int is name, Int is iface, Int is ver){
		local Int is sWm: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_XDG_WM_BASE);
		local Int is sDeco: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_DECO_MGR);
		local Int is sCur: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_CURSOR_MGR);
		local Int is sIcon: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_ICON_MGR);
		local Int is sFrac: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_FRAC_MGR);
		local Int is sVp: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_VIEWPORTER);
		local Int is sGest: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_GESTURES);
		if { LinuxWindowState:cstrEq(a: iface, b: sWm) && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_XDG_WM_BASE) == 0 } then {
			local Int is p: LinuxWindowShellCallbacks:bindGlobalIface(
				reg: reg, name: name, iface: iface, ifaceSlot: LinuxWaylandRuntime:IFACE_XDG_WM_BASE, ver: 1
			);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_XDG_WM_BASE, val: p);
		} else if { LinuxWindowState:cstrEq(a: iface, b: sDeco) && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_DECOR_MGR) == 0 } then {
			local Int is p: LinuxWindowShellCallbacks:bindGlobalIface(
				reg: reg, name: name, iface: iface, ifaceSlot: LinuxWaylandRuntime:IFACE_ZXDG_DECO_MGR, ver: 1
			);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_DECOR_MGR, val: p);
		} else if { LinuxWindowState:cstrEq(a: iface, b: sCur) && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_CURSOR_MGR) == 0 } then {
			local Int is p: LinuxWindowShellCallbacks:bindGlobalIface(
				reg: reg, name: name, iface: iface, ifaceSlot: LinuxWaylandRuntime:IFACE_WP_CURSOR_MGR, ver: 1
			);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_CURSOR_MGR, val: p);
		} else if { LinuxWindowState:cstrEq(a: iface, b: sIcon) && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_ICON_MGR) == 0 } then {
			local Int is p: LinuxWindowShellCallbacks:bindGlobalIface(
				reg: reg, name: name, iface: iface, ifaceSlot: LinuxWaylandRuntime:IFACE_XDG_ICON_MGR, ver: 1
			);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_ICON_MGR, val: p);
		} else if { LinuxWindowState:cstrEq(a: iface, b: sFrac) && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_FRAC_MGR) == 0 } then {
			local Int is p: LinuxWindowShellCallbacks:bindGlobalIface(
				reg: reg, name: name, iface: iface, ifaceSlot: LinuxWaylandRuntime:IFACE_WP_FRAC_MGR, ver: 1
			);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_FRAC_MGR, val: p);
		} else if { LinuxWindowState:cstrEq(a: iface, b: sVp) && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_VIEWPORTER) == 0 } then {
			local Int is p: LinuxWindowShellCallbacks:bindGlobalIface(
				reg: reg, name: name, iface: iface, ifaceSlot: LinuxWaylandRuntime:IFACE_WP_VIEWPORTER, ver: 1
			);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_VIEWPORTER, val: p);
		} else if { LinuxWindowState:cstrEq(a: iface, b: sGest) && LinuxWindowState:getI(w: w, slot: LinuxWindowState:W_POINTER_GESTURES) == 0 } then {
			local Int is v: if({ ver < 3 }, { ver }, { 3 });
			local Int is p: LinuxWindowShellCallbacks:bindGlobalIface(
				reg: reg, name: name, iface: iface, ifaceSlot: LinuxWaylandRuntime:IFACE_ZWP_GESTURES, ver: v
			);
			LinuxWindowState:setI(w: w, slot: LinuxWindowState:W_POINTER_GESTURES, val: p);
			LinuxWindowInputCallbacks:ensurePinchGesture(w: w);
		}
	}

	## `wl_registry.global`
	held Function is regGlobal(Int is data, Int is reg, Int is name, Int is iface, Int is version){
		if { data == 0 || iface == 0 } then { return; }
		local Int is n32: name & 4294967295;
		local Int is v32: version & 4294967295;
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is sComp: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_COMPOSITOR);
		local Int is sShm: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_SHM);
		local Int is sSeat: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_SEAT);
		local Int is sDm: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_DATA_MGR);
		local Int is sOut: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:STR_IF_OUTPUT);
		if { LinuxWindowState:cstrEq(a: iface, b: sComp) } then {
			local Int is cIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_COMPOSITOR);
			if { cIf != 0 } then {
				local Int is v: if({ v32 < 6 }, { v32 }, { 6 });
				local Int is p: DynLib:callVarI64(fMarshal, 5, reg as RawPtr, 0, cIf as RawPtr, v, 0, n32, iface as RawPtr, v, 0 as RawPtr);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_COMPOSITOR, val: p);
			}
		} else if { LinuxWindowState:cstrEq(a: iface, b: sShm) } then {
			local Int is sIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SHM);
			if { sIf != 0 } then {
				local Int is p: DynLib:callVarI64(fMarshal, 5, reg as RawPtr, 0, sIf as RawPtr, 1, 0, n32, iface as RawPtr, 1, 0 as RawPtr);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_SHM, val: p);
			}
		} else if { LinuxWindowState:cstrEq(a: iface, b: sSeat) && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SEAT) == 0 } then {
			local Int is stIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_SEAT);
			if { stIf != 0 } then {
				local Int is v: if({ v32 < 8 }, { v32 }, { 8 });
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_SEAT_VERSION, val: v);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_AXIS_SOURCE, val: -1);
				local Int is p: DynLib:callVarI64(fMarshal, 5, reg as RawPtr, 0, stIf as RawPtr, v, 0, n32, iface as RawPtr, v, 0 as RawPtr);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_SEAT, val: p);
				if { p != 0 } then {
					LinuxWindowState:proxyAddListener(proxy: p, listener: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:LST_SEAT), data: data);
					LinuxWindowInputCallbacks:ensureDataDevice(w: data);
				}
			}
		} else if { LinuxWindowState:cstrEq(a: iface, b: sDm) && LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_DATA_MGR) == 0 } then {
			local Int is dIf: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:IFACE_WL_DATA_DEVICE_MANAGER);
			if { dIf != 0 } then {
				local Int is v: if({ v32 < 3 }, { v32 }, { 3 });
				local Int is p: LinuxWindowShellCallbacks:bindGlobalIface(
					reg: reg, name: n32, iface: iface, ifaceSlot: LinuxWaylandRuntime:IFACE_WL_DATA_DEVICE_MANAGER, ver: v
				);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_DATA_MGR, val: p);
				LinuxWindowInputCallbacks:ensureDataDevice(w: data);
			}
		} else if { LinuxWindowState:cstrEq(a: iface, b: sOut) } then {
			LinuxWindowShellCallbacks:bindOutputGlobal(w: data, reg: reg, name: n32, iface: iface, ver: v32);
		} else {
			LinuxWindowShellCallbacks:bindExtensionGlobal(w: data, reg: reg, name: n32, iface: iface, ver: v32);
		}
	}

	## `wl_registry.global_remove`
	held Function is regRemove(Int is data, Int is reg, Int is name){
		if { data == 0 } then { return; }
		local Int is n32: name & 4294967295;
		local Int is arr: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_OUTPUTS_PTR);
		local Int is len: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_OUTPUTS_LEN);
		if { arr == 0 } then { return; }
		local Int is i: 0;
		while { i < len } {
			local Int is o: Mem:loadI64(ptr: arr, byteOffset: i * 8);
			if { o != 0 && LinuxWindowState:getI(w: o, slot: LinuxWindowState:O_NAME) == n32 } then {
				local Int is wlOut: LinuxWindowState:getI(w: o, slot: LinuxWindowState:O_WL_OUTPUT);
				if { LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_ACTIVE_OUTPUT) == wlOut } then {
					LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_ACTIVE_OUTPUT, val: 0);
				}
				if { wlOut != 0 } then { LinuxWindowState:proxyDestroy(proxy: wlOut); }
				Mem:free(ptr: o);
				local Int is j: i + 1;
				while { j < len } {
					Mem:storeI64(ptr: arr, byteOffset: (j - 1) * 8, val: Mem:loadI64(ptr: arr, byteOffset: j * 8));
					j: j + 1;
				}
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_OUTPUTS_LEN, val: len - 1);
				LinuxWindowState:syncActiveOutput(w: data);
				return;
			}
			i: i + 1;
		}
	}

	## `xdg_wm_base.ping`
	held Function is xdgWmPing(Int is data, Int is wmBase, Int is serial){
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is v: LinuxWindowState:proxyVersion(proxy: wmBase);
		DynLib:callVarI64(fMarshal, 5, wmBase as RawPtr, 3, 0 as RawPtr, v, 0, serial & 4294967295);
	}

	## `xdg_surface.configure`
	held Function is xdgSurfConfigure(Int is data, Int is xdgSurf, Int is serial){
		local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
		local Int is v: LinuxWindowState:proxyVersion(proxy: xdgSurf);
		DynLib:callVarI64(fMarshal, 5, xdgSurf as RawPtr, 4, 0 as RawPtr, v, 0, serial & 4294967295);
		if { data == 0 } then { return; }
		local Int is pw: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PENDING_W);
		local Int is ph: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_PENDING_H);
		local Int is lw: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_LOGICAL_W);
		local Int is lh: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_LOGICAL_H);
		local Int is cw: if({ pw > 0 }, { pw }, { if({ lw > 0 }, { lw }, { LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_WIDTH) }) });
		local Int is ch: if({ ph > 0 }, { ph }, { if({ lh > 0 }, { lh }, { LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_HEIGHT) }) });
		local Int is reqW: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_REQ_W);
		local Int is reqH: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_REQ_H);
		local Boolean is needInitSize: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_CONFIGURED) == 0
			&& LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_HAS_COMP_SIZE) == 0
			&& (reqW < 0 || reqH < 0);
		if { needInitSize } then {
			local Int is szBuf: Mem:alloc(bytes: 16);
			if { szBuf != 0 } then {
				LinuxWindowState:computeInitialLogicalSize(w: data, reqW: reqW, reqH: reqH, outBuf: szBuf);
				cw: Mem:loadI64(ptr: szBuf, byteOffset: 0);
				ch: Mem:loadI64(ptr: szBuf, byteOffset: 8);
				Mem:free(ptr: szBuf);
			}
		}
		if { cw <= 0 } then { cw: 800; }
		if { ch <= 0 } then { ch: 600; }
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_LOGICAL_W, val: cw);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_LOGICAL_H, val: ch);
		LinuxWindowState:syncBufferScaleAndSize(w: data);
		local Int is surf: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_SURFACE);
		local Int is buf: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_BUFFER);
		local Int is useVk: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_USE_VULKAN);
		if { useVk == 0 && buf != 0 && surf != 0 } then {
			local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
			DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 1, 0 as RawPtr, sv, 0, buf as RawPtr, 0, 0);
			if { sv >= 4 } then {
				local Int is ww: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_WIDTH);
				local Int is wh: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_HEIGHT);
				DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 9, 0 as RawPtr, sv, 0, 0, 0, ww, wh);
			}
		}
		if { surf != 0 && (useVk == 0 || LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_CONFIGURED) == 0) } then {
			local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
			DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 6, 0 as RawPtr, sv, 0);
		}
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_CONFIGURED, val: 1);
	}

	## `xdg_toplevel.configure`
	held Function is xdgTopConfigure(Int is data, Int is top, Int is width, Int is height, Int is states){
		local Int is w32: LinuxWindowState:signExtend32(v: width);
		local Int is h32: LinuxWindowState:signExtend32(v: height);
		if { data == 0 || w32 <= 0 || h32 <= 0 } then { return; }
		local Int is guard: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_REQUESTED_GUARD);
		if { guard > 0 } then {
			local Int is rw: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_REQUESTED_W);
			local Int is rh: LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_REQUESTED_H);
			if { w32 == rw && h32 == rh } then {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_REQUESTED_GUARD, val: 0);
			} else {
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_REQUESTED_GUARD, val: guard - 1);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PENDING_W, val: rw);
				LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PENDING_H, val: rh);
				return;
			}
		}
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_HAS_COMP_SIZE, val: 1);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PENDING_W, val: w32);
		LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_PENDING_H, val: h32);
	}

	## `xdg_toplevel.close`
	held Function is xdgTopClose(Int is data, Int is top){
		if { data == 0 } then { return; }
		if { LinuxWindowState:getI(w: data, slot: LinuxWindowState:W_INTERCEPT_CLOSE) != 0 } then {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_CLOSE_REQUESTED, val: 1);
		} else {
			LinuxWindowState:setI(w: data, slot: LinuxWindowState:W_SHOULD_CLOSE, val: 1);
		}
	}

	## `xdg_toplevel.configure_bounds`
	held Function is xdgTopBounds(Int is data, Int is top, Int is w, Int is h){}

	## `xdg_toplevel.wm_capabilities`
	held Function is xdgTopCaps(Int is data, Int is top, Int is arr){}

	## `zxdg_toplevel_decoration_v1.configure`
	held Function is zxdgDecoConfigure(Int is data, Int is deco, Int is mode){}

	## `libdecor_interface.error`
	held Function is decorError(Int is ctx, Int is err, Int is msg){}

	## `libdecor_frame_interface.configure`
	held Function is frameConfigure(Int is frame, Int is cfg, Int is userData){
		if { userData == 0 } then { return; }
		local Int is lw: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_LOGICAL_W);
		local Int is lh: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_LOGICAL_H);
		local Int is cw: if({ lw > 0 }, { lw }, { LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_WIDTH) });
		local Int is ch: if({ lh > 0 }, { lh }, { LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_HEIGHT) });
		local Boolean is gotSize: false;
		local Int is fGetSz: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_CFG_GET_CONTENT_SIZE);
		if { fGetSz != 0 && cfg != 0 } then {
			local Int is box: Mem:alloc(bytes: 8);
			if { box != 0 } then {
				Mem:storeI32(ptr: box, byteOffset: 0, val: 0);
				Mem:storeI32(ptr: box, byteOffset: 4, val: 0);
				local Int is ok: DynLib:callI32(fGetSz, cfg as RawPtr, frame as RawPtr, box as RawPtr, (box + 4) as RawPtr);
				local Int is gw: Mem:loadS32(ptr: box, byteOffset: 0);
				local Int is gh: Mem:loadS32(ptr: box, byteOffset: 4);
				Mem:free(ptr: box);
				if { ok != 0 && gw > 0 && gh > 0 } then {
					gotSize: true;
					local Int is guard: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_REQUESTED_GUARD);
					if { guard > 0 } then {
						local Int is rw: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_REQUESTED_W);
						local Int is rh: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_REQUESTED_H);
						if { gw == rw && gh == rh } then {
							LinuxWindowState:setI(w: userData, slot: LinuxWindowState:W_REQUESTED_GUARD, val: 0);
							cw: gw;
							ch: gh;
						} else {
							LinuxWindowState:setI(w: userData, slot: LinuxWindowState:W_REQUESTED_GUARD, val: guard - 1);
							cw: rw;
							ch: rh;
						}
					} else {
						cw: gw;
						ch: gh;
					}
				}
			}
		}
		local Int is reqW: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_REQ_W);
		local Int is reqH: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_REQ_H);
		if { LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_CONFIGURED) == 0 && !gotSize && (reqW < 0 || reqH < 0) } then {
			local Int is szBuf: Mem:alloc(bytes: 16);
			if { szBuf != 0 } then {
				LinuxWindowState:computeInitialLogicalSize(w: userData, reqW: reqW, reqH: reqH, outBuf: szBuf);
				cw: Mem:loadI64(ptr: szBuf, byteOffset: 0);
				ch: Mem:loadI64(ptr: szBuf, byteOffset: 8);
				Mem:free(ptr: szBuf);
			}
		}
		if { cw <= 0 } then { cw: 800; }
		if { ch <= 0 } then { ch: 600; }
		LinuxWindowState:setI(w: userData, slot: LinuxWindowState:W_LOGICAL_W, val: cw);
		LinuxWindowState:setI(w: userData, slot: LinuxWindowState:W_LOGICAL_H, val: ch);
		LinuxWindowState:syncBufferScaleAndSize(w: userData);
		if { LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_USE_VULKAN) == 0 } then {
			local Int is surf: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_SURFACE);
			local Int is buf: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_BUFFER);
			if { surf != 0 && buf != 0 } then {
				local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
				local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
				DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 1, 0 as RawPtr, sv, 0, buf as RawPtr, 0, 0);
				if { sv >= 4 } then {
					local Int is ww: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_WIDTH);
					local Int is wh: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_HEIGHT);
					DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 9, 0 as RawPtr, sv, 0, 0, 0, ww, wh);
				}
			}
		}
		local Int is fStNew: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_STATE_NEW);
		local Int is fCommit: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_FRAME_COMMIT);
		local Int is fStFree: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_LIBDECOR_STATE_FREE);
		if { fStNew != 0 && fCommit != 0 && fStFree != 0 } then {
			local Int is st: DynLib:callPtr(fStNew, cw, ch) as Int;
			DynLib:callVoid(fCommit, frame as RawPtr, st as RawPtr, cfg as RawPtr);
			DynLib:callVoid(fStFree, st as RawPtr);
		}
		LinuxWindowState:setI(w: userData, slot: LinuxWindowState:W_CONFIGURED, val: 1);
	}

	## `libdecor_frame_interface.close`
	held Function is frameClose(Int is frame, Int is userData){
		LinuxWindowShellCallbacks:xdgTopClose(data: userData, top: frame);
	}

	## `libdecor_frame_interface.commit`
	held Function is frameCommit(Int is frame, Int is userData){
		if { userData == 0 } then { return; }
		local Int is surf: LinuxWindowState:getI(w: userData, slot: LinuxWindowState:W_SURFACE);
		if { surf != 0 } then {
			local Int is fMarshal: LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FN_WL_PROXY_MARSHAL_FLAGS);
			local Int is sv: LinuxWindowState:proxyVersion(proxy: surf);
			DynLib:callVarI64(fMarshal, 5, surf as RawPtr, 6, 0 as RawPtr, sv, 0);
		}
	}

	## `libdecor_frame_interface.dismiss_popup`
	held Function is frameDismissPopup(Int is frame, Int is seat, Int is userData){}

	local held Function of Int is allocVtable(Int is count){
		local Int is p: Mem:alloc(bytes: count * 8);
		if { p != 0 } then { Mem:set(dst: p, byteVal: 0, bytes: count * 8); }
		return p;
	}

	local held Function is installInputVtables(){
		local Int is seatV: LinuxWindowShellCallbacks:allocVtable(count: 2);
		local RawPtr is fSeatCaps: LinuxWindowInputCallbacks:seatCaps;
		local RawPtr is fSeatName: LinuxWindowInputCallbacks:seatName;
		Mem:storeI64(ptr: seatV, byteOffset: 0, val: fSeatCaps as Int);
		Mem:storeI64(ptr: seatV, byteOffset: 8, val: fSeatName as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_SEAT, val: seatV);

		local Int is kbV: LinuxWindowShellCallbacks:allocVtable(count: 6);
		local RawPtr is fKbKeymap: LinuxWindowInputCallbacks:kbKeymap;
		local RawPtr is fKbEnter: LinuxWindowInputCallbacks:kbEnter;
		local RawPtr is fKbLeave: LinuxWindowInputCallbacks:kbLeave;
		local RawPtr is fKbKey: LinuxWindowInputCallbacks:kbKey;
		local RawPtr is fKbMods: LinuxWindowInputCallbacks:kbMods;
		local RawPtr is fKbRepeat: LinuxWindowInputCallbacks:kbRepeat;
		Mem:storeI64(ptr: kbV, byteOffset: 0, val: fKbKeymap as Int);
		Mem:storeI64(ptr: kbV, byteOffset: 8, val: fKbEnter as Int);
		Mem:storeI64(ptr: kbV, byteOffset: 16, val: fKbLeave as Int);
		Mem:storeI64(ptr: kbV, byteOffset: 24, val: fKbKey as Int);
		Mem:storeI64(ptr: kbV, byteOffset: 32, val: fKbMods as Int);
		Mem:storeI64(ptr: kbV, byteOffset: 40, val: fKbRepeat as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_KEYBOARD, val: kbV);

		local Int is ptrV: LinuxWindowShellCallbacks:allocVtable(count: 11);
		local RawPtr is fPtrEnt: LinuxWindowInputCallbacks:ptrEnter;
		local RawPtr is fPtrLv: LinuxWindowInputCallbacks:ptrLeave;
		local RawPtr is fPtrMot: LinuxWindowInputCallbacks:ptrMotion;
		local RawPtr is fPtrBtn: LinuxWindowInputCallbacks:ptrButton;
		local RawPtr is fPtrAx: LinuxWindowInputCallbacks:ptrAxis;
		local RawPtr is fPtrFr: LinuxWindowInputCallbacks:ptrFrame;
		local RawPtr is fPtrSrc: LinuxWindowInputCallbacks:ptrAxisSrc;
		local RawPtr is fPtrStp: LinuxWindowInputCallbacks:ptrAxisStop;
		local RawPtr is fPtrDsc: LinuxWindowInputCallbacks:ptrAxisDisc;
		local RawPtr is fPtr120: LinuxWindowInputCallbacks:ptrAxisV120;
		local RawPtr is fPtrRel: LinuxWindowInputCallbacks:ptrAxisRel;
		Mem:storeI64(ptr: ptrV, byteOffset: 0, val: fPtrEnt as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 8, val: fPtrLv as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 16, val: fPtrMot as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 24, val: fPtrBtn as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 32, val: fPtrAx as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 40, val: fPtrFr as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 48, val: fPtrSrc as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 56, val: fPtrStp as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 64, val: fPtrDsc as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 72, val: fPtr120 as Int);
		Mem:storeI64(ptr: ptrV, byteOffset: 80, val: fPtrRel as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_POINTER, val: ptrV);

		local Int is tchV: LinuxWindowShellCallbacks:allocVtable(count: 7);
		local RawPtr is fTDn: LinuxWindowInputCallbacks:touchDown;
		local RawPtr is fTUp: LinuxWindowInputCallbacks:touchUp;
		local RawPtr is fTMo: LinuxWindowInputCallbacks:touchMotion;
		local RawPtr is fTFr: LinuxWindowInputCallbacks:touchFrame;
		local RawPtr is fTCn: LinuxWindowInputCallbacks:touchCancel;
		local RawPtr is fTSh: LinuxWindowInputCallbacks:touchShape;
		local RawPtr is fTOr: LinuxWindowInputCallbacks:touchOrientation;
		Mem:storeI64(ptr: tchV, byteOffset: 0, val: fTDn as Int);
		Mem:storeI64(ptr: tchV, byteOffset: 8, val: fTUp as Int);
		Mem:storeI64(ptr: tchV, byteOffset: 16, val: fTMo as Int);
		Mem:storeI64(ptr: tchV, byteOffset: 24, val: fTFr as Int);
		Mem:storeI64(ptr: tchV, byteOffset: 32, val: fTCn as Int);
		Mem:storeI64(ptr: tchV, byteOffset: 40, val: fTSh as Int);
		Mem:storeI64(ptr: tchV, byteOffset: 48, val: fTOr as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_TOUCH, val: tchV);

		local Int is pncV: LinuxWindowShellCallbacks:allocVtable(count: 3);
		local RawPtr is fPBg: LinuxWindowInputCallbacks:pinchBegin;
		local RawPtr is fPUp: LinuxWindowInputCallbacks:pinchUpdate;
		local RawPtr is fPEn: LinuxWindowInputCallbacks:pinchEnd;
		Mem:storeI64(ptr: pncV, byteOffset: 0, val: fPBg as Int);
		Mem:storeI64(ptr: pncV, byteOffset: 8, val: fPUp as Int);
		Mem:storeI64(ptr: pncV, byteOffset: 16, val: fPEn as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_PINCH, val: pncV);

		local Int is doV: LinuxWindowShellCallbacks:allocVtable(count: 3);
		local RawPtr is fDoOff: LinuxWindowInputCallbacks:dataOfferOffer;
		local RawPtr is fDoSa: LinuxWindowInputCallbacks:dataOfferSrcActions;
		local RawPtr is fDoAct: LinuxWindowInputCallbacks:dataOfferAction;
		Mem:storeI64(ptr: doV, byteOffset: 0, val: fDoOff as Int);
		Mem:storeI64(ptr: doV, byteOffset: 8, val: fDoSa as Int);
		Mem:storeI64(ptr: doV, byteOffset: 16, val: fDoAct as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_DATA_OFFER, val: doV);

		local Int is ddV: LinuxWindowShellCallbacks:allocVtable(count: 6);
		local RawPtr is fDdOff: LinuxWindowInputCallbacks:dataDevOffer;
		local RawPtr is fDdEnt: LinuxWindowInputCallbacks:dataDevEnter;
		local RawPtr is fDdLv: LinuxWindowInputCallbacks:dataDevLeave;
		local RawPtr is fDdMot: LinuxWindowInputCallbacks:dataDevMotion;
		local RawPtr is fDdDrp: LinuxWindowInputCallbacks:dataDevDrop;
		local RawPtr is fDdSel: LinuxWindowInputCallbacks:dataDevSelection;
		Mem:storeI64(ptr: ddV, byteOffset: 0, val: fDdOff as Int);
		Mem:storeI64(ptr: ddV, byteOffset: 8, val: fDdEnt as Int);
		Mem:storeI64(ptr: ddV, byteOffset: 16, val: fDdLv as Int);
		Mem:storeI64(ptr: ddV, byteOffset: 24, val: fDdMot as Int);
		Mem:storeI64(ptr: ddV, byteOffset: 32, val: fDdDrp as Int);
		Mem:storeI64(ptr: ddV, byteOffset: 40, val: fDdSel as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_DATA_DEVICE, val: ddV);

		local Int is dsV: LinuxWindowShellCallbacks:allocVtable(count: 6);
		local RawPtr is fDsTgt: LinuxWindowInputCallbacks:dataSrcTarget;
		local RawPtr is fDsSnd: LinuxWindowInputCallbacks:dataSrcSend;
		local RawPtr is fDsCan: LinuxWindowInputCallbacks:dataSrcCancelled;
		local RawPtr is fDsDrp: LinuxWindowInputCallbacks:dataSrcDndDrop;
		local RawPtr is fDsFin: LinuxWindowInputCallbacks:dataSrcDndFin;
		local RawPtr is fDsAct: LinuxWindowInputCallbacks:dataSrcAction;
		Mem:storeI64(ptr: dsV, byteOffset: 0, val: fDsTgt as Int);
		Mem:storeI64(ptr: dsV, byteOffset: 8, val: fDsSnd as Int);
		Mem:storeI64(ptr: dsV, byteOffset: 16, val: fDsCan as Int);
		Mem:storeI64(ptr: dsV, byteOffset: 24, val: fDsDrp as Int);
		Mem:storeI64(ptr: dsV, byteOffset: 32, val: fDsFin as Int);
		Mem:storeI64(ptr: dsV, byteOffset: 40, val: fDsAct as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_DATA_SOURCE, val: dsV);
	}

	local held Function is installShellVtables(){
		local Int is regV: LinuxWindowShellCallbacks:allocVtable(count: 2);
		local RawPtr is fRegGl: LinuxWindowShellCallbacks:regGlobal;
		local RawPtr is fRegRm: LinuxWindowShellCallbacks:regRemove;
		Mem:storeI64(ptr: regV, byteOffset: 0, val: fRegGl as Int);
		Mem:storeI64(ptr: regV, byteOffset: 8, val: fRegRm as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_REGISTRY, val: regV);

		local Int is outV: LinuxWindowShellCallbacks:allocVtable(count: 4);
		local RawPtr is fOutGeo: LinuxWindowShellCallbacks:outputGeometry;
		local RawPtr is fOutMod: LinuxWindowShellCallbacks:outputMode;
		local RawPtr is fOutDn: LinuxWindowShellCallbacks:outputDone;
		local RawPtr is fOutSc: LinuxWindowShellCallbacks:outputScale;
		Mem:storeI64(ptr: outV, byteOffset: 0, val: fOutGeo as Int);
		Mem:storeI64(ptr: outV, byteOffset: 8, val: fOutMod as Int);
		Mem:storeI64(ptr: outV, byteOffset: 16, val: fOutDn as Int);
		Mem:storeI64(ptr: outV, byteOffset: 24, val: fOutSc as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_OUTPUT, val: outV);

		local Int is surfV: LinuxWindowShellCallbacks:allocVtable(count: 4);
		local RawPtr is fSEnt: LinuxWindowShellCallbacks:surfEnter;
		local RawPtr is fSLv: LinuxWindowShellCallbacks:surfLeave;
		local RawPtr is fSPs: LinuxWindowShellCallbacks:surfPrefScale;
		local RawPtr is fSPt: LinuxWindowShellCallbacks:surfPrefTransform;
		Mem:storeI64(ptr: surfV, byteOffset: 0, val: fSEnt as Int);
		Mem:storeI64(ptr: surfV, byteOffset: 8, val: fSLv as Int);
		Mem:storeI64(ptr: surfV, byteOffset: 16, val: fSPs as Int);
		Mem:storeI64(ptr: surfV, byteOffset: 24, val: fSPt as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_SURFACE, val: surfV);

		local Int is fsV: LinuxWindowShellCallbacks:allocVtable(count: 1);
		local RawPtr is fFsPs: LinuxWindowShellCallbacks:fracPrefScale;
		Mem:storeI64(ptr: fsV, byteOffset: 0, val: fFsPs as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_FRAC_SCALE, val: fsV);

		local Int is wmV: LinuxWindowShellCallbacks:allocVtable(count: 1);
		local RawPtr is fWmPg: LinuxWindowShellCallbacks:xdgWmPing;
		Mem:storeI64(ptr: wmV, byteOffset: 0, val: fWmPg as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_XDG_WM_BASE, val: wmV);

		local Int is xsV: LinuxWindowShellCallbacks:allocVtable(count: 1);
		local RawPtr is fXsCf: LinuxWindowShellCallbacks:xdgSurfConfigure;
		Mem:storeI64(ptr: xsV, byteOffset: 0, val: fXsCf as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_XDG_SURFACE, val: xsV);

		local Int is xtV: LinuxWindowShellCallbacks:allocVtable(count: 4);
		local RawPtr is fXtCf: LinuxWindowShellCallbacks:xdgTopConfigure;
		local RawPtr is fXtCl: LinuxWindowShellCallbacks:xdgTopClose;
		local RawPtr is fXtBd: LinuxWindowShellCallbacks:xdgTopBounds;
		local RawPtr is fXtCp: LinuxWindowShellCallbacks:xdgTopCaps;
		Mem:storeI64(ptr: xtV, byteOffset: 0, val: fXtCf as Int);
		Mem:storeI64(ptr: xtV, byteOffset: 8, val: fXtCl as Int);
		Mem:storeI64(ptr: xtV, byteOffset: 16, val: fXtBd as Int);
		Mem:storeI64(ptr: xtV, byteOffset: 24, val: fXtCp as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_XDG_TOPLEVEL, val: xtV);

		local Int is zdV: LinuxWindowShellCallbacks:allocVtable(count: 1);
		local RawPtr is fZdCf: LinuxWindowShellCallbacks:zxdgDecoConfigure;
		Mem:storeI64(ptr: zdV, byteOffset: 0, val: fZdCf as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_ZXDG_DECO, val: zdV);

		local Int is decV: LinuxWindowShellCallbacks:allocVtable(count: 11);
		local RawPtr is fDecErr: LinuxWindowShellCallbacks:decorError;
		Mem:storeI64(ptr: decV, byteOffset: 0, val: fDecErr as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_LIBDECOR, val: decV);

		local Int is frV: LinuxWindowShellCallbacks:allocVtable(count: 14);
		local RawPtr is fFrCf: LinuxWindowShellCallbacks:frameConfigure;
		local RawPtr is fFrCl: LinuxWindowShellCallbacks:frameClose;
		local RawPtr is fFrCm: LinuxWindowShellCallbacks:frameCommit;
		local RawPtr is fFrDp: LinuxWindowShellCallbacks:frameDismissPopup;
		Mem:storeI64(ptr: frV, byteOffset: 0, val: fFrCf as Int);
		Mem:storeI64(ptr: frV, byteOffset: 8, val: fFrCl as Int);
		Mem:storeI64(ptr: frV, byteOffset: 16, val: fFrCm as Int);
		Mem:storeI64(ptr: frV, byteOffset: 24, val: fFrDp as Int);
		LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:LST_LIBDECOR_FRAME, val: frV);
	}

	## Populates all 18 Wayland/libdecor listener vtables in [LinuxWaylandRuntime] once.
	Function is ensureListeners(){
		LinuxWaylandRuntime:shared:initLock:lock();
		if { LinuxWaylandRuntime:get(slot: LinuxWaylandRuntime:FLAG_LISTENERS_INSTALLED) == 0 } then {
			LinuxWindowShellCallbacks:installInputVtables();
			LinuxWindowShellCallbacks:installShellVtables();
			LinuxWaylandRuntime:set(slot: LinuxWaylandRuntime:FLAG_LISTENERS_INSTALLED, val: 1);
		}
		LinuxWaylandRuntime:shared:initLock:unlock();
	}
}
