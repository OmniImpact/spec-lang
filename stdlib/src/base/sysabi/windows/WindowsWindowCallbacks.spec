#! Package base:sysabi:windows
#! Flat C-ABI Win32 `WndProc` callback handling input, resize, DPI, drop files, paint, and close.

Class is WindowsWindowCallbacks{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'windows', [WindowsWindowLayout, WindowsWindowState]]
	];

	# Native table slots (8 bytes each, 23 slots = 184 bytes):
	#  0: DefWindowProcW, 1: GetWindowLongPtrW, 2: DestroyWindow, 3: SetCapture, 4: ReleaseCapture
	#  5: TrackMouseEvent, 6: GetKeyState, 7: MapVirtualKeyW, 8: SetCursor, 9: BeginPaint
	# 10: EndPaint, 11: StretchDIBits, 12: SetWindowPos, 13: DragQueryFileW, 14: DragFinish
	# 15: WideCharToMultiByte, 16: SetTimer, 17: KillTimer, 18: SwitchToFiber
	# 19: PeekMessageW, 20: MsgWaitForMultipleObjects, 21: TranslateMessage, 22: DispatchMessageW
	held Int is fnTable: WindowsWindowCallbacks():buildTable();

	Function of Int is buildTable(){
		local Int is u32: DynLib:open(path: 'user32.dll');
		local Int is g32: DynLib:open(path: 'gdi32.dll');
		local Int is s32: DynLib:open(path: 'shell32.dll');
		local Int is k32: DynLib:open(path: 'kernel32.dll');
		if { u32 == 0 || g32 == 0 || s32 == 0 || k32 == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 184);
		if { t == 0 } then { return 0; }
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_DEFWINDOWPROCW));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_GETWINDOWLONGPTRW));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_DESTROYWINDOW));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETCAPTURE));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_RELEASECAPTURE));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_TRACKMOUSEEVENT));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_GETKEYSTATE));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_MAPVIRTUALKEYW));
		Mem:storeI64(ptr: t, byteOffset: 64, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETCURSOR));
		Mem:storeI64(ptr: t, byteOffset: 72, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_BEGINPAINT));
		Mem:storeI64(ptr: t, byteOffset: 80, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_ENDPAINT));
		Mem:storeI64(ptr: t, byteOffset: 88, val: DynLib:sym(handle: g32, name: 'StretchDIBits'));
		Mem:storeI64(ptr: t, byteOffset: 96, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETWINDOWPOS));
		Mem:storeI64(ptr: t, byteOffset: 104, val: DynLib:sym(handle: s32, name: 'DragQueryFileW'));
		Mem:storeI64(ptr: t, byteOffset: 112, val: DynLib:sym(handle: s32, name: 'DragFinish'));
		Mem:storeI64(ptr: t, byteOffset: 120, val: DynLib:sym(handle: k32, name: 'WideCharToMultiByte'));
		Mem:storeI64(ptr: t, byteOffset: 128, val: DynLib:sym(handle: u32, name: 'SetTimer'));
		Mem:storeI64(ptr: t, byteOffset: 136, val: DynLib:sym(handle: u32, name: 'KillTimer'));
		Mem:storeI64(ptr: t, byteOffset: 144, val: DynLib:sym(handle: k32, name: 'SwitchToFiber'));
		Mem:storeI64(ptr: t, byteOffset: 152, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_PEEKMESSAGEW));
		Mem:storeI64(ptr: t, byteOffset: 160, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_MSGWAITFORMULTIPLEOBJECTS));
		Mem:storeI64(ptr: t, byteOffset: 168, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_TRANSLATEMESSAGE));
		Mem:storeI64(ptr: t, byteOffset: 176, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_DISPATCHMESSAGEW));
		return t;
	}

	local held Function of Int is fnAt(Int is slot){
		local Int is t: WindowsWindowCallbacks:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local held Function of Int is signExtend16(Int is v){
		local Int is u: v & 65535;
		if { u >= 32768 } then { return u - 65536; }
		return u;
	}

	local held Function of Int is queryMods(){
		local Int is fKey: WindowsWindowCallbacks:fnAt(slot: 6);
		if { fKey == 0 } then { return 0; }
		local Int is mods: 0;
		if { (DynLib:callI32(fKey, WindowsWindowLayout:VK_SHIFT) & 32768) != 0 } then { mods: mods | 1; }
		if { (DynLib:callI32(fKey, WindowsWindowLayout:VK_CONTROL) & 32768) != 0 } then { mods: mods | 2; }
		if { (DynLib:callI32(fKey, WindowsWindowLayout:VK_MENU) & 32768) != 0 } then { mods: mods | 4; }
		local Int is lw: DynLib:callI32(fKey, WindowsWindowLayout:VK_LWIN) & 32768;
		local Int is rw: DynLib:callI32(fKey, WindowsWindowLayout:VK_RWIN) & 32768;
		if { lw != 0 || rw != 0 } then { mods: mods | 8; }
		return mods;
	}

	local held Function of Int is vkToKey(Int is vk){
		if { vk == WindowsWindowLayout:VK_ESCAPE } then { return 27; }
		if { vk == WindowsWindowLayout:VK_RETURN } then { return 13; }
		if { vk == WindowsWindowLayout:VK_BACK } then { return 8; }
		if { vk == WindowsWindowLayout:VK_TAB } then { return 9; }
		if { vk == WindowsWindowLayout:VK_DELETE } then { return 127; }
		if { vk == WindowsWindowLayout:VK_UP } then { return 1001; }
		if { vk == WindowsWindowLayout:VK_DOWN } then { return 1002; }
		if { vk == WindowsWindowLayout:VK_LEFT } then { return 1003; }
		if { vk == WindowsWindowLayout:VK_RIGHT } then { return 1004; }
		if { vk == WindowsWindowLayout:VK_HOME } then { return 1005; }
		if { vk == WindowsWindowLayout:VK_END } then { return 1006; }
		if { vk == WindowsWindowLayout:VK_PRIOR } then { return 1007; }
		if { vk == WindowsWindowLayout:VK_NEXT } then { return 1008; }
		if { vk >= 65 && vk <= 90 } then { return vk + 32; }
		if { vk >= 48 && vk <= 57 } then { return vk; }
		if { vk == WindowsWindowLayout:VK_SPACE } then { return 32; }
		local Int is fMap: WindowsWindowCallbacks:fnAt(slot: 7);
		if { fMap != 0 } then {
			local Int is ch: DynLib:callU32(fMap, vk & 4294967295, WindowsWindowLayout:MAPVK_VK_TO_CHAR) & 65535;
			if { ch >= 32 && ch < 127 } then { return ch; }
		}
		return 0;
	}

	local held Function is handleMouseMove(Int is slot, RawPtr is hwnd, Int is lp){
		local Int is x: WindowsWindowCallbacks:signExtend16(v: lp);
		local Int is y: WindowsWindowCallbacks:signExtend16(v: lp >> 16);
		if { Mem:loadS32(ptr: slot, byteOffset: 20) == 0 } then {
			Mem:storeI32(ptr: slot, byteOffset: 20, val: 1);
			local Int is fTme: WindowsWindowCallbacks:fnAt(slot: 5);
			if { fTme != 0 } then {
				local Int is tme: Mem:alloc(bytes: WindowsWindowLayout:SIZE_TRACKMOUSEEVENT);
				if { tme != 0 } then {
					Mem:set(dst: tme, byteVal: 0, bytes: WindowsWindowLayout:SIZE_TRACKMOUSEEVENT);
					Mem:storeI32(ptr: tme, byteOffset: WindowsWindowLayout:OFF_TRACKMOUSEEVENT_CBSIZE, val: WindowsWindowLayout:SIZE_TRACKMOUSEEVENT);
					Mem:storeI32(ptr: tme, byteOffset: WindowsWindowLayout:OFF_TRACKMOUSEEVENT_DWFLAGS, val: WindowsWindowLayout:TME_LEAVE);
					Mem:storeI64(ptr: tme, byteOffset: WindowsWindowLayout:OFF_TRACKMOUSEEVENT_HWNDTRACK, val: hwnd as Int);
					DynLib:callI32(fTme, tme as RawPtr);
					Mem:free(ptr: tme);
				}
			}
			WindowsWindowState:pushEvent(slot: slot, kind: 10, a: 1, b: x, c: y, d: 0);
		}
		Mem:storeI32(ptr: slot, byteOffset: 100, val: x);
		Mem:storeI32(ptr: slot, byteOffset: 104, val: y);
		WindowsWindowState:pushEvent(slot: slot, kind: 1, a: x, b: y, c: 0, d: 0);
	}

	local held Function is handleMouseButton(Int is slot, RawPtr is hwnd, Int is msg, Int is lp){
		local Int is x: WindowsWindowCallbacks:signExtend16(v: lp);
		local Int is y: WindowsWindowCallbacks:signExtend16(v: lp >> 16);
		local Boolean is isLeft: msg == WindowsWindowLayout:WM_LBUTTONDOWN || msg == WindowsWindowLayout:WM_LBUTTONUP;
		local Boolean is isDown: msg == WindowsWindowLayout:WM_LBUTTONDOWN || msg == WindowsWindowLayout:WM_RBUTTONDOWN;
		local Int is btn: if({ isLeft }, { 272 }, { 273 });
		local Int is st: if({ isDown }, { 1 }, { 0 });
		Mem:storeI32(ptr: slot, byteOffset: 100, val: x);
		Mem:storeI32(ptr: slot, byteOffset: 104, val: y);
		Mem:storeI32(ptr: slot, byteOffset: 140, val: WindowsWindowCallbacks:queryMods());
		WindowsWindowState:pushEvent(slot: slot, kind: 2, a: btn, b: st, c: x, d: y);
		if { isLeft && isDown } then {
			Mem:storeI32(ptr: slot, byteOffset: 16, val: 1);
			Mem:storeI32(ptr: slot, byteOffset: 24, val: 1);
			Mem:storeI32(ptr: slot, byteOffset: 108, val: x);
			Mem:storeI32(ptr: slot, byteOffset: 112, val: y);
			local Int is fCap: WindowsWindowCallbacks:fnAt(slot: 3);
			if { fCap != 0 } then { DynLib:callPtr(fCap, hwnd); }
		} else if { isLeft } then {
			Mem:storeI32(ptr: slot, byteOffset: 16, val: 0);
			local Int is fRel: WindowsWindowCallbacks:fnAt(slot: 4);
			if { fRel != 0 } then { DynLib:callI32(fRel); }
		} else if { isDown } then {
			Mem:storeI32(ptr: slot, byteOffset: 28, val: 1);
			Mem:storeI32(ptr: slot, byteOffset: 116, val: x);
			Mem:storeI32(ptr: slot, byteOffset: 120, val: y);
		}
	}

	local held Function is handleWheel(Int is slot, Int is wp, Int is isHoriz){
		local Int is rawDelta: WindowsWindowCallbacks:signExtend16(v: wp >> 16);
		local Int is mods: WindowsWindowCallbacks:queryMods();
		Mem:storeI32(ptr: slot, byteOffset: 140, val: mods);
		local Int is axis: if({ isHoriz != 0 || (mods & 1) != 0 }, { 1 }, { 0 });
		local Int is remOff: if({ axis != 0 }, { 132 }, { 128 });
		local Int is accOff: if({ axis != 0 }, { 124 }, { 128 });
		local Int is delta: -rawDelta;
		if { delta != 0 } then {
			local Int is prevAcc: Mem:loadS32(ptr: slot, byteOffset: accOff);
			local Int is steps: (delta + Mem:loadS32(ptr: slot, byteOffset: remOff)) / 120;
			Mem:storeI32(ptr: slot, byteOffset: remOff, val: (delta + Mem:loadS32(ptr: slot, byteOffset: remOff)) % 120);
			Mem:storeI32(ptr: slot, byteOffset: accOff, val: prevAcc + steps);
			WindowsWindowState:pushEvent(slot: slot, kind: 3, a: axis, b: delta, c: 0, d: 0);
		}
	}

	local held Function is handleChar(Int is slot, Int is wp){
		local Int is u: wp & 65535;
		if { u >= 55296 && u <= 56319 } then {
			Mem:storeI32(ptr: slot, byteOffset: 144, val: u);
			return;
		}
		local Int is cp: u;
		if { u >= 56320 && u <= 57343 } then {
			local Int is hi: Mem:loadS32(ptr: slot, byteOffset: 144);
			Mem:storeI32(ptr: slot, byteOffset: 144, val: 0);
			if { hi >= 55296 && hi <= 56319 } then {
				cp: 65536 + ((hi - 55296) << 10) + (u - 56320);
			} else {
				return;
			}
		} else {
			Mem:storeI32(ptr: slot, byteOffset: 144, val: 0);
		}
		if { cp >= 32 && cp != 127 } then {
			WindowsWindowState:pushChar(slot: slot, cp: cp);
			WindowsWindowState:pushEvent(slot: slot, kind: 5, a: cp, b: 0, c: 0, d: 0);
		}
	}

	local held Function is handleDropFiles(Int is slot, Int is wp){
		local Int is fQuery: WindowsWindowCallbacks:fnAt(slot: 13);
		local Int is fFinish: WindowsWindowCallbacks:fnAt(slot: 14);
		local Int is fW2M: WindowsWindowCallbacks:fnAt(slot: 15);
		if { fQuery == 0 || fFinish == 0 } then { return; }
		local Int is count: DynLib:callU32(fQuery, wp as RawPtr, 4294967295, 0 as RawPtr, 0) & 4294967295;
		if { fW2M != 0 && count > 0 } then {
			local Int is wBuf: Mem:alloc(bytes: 2048);
			local Int is uBuf: Mem:alloc(bytes: 1024);
			if { wBuf != 0 && uBuf != 0 } then {
				local Int is i: 0;
				while { i < count } {
					local Int is wn: DynLib:callU32(fQuery, wp as RawPtr, i, wBuf as RawPtr, 1024) & 4294967295;
					if { wn > 0 } then {
						local Int is un: DynLib:callI32(
							fW2M, 65001, 0, wBuf as RawPtr, -1,
							uBuf as RawPtr, 1024, 0 as RawPtr, 0 as RawPtr
						);
						if { un > 1 } then {
							WindowsWindowState:pushDropPath(slot: slot, utf8Cstr: uBuf);
						}
					}
					i++;
				}
			}
			if { wBuf != 0 } then { Mem:free(ptr: wBuf); }
			if { uBuf != 0 } then { Mem:free(ptr: uBuf); }
		}
		DynLib:callVoid(fFinish, wp as RawPtr);
	}

	local held Function is handlePaint(Int is slot, RawPtr is hwnd){
		local Int is fBegin: WindowsWindowCallbacks:fnAt(slot: 9);
		local Int is fEnd: WindowsWindowCallbacks:fnAt(slot: 10);
		local Int is fStretch: WindowsWindowCallbacks:fnAt(slot: 11);
		if { fBegin == 0 || fEnd == 0 } then { return; }
		local Int is ps: Mem:alloc(bytes: WindowsWindowLayout:SIZE_PAINTSTRUCT);
		if { ps == 0 } then { return; }
		local RawPtr is hdc: DynLib:callPtr(fBegin, hwnd, ps as RawPtr);
		local Int is pix: Mem:loadI64(ptr: slot, byteOffset: 224);
		local Int is pw: Mem:loadS32(ptr: slot, byteOffset: 232);
		local Int is ph: Mem:loadS32(ptr: slot, byteOffset: 236);
		if { (hdc as Int) != 0 && fStretch != 0 && pix != 0 && pw > 0 && ph > 0 } then {
			local Int is bmi: Mem:alloc(bytes: WindowsWindowLayout:SIZE_BITMAPINFO);
			if { bmi != 0 } then {
				Mem:set(dst: bmi, byteVal: 0, bytes: WindowsWindowLayout:SIZE_BITMAPINFO);
				Mem:storeI32(ptr: bmi, byteOffset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BISIZE, val: WindowsWindowLayout:SIZE_BITMAPINFOHEADER);
				Mem:storeI32(ptr: bmi, byteOffset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIWIDTH, val: pw);
				Mem:storeI32(ptr: bmi, byteOffset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIHEIGHT, val: -ph);
				Mem:storeByte(ptr: bmi, byteOffset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIPLANES, val: 1);
				Mem:storeByte(ptr: bmi, byteOffset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIBITCOUNT, val: 32);
				DynLib:callI32(
					fStretch, hdc, 0, 0, pw, ph,
					0, 0, pw, ph, pix as RawPtr, bmi as RawPtr,
					WindowsWindowLayout:DIB_RGB_COLORS, WindowsWindowLayout:SRCCOPY
				);
				Mem:free(ptr: bmi);
			}
		}
		DynLib:callI32(fEnd, hwnd, ps as RawPtr);
		Mem:free(ptr: ps);
	}

	local held Function is yieldModal(){
		local Int is fs: WindowsWindowState:fiberState;
		if { fs == 0 || Mem:loadS32(ptr: fs, byteOffset: 16) == 0 || Mem:loadS32(ptr: fs, byteOffset: 24) == 0 } then { return; }
		local Int is mainF: Mem:loadI64(ptr: fs, byteOffset: 0);
		local Int is fSwitch: WindowsWindowCallbacks:fnAt(slot: 18);
		if { mainF != 0 && fSwitch != 0 } then { DynLib:callVoid(fSwitch, mainF as RawPtr); }
	}

	local held Function of Int is handleSizeMove(Int is slot, RawPtr is hwnd, Int is msg, Int is wp){
		local Int is fs: WindowsWindowState:fiberState;
		if { msg == 561 } then {
			# WM_ENTERSIZEMOVE: only enter fiber-yielding modal loop when pumping inside msgFiber.
			if { fs != 0 && Mem:loadS32(ptr: fs, byteOffset: 24) != 0 } then {
				Mem:storeI32(ptr: fs, byteOffset: 16, val: 1);
				local Int is fSetTmr: WindowsWindowCallbacks:fnAt(slot: 16);
				if { fSetTmr != 0 } then { DynLib:callPtr(fSetTmr, hwnd, 1, 16, 0 as RawPtr); }
			}
			return 1;
		}
		if { msg == 562 } then {
			# WM_EXITSIZEMOVE
			local Int is fKillTmr: WindowsWindowCallbacks:fnAt(slot: 17);
			if { fKillTmr != 0 } then { DynLib:callI32(fKillTmr, hwnd, 1); }
			if { fs != 0 } then { Mem:storeI32(ptr: fs, byteOffset: 16, val: 0); }
			return 1;
		}
		if { msg == 275 && wp == 1 && fs != 0 && Mem:loadS32(ptr: fs, byteOffset: 16) != 0 } then {
			# WM_TIMER
			WindowsWindowCallbacks:yieldModal();
			return 1;
		}
		return 0;
	}

	local held Function is handleDpiChanged(Int is slot, RawPtr is hwnd, Int is wp, Int is lp){
		local Int is newDpi: wp & 65535;
		if { newDpi > 0 } then { Mem:storeI32(ptr: slot, byteOffset: 96, val: newDpi); }
		local Int is fPos: WindowsWindowCallbacks:fnAt(slot: 12);
		if { fPos != 0 && lp != 0 } then {
			local Int is rx: Mem:loadS32(ptr: lp, byteOffset: 0);
			local Int is ry: Mem:loadS32(ptr: lp, byteOffset: 4);
			local Int is rw: Mem:loadS32(ptr: lp, byteOffset: 8) - rx;
			local Int is rh: Mem:loadS32(ptr: lp, byteOffset: 12) - ry;
			DynLib:callI32(fPos, hwnd, 0 as RawPtr, rx, ry, rw, rh, WindowsWindowLayout:SWP_NOZORDER | WindowsWindowLayout:SWP_NOACTIVATE);
		}
	}

	## Flat C-ABI Win32 fiber entry point (`LPFIBER_START_ROUTINE`) pumping messages and yielding on modal resize.
	held Function is msgFiberProc(RawPtr is param){
		local Int is fs: WindowsWindowState:fiberState;
		local Int is fPeek: WindowsWindowCallbacks:fnAt(slot: 19);
		local Int is fWait: WindowsWindowCallbacks:fnAt(slot: 20);
		local Int is fTrans: WindowsWindowCallbacks:fnAt(slot: 21);
		local Int is fDisp: WindowsWindowCallbacks:fnAt(slot: 22);
		local Int is fSwitch: WindowsWindowCallbacks:fnAt(slot: 18);
		if { fs == 0 || fPeek == 0 || fTrans == 0 || fDisp == 0 || fSwitch == 0 } then { return; }
		local Int is msg: Mem:alloc(bytes: WindowsWindowLayout:SIZE_MSG);
		if { msg == 0 } then { return; }
		while { true } {
			local Int is tMs: Mem:loadS32(ptr: fs, byteOffset: 20);
			if { tMs > 0 && fWait != 0 && DynLib:callI32(fPeek, msg as RawPtr, 0 as RawPtr, 0, 0, 0) == 0 } then {
				# QS_ALLINPUT = 0x04FF
				DynLib:callU32(fWait, 0, 0 as RawPtr, 0, tMs & 4294967295, 1279);
			}
			while { DynLib:callI32(fPeek, msg as RawPtr, 0 as RawPtr, 0, 0, WindowsWindowLayout:PM_REMOVE) != 0 } {
				DynLib:callI32(fTrans, msg as RawPtr);
				DynLib:callI64(fDisp, msg as RawPtr);
			}
			Mem:storeI32(ptr: fs, byteOffset: 16, val: 0);
			local Int is mainF: Mem:loadI64(ptr: fs, byteOffset: 0);
			if { mainF != 0 } then { DynLib:callVoid(fSwitch, mainF as RawPtr); }
		}
	}

	## Flat C-ABI Win32 window procedure (`WNDPROC`).
	held Function of Int is wndProc(RawPtr is hwnd, Int32 is msg32, Int is wp, Int is lp){
		local Int is fDef: WindowsWindowCallbacks:fnAt(slot: 0);
		local Int is fGetData: WindowsWindowCallbacks:fnAt(slot: 1);
		local Int is msg: (msg32 as Int) & 4294967295;
		local Int is slot: if({ fGetData != 0 }, { DynLib:callI64(fGetData, hwnd, WindowsWindowLayout:GWLP_USERDATA) }, { 0 });
		if { slot == 0 } then {
			return if({ fDef != 0 }, { DynLib:callI64(fDef, hwnd, msg32, wp, lp) }, { 0 });
		}
		if { msg == WindowsWindowLayout:WM_CLOSE } then {
			if { Mem:loadS32(ptr: slot, byteOffset: 8) != 0 } then {
				Mem:storeI32(ptr: slot, byteOffset: 12, val: 1);
				return 0;
			}
			local Int is fDest: WindowsWindowCallbacks:fnAt(slot: 2);
			if { fDest != 0 } then { DynLib:callI32(fDest, hwnd); }
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_DESTROY } then {
			local Int is fs: WindowsWindowState:fiberState;
			if { fs != 0 && Mem:loadS32(ptr: fs, byteOffset: 16) != 0 } then {
				local Int is fKillTmr: WindowsWindowCallbacks:fnAt(slot: 17);
				if { fKillTmr != 0 } then { DynLib:callI32(fKillTmr, hwnd, 1); }
				Mem:storeI32(ptr: fs, byteOffset: 16, val: 0);
			}
			Mem:storeI32(ptr: slot, byteOffset: 4, val: 1);
			return 0;
		}
		if { WindowsWindowCallbacks:handleSizeMove(slot: slot, hwnd: hwnd, msg: msg, wp: wp) != 0 } then {
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_SIZE } then {
			local Int is nw: lp & 65535;
			local Int is nh: (lp >> 16) & 65535;
			if { nw > 0 && nh > 0 } then {
				Mem:storeI32(ptr: slot, byteOffset: 80, val: nw);
				Mem:storeI32(ptr: slot, byteOffset: 84, val: nh);
			}
			WindowsWindowCallbacks:yieldModal();
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_DPICHANGED } then {
			WindowsWindowCallbacks:handleDpiChanged(slot: slot, hwnd: hwnd, wp: wp, lp: lp);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_GETMINMAXINFO && lp != 0 } then {
			local Int is minW: Mem:loadS32(ptr: slot, byteOffset: 88);
			local Int is minH: Mem:loadS32(ptr: slot, byteOffset: 92);
			if { minW > 0 } then { Mem:storeI32(ptr: lp, byteOffset: WindowsWindowLayout:OFF_MINMAXINFO_PTMINTRACKSIZE, val: minW); }
			if { minH > 0 } then { Mem:storeI32(ptr: lp, byteOffset: WindowsWindowLayout:OFF_MINMAXINFO_PTMINTRACKSIZE + 4, val: minH); }
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_SETFOCUS } then {
			WindowsWindowState:pushEvent(slot: slot, kind: 11, a: 1, b: 0, c: 0, d: 0);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_KILLFOCUS } then {
			WindowsWindowState:pushEvent(slot: slot, kind: 11, a: 0, b: 0, c: 0, d: 0);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_MOUSEMOVE } then {
			WindowsWindowCallbacks:handleMouseMove(slot: slot, hwnd: hwnd, lp: lp);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_MOUSELEAVE } then {
			Mem:storeI32(ptr: slot, byteOffset: 20, val: 0);
			local Int is px: Mem:loadS32(ptr: slot, byteOffset: 100);
			local Int is py: Mem:loadS32(ptr: slot, byteOffset: 104);
			WindowsWindowState:pushEvent(slot: slot, kind: 10, a: 0, b: px, c: py, d: 0);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_LBUTTONDOWN || msg == WindowsWindowLayout:WM_LBUTTONUP ||
			msg == WindowsWindowLayout:WM_RBUTTONDOWN || msg == WindowsWindowLayout:WM_RBUTTONUP } then {
			WindowsWindowCallbacks:handleMouseButton(slot: slot, hwnd: hwnd, msg: msg, lp: lp);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_MOUSEWHEEL } then {
			WindowsWindowCallbacks:handleWheel(slot: slot, wp: wp, isHoriz: 0);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_MOUSEHWHEEL } then {
			WindowsWindowCallbacks:handleWheel(slot: slot, wp: wp, isHoriz: 1);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_KEYDOWN || msg == WindowsWindowLayout:WM_SYSKEYDOWN } then {
			Mem:storeI32(ptr: slot, byteOffset: 140, val: WindowsWindowCallbacks:queryMods());
			local Int is kc: WindowsWindowCallbacks:vkToKey(vk: wp);
			if { kc != 0 } then {
				WindowsWindowState:pushKey(slot: slot, keyCode: kc);
				WindowsWindowState:pushEvent(slot: slot, kind: 4, a: kc, b: 1, c: Mem:loadS32(ptr: slot, byteOffset: 140), d: 0);
			}
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_KEYUP || msg == WindowsWindowLayout:WM_SYSKEYUP } then {
			Mem:storeI32(ptr: slot, byteOffset: 140, val: WindowsWindowCallbacks:queryMods());
			local Int is kc: WindowsWindowCallbacks:vkToKey(vk: wp);
			if { kc != 0 } then {
				WindowsWindowState:pushEvent(slot: slot, kind: 4, a: kc, b: 0, c: Mem:loadS32(ptr: slot, byteOffset: 140), d: 0);
			}
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_CHAR } then {
			WindowsWindowCallbacks:handleChar(slot: slot, wp: wp);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_DROPFILES } then {
			WindowsWindowCallbacks:handleDropFiles(slot: slot, wp: wp);
			return 0;
		}
		if { msg == WindowsWindowLayout:WM_SETCURSOR && (lp & 65535) == 1 } then {
			local Int is fCur: WindowsWindowCallbacks:fnAt(slot: 8);
			local Int is hCur: Mem:loadI64(ptr: slot, byteOffset: 48);
			if { fCur != 0 } then { DynLib:callPtr(fCur, hCur as RawPtr); }
			return 1;
		}
		if { msg == WindowsWindowLayout:WM_PAINT && Mem:loadS32(ptr: slot, byteOffset: 148) == 0 } then {
			WindowsWindowCallbacks:handlePaint(slot: slot, hwnd: hwnd);
			return 0;
		}
		return if({ fDef != 0 }, { DynLib:callI64(fDef, hwnd, msg32, wp, lp) }, { 0 });
	}
}
