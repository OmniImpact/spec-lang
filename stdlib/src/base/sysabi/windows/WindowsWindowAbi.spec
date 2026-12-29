#! Package base:sysabi:windows
#! Pure-Spec Windows [WindowAbi] calling `user32.dll`, `gdi32.dll`, `kernel32.dll`, `shell32.dll`, and `shcore.dll` via `DynLib`.

Class of WindowAbi is WindowsWindowAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', WindowAbi],
		['base', 'sysabi', 'windows', [Win32Utf16, WindowsWindowCallbacks, WindowsWindowLayout, WindowsWindowState]]
	];

	# Native table slots (8 bytes each, 34 slots = 272 bytes):
	#  0: RegisterClassExW, 1: CreateWindowExW, 2: DestroyWindow, 3: ShowWindow, 4: UpdateWindow
	#  5: SetWindowPos, 6: GetClientRect, 7: GetWindowRect, 8: AdjustWindowRectEx, 9: SetWindowTextW
	# 10: SetWindowLongPtrW, 11: PeekMessageW, 12: MsgWaitForMultipleObjects, 13: TranslateMessage, 14: DispatchMessageW
	# 15: SendMessageW, 16: ReleaseCapture, 17: LoadCursorW, 18: SetCursor, 19: CreateIconIndirect
	# 20: DestroyIcon, 21: DestroyCursor, 22: GetDC, 23: ReleaseDC, 24: MonitorFromWindow
	# 25: GetMonitorInfoW, 26: OpenClipboard, 27: CloseClipboard, 28: EmptyClipboard, 29: GetClipboardData
	# 30: SetClipboardData, 31: SetProcessDPIAware, 32: GetModuleHandleW, 33: DragAcceptFiles
	held Int is fnTable: WindowsWindowAbi():buildTable();
	# Aux table slots (8 bytes each, 15 slots = 120 bytes):
	#  0: CreateCompatibleDC, 1: DeleteDC, 2: SelectObject, 3: DeleteObject, 4: CreateDIBSection
	#  5: CreateBitmap, 6: UpdateLayeredWindow, 7: GlobalAlloc, 8: GlobalLock, 9: GlobalUnlock
	# 10: GetDpiForWindow, 11: SetProcessDpiAwarenessContext
	# 12: ConvertThreadToFiber, 13: CreateFiber, 14: SwitchToFiber
	held Int is auxTable: WindowsWindowAbi():buildAuxTable();

	Function of Int is buildTable(){
		local Int is u32: DynLib:open(path: 'user32.dll');
		local Int is k32: DynLib:open(path: 'kernel32.dll');
		local Int is s32: DynLib:open(path: 'shell32.dll');
		if { u32 == 0 || k32 == 0 || s32 == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 272);
		if { t == 0 } then { return 0; }
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_REGISTERCLASSEXW));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_CREATEWINDOWEXW));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_DESTROYWINDOW));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SHOWWINDOW));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_UPDATEWINDOW));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETWINDOWPOS));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_GETCLIENTRECT));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_GETWINDOWRECT));
		Mem:storeI64(ptr: t, byteOffset: 64, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_ADJUSTWINDOWRECTEX));
		Mem:storeI64(ptr: t, byteOffset: 72, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETWINDOWTEXTW));
		Mem:storeI64(ptr: t, byteOffset: 80, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETWINDOWLONGPTRW));
		Mem:storeI64(ptr: t, byteOffset: 88, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_PEEKMESSAGEW));
		Mem:storeI64(ptr: t, byteOffset: 96, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_MSGWAITFORMULTIPLEOBJECTS));
		Mem:storeI64(ptr: t, byteOffset: 104, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_TRANSLATEMESSAGE));
		Mem:storeI64(ptr: t, byteOffset: 112, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_DISPATCHMESSAGEW));
		Mem:storeI64(ptr: t, byteOffset: 120, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SENDMESSAGEW));
		Mem:storeI64(ptr: t, byteOffset: 128, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_RELEASECAPTURE));
		Mem:storeI64(ptr: t, byteOffset: 136, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_LOADCURSORW));
		Mem:storeI64(ptr: t, byteOffset: 144, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETCURSOR));
		Mem:storeI64(ptr: t, byteOffset: 152, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_CREATEICONINDIRECT));
		Mem:storeI64(ptr: t, byteOffset: 160, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_DESTROYICON));
		Mem:storeI64(ptr: t, byteOffset: 168, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_DESTROYCURSOR));
		Mem:storeI64(ptr: t, byteOffset: 176, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_GETDC));
		Mem:storeI64(ptr: t, byteOffset: 184, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_RELEASEDC));
		Mem:storeI64(ptr: t, byteOffset: 192, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_MONITORFROMWINDOW));
		Mem:storeI64(ptr: t, byteOffset: 200, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_GETMONITORINFOW));
		Mem:storeI64(ptr: t, byteOffset: 208, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_OPENCLIPBOARD));
		Mem:storeI64(ptr: t, byteOffset: 216, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_CLOSECLIPBOARD));
		Mem:storeI64(ptr: t, byteOffset: 224, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_EMPTYCLIPBOARD));
		Mem:storeI64(ptr: t, byteOffset: 232, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_GETCLIPBOARDDATA));
		Mem:storeI64(ptr: t, byteOffset: 240, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETCLIPBOARDDATA));
		Mem:storeI64(ptr: t, byteOffset: 248, val: DynLib:sym(handle: u32, name: WindowsWindowLayout:SYM_SETPROCESSDPIAWARE));
		Mem:storeI64(ptr: t, byteOffset: 256, val: DynLib:sym(handle: k32, name: 'GetModuleHandleW'));
		Mem:storeI64(ptr: t, byteOffset: 264, val: DynLib:sym(handle: s32, name: 'DragAcceptFiles'));
		return t;
	}

	Function of Int is buildAuxTable(){
		local Int is u32: DynLib:open(path: 'user32.dll');
		local Int is g32: DynLib:open(path: 'gdi32.dll');
		local Int is k32: DynLib:open(path: 'kernel32.dll');
		if { u32 == 0 || g32 == 0 || k32 == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 120);
		if { t == 0 } then { return 0; }
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: g32, name: 'CreateCompatibleDC'));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: g32, name: 'DeleteDC'));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: g32, name: 'SelectObject'));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: g32, name: 'DeleteObject'));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: g32, name: 'CreateDIBSection'));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: g32, name: 'CreateBitmap'));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: u32, name: 'UpdateLayeredWindow'));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: k32, name: 'GlobalAlloc'));
		Mem:storeI64(ptr: t, byteOffset: 64, val: DynLib:sym(handle: k32, name: 'GlobalLock'));
		Mem:storeI64(ptr: t, byteOffset: 72, val: DynLib:sym(handle: k32, name: 'GlobalUnlock'));
		Mem:storeI64(ptr: t, byteOffset: 80, val: DynLib:sym(handle: u32, name: 'GetDpiForWindow'));
		Mem:storeI64(ptr: t, byteOffset: 88, val: DynLib:sym(handle: u32, name: 'SetProcessDpiAwarenessContext'));
		Mem:storeI64(ptr: t, byteOffset: 96, val: DynLib:sym(handle: k32, name: 'ConvertThreadToFiber'));
		Mem:storeI64(ptr: t, byteOffset: 104, val: DynLib:sym(handle: k32, name: 'CreateFiber'));
		Mem:storeI64(ptr: t, byteOffset: 112, val: DynLib:sym(handle: k32, name: 'SwitchToFiber'));
		return t;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsWindowAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Int is auxAt(Int is slot){
		local Int is t: WindowsWindowAbi:auxTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function is ensureDpiAwareness(){
		local Int is flag: WindowsWindowState:dpiInitialized;
		if { flag == 0 || Mem:loadS32(ptr: flag, byteOffset: 0) != 0 } then { return; }
		Mem:storeI32(ptr: flag, byteOffset: 0, val: 1);
		local Int is fCtx: auxAt(slot: 11);
		if { fCtx != 0 } then {
			# DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = (HANDLE)-4
			DynLib:callI32(fCtx, (-4) as RawPtr);
		} else {
			local Int is fAware: fnAt(slot: 31);
			if { fAware != 0 } then { DynLib:callI32(fAware); }
		}
	}

	local Function of Int is computeDpi(Int is hwnd){
		local Int is fDpi: auxAt(slot: 10);
		if { fDpi != 0 && hwnd != 0 } then {
			local Int is d: DynLib:callU32(fDpi, hwnd as RawPtr) & 4294967295;
			if { d > 0 } then { return d; }
		}
		return 96;
	}

	local Function of Int is classNameWide(){
		local Int is cstr: CStructBuf:allocCStr(s: 'SpecSuitWindowClass');
		local Int is w: Win32Utf16:fromUtf8Cstr(utf8Cstr: cstr);
		if { cstr != 0 } then { Mem:free(ptr: cstr); }
		return w;
	}

	local Function of Boolean is ensureWindowClass(Int is hinst, Int is wClsName){
		local Int is regFlag: WindowsWindowState:classRegistered;
		if { regFlag == 0 } then { return false; }
		if { Mem:loadS32(ptr: regFlag, byteOffset: 0) != 0 } then { return true; }
		local Int is fReg: fnAt(slot: 0);
		local Int is fLoadCur: fnAt(slot: 17);
		if { fReg == 0 } then { return false; }
		local CStructBuf is wc: (bytes: WindowsWindowLayout:SIZE_WNDCLASSEXW);
		if { wc:addr() == 0 } then { return false; }
		wc:setI32(offset: WindowsWindowLayout:OFF_WNDCLASSEXW_CBSIZE, val: WindowsWindowLayout:SIZE_WNDCLASSEXW);
		local Int is clsStyle: WindowsWindowLayout:CS_OWNDC | WindowsWindowLayout:CS_HREDRAW | WindowsWindowLayout:CS_VREDRAW;
		wc:setI32(offset: WindowsWindowLayout:OFF_WNDCLASSEXW_STYLE, val: clsStyle);
		local RawPtr is procPtr: WindowsWindowCallbacks:wndProc;
		wc:setI64(offset: WindowsWindowLayout:OFF_WNDCLASSEXW_LPFNWNDPROC, val: procPtr as Int);
		wc:setI64(offset: WindowsWindowLayout:OFF_WNDCLASSEXW_HINSTANCE, val: hinst);
		local Int is hArrow: if({ fLoadCur != 0 }, { DynLib:callPtr(fLoadCur, 0 as RawPtr, 32512 as RawPtr) as Int }, { 0 });
		wc:setI64(offset: WindowsWindowLayout:OFF_WNDCLASSEXW_HCURSOR, val: hArrow);
		wc:setI64(offset: WindowsWindowLayout:OFF_WNDCLASSEXW_LPSZCLASSNAME, val: wClsName);
		local Int is atom: DynLib:callU32(fReg, wc:addr() as RawPtr) & 65535;
		wc:free();
		if { atom == 0 } then { return false; }
		Mem:storeI32(ptr: regFlag, byteOffset: 0, val: 1);
		return true;
	}

	replace Function of Int is openEx(Int is titleCstr, Int is width, Int is height, Int is decorated, Int is useVulkan){
		ensureDpiAwareness();
		local Int is handle: WindowsWindowState:allocSlotHandle();
		if { handle <= 0 } then { return -1; }
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fMod: fnAt(slot: 32);
		local Int is fCreate: fnAt(slot: 1);
		if { fMod == 0 || fCreate == 0 } then {
			WindowsWindowState:freeSlotBuffers(slot: slot);
			return -1;
		}
		local Int is hinst: DynLib:callPtr(fMod, 0 as RawPtr) as Int;
		local Int is wClsName: classNameWide();
		if { wClsName == 0 || !ensureWindowClass(hinst: hinst, wClsName: wClsName) } then {
			if { wClsName != 0 } then { Mem:free(ptr: wClsName); }
			WindowsWindowState:freeSlotBuffers(slot: slot);
			return -1;
		}
		local Int is reqW: if({ width > 0 }, { width }, { 640 });
		local Int is reqH: if({ height > 0 }, { height }, { 480 });
		local Boolean is useLayered: decorated == 0 && useVulkan == 0;
		local Int is style: if({ decorated != 0 }, {
			WindowsWindowLayout:WS_OVERLAPPEDWINDOW
		}, {
			WindowsWindowLayout:WS_POPUP | WindowsWindowLayout:WS_SYSMENU
		});
		local Int is exStyle: if({ useLayered }, { WindowsWindowLayout:WS_EX_LAYERED }, { 0 });
		local CStructBuf is rc: (bytes: WindowsWindowLayout:SIZE_RECT);
		rc:setI32(offset: WindowsWindowLayout:OFF_RECT_RIGHT, val: reqW);
		rc:setI32(offset: WindowsWindowLayout:OFF_RECT_BOTTOM, val: reqH);
		local Int is fAdj: fnAt(slot: 8);
		if { fAdj != 0 } then {
			DynLib:callI32(fAdj, rc:addr() as RawPtr, style & 4294967295, 0, exStyle & 4294967295);
		}
		local Int is winW: rc:getS32(offset: WindowsWindowLayout:OFF_RECT_RIGHT) - rc:getS32(offset: WindowsWindowLayout:OFF_RECT_LEFT);
		local Int is winH: rc:getS32(offset: WindowsWindowLayout:OFF_RECT_BOTTOM) - rc:getS32(offset: WindowsWindowLayout:OFF_RECT_TOP);
		rc:free();
		local Int is wTitle: if({ titleCstr != 0 }, { Win32Utf16:fromUtf8Cstr(utf8Cstr: titleCstr) }, { 0 });
		local Int is cwd: WindowsWindowLayout:CW_USEDEFAULT & 4294967295;
		local Int is hwnd: DynLib:callPtr(
			fCreate, exStyle & 4294967295, wClsName as RawPtr, wTitle as RawPtr, style & 4294967295,
			cwd, cwd, winW, winH, 0 as RawPtr, 0 as RawPtr, hinst as RawPtr, 0 as RawPtr
		) as Int;
		if { wTitle != 0 } then { Mem:free(ptr: wTitle); }
		Mem:free(ptr: wClsName);
		if { hwnd == 0 } then {
			WindowsWindowState:freeSlotBuffers(slot: slot);
			return -1;
		}
		local Int is fLoadCur: fnAt(slot: 17);
		local Int is hArrow: if({ fLoadCur != 0 }, { DynLib:callPtr(fLoadCur, 0 as RawPtr, 32512 as RawPtr) as Int }, { 0 });
		Mem:storeI32(ptr: slot, byteOffset: 148, val: if({ useLayered }, { 1 }, { 0 }));
		Mem:storeI64(ptr: slot, byteOffset: 32, val: hwnd);
		Mem:storeI64(ptr: slot, byteOffset: 40, val: hinst);
		Mem:storeI64(ptr: slot, byteOffset: 48, val: hArrow);
		Mem:storeI32(ptr: slot, byteOffset: 80, val: reqW);
		Mem:storeI32(ptr: slot, byteOffset: 84, val: reqH);
		Mem:storeI32(ptr: slot, byteOffset: 96, val: computeDpi(hwnd: hwnd));
		local Int is fSetData: fnAt(slot: 10);
		if { fSetData != 0 } then { DynLib:callI64(fSetData, hwnd as RawPtr, WindowsWindowLayout:GWLP_USERDATA, slot); }
		local Int is fDrag: fnAt(slot: 33);
		if { fDrag != 0 } then { DynLib:callVoid(fDrag, hwnd as RawPtr, 1); }
		local Int is fShow: fnAt(slot: 3);
		local Int is fUpd: fnAt(slot: 4);
		if { fShow != 0 } then { DynLib:callI32(fShow, hwnd as RawPtr, WindowsWindowLayout:SW_SHOW); }
		if { fUpd != 0 } then { DynLib:callI32(fUpd, hwnd as RawPtr); }
		return handle;
	}

	replace Function of Int is displayHandle(Int is handle){
		return 0;
	}

	replace Function of Int is surfaceHandle(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 0; }
		return Mem:loadI64(ptr: slot, byteOffset: 32);
	}

	local Function is pumpMessages(){
		local Int is fPeek: fnAt(slot: 11);
		local Int is fTrans: fnAt(slot: 13);
		local Int is fDisp: fnAt(slot: 14);
		if { fPeek == 0 || fTrans == 0 || fDisp == 0 } then { return; }
		local CStructBuf is msg: (bytes: WindowsWindowLayout:SIZE_MSG);
		if { msg:addr() != 0 } then {
			while { DynLib:callI32(fPeek, msg:addr() as RawPtr, 0 as RawPtr, 0, 0, WindowsWindowLayout:PM_REMOVE) != 0 } {
				DynLib:callI32(fTrans, msg:addr() as RawPtr);
				DynLib:callI64(fDisp, msg:addr() as RawPtr);
			}
		}
		msg:free();
	}

	local Function of Int is ensureFibers(){
		local Int is fs: WindowsWindowState:fiberState;
		if { fs == 0 } then { return 0; }
		local Int is mainF: Mem:loadI64(ptr: fs, byteOffset: 0);
		if { mainF == 0 } then {
			local Int is fConv: auxAt(slot: 12);
			if { fConv != 0 } then {
				mainF: DynLib:callPtr(fConv, 0 as RawPtr) as Int;
				if { mainF != 0 } then { Mem:storeI64(ptr: fs, byteOffset: 0, val: mainF); }
			}
		}
		local Int is msgF: Mem:loadI64(ptr: fs, byteOffset: 8);
		if { msgF == 0 && mainF != 0 } then {
			local Int is fCreate: auxAt(slot: 13);
			if { fCreate != 0 } then {
				local RawPtr is procPtr: WindowsWindowCallbacks:msgFiberProc;
				msgF: DynLib:callPtr(fCreate, 0, procPtr, 0 as RawPtr) as Int;
				if { msgF != 0 } then { Mem:storeI64(ptr: fs, byteOffset: 8, val: msgF); }
			}
		}
		return msgF;
	}

	replace Function of Int is poll(Int is handle){
		return pollTimeout(handle: handle, timeoutMs: 0);
	}

	replace Function of Int is pollTimeout(Int is handle, Int is timeoutMs){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 0; }
		local Int is msgF: ensureFibers();
		local Int is fSwitch: auxAt(slot: 14);
		local Int is fs: WindowsWindowState:fiberState;
		if { msgF != 0 && fSwitch != 0 && fs != 0 } then {
			local Int is tMs: if({ timeoutMs > 0 }, { timeoutMs }, { 0 });
			Mem:storeI32(ptr: fs, byteOffset: 20, val: tMs);
			Mem:storeI32(ptr: fs, byteOffset: 24, val: 1);
			DynLib:callVoid(fSwitch, msgF as RawPtr);
			Mem:storeI32(ptr: fs, byteOffset: 24, val: 0);
		} else {
			local Int is fWait: fnAt(slot: 12);
			if { fWait != 0 && timeoutMs > 0 } then {
				# QS_ALLINPUT = 0x04FF
				DynLib:callU32(fWait, 0, 0 as RawPtr, 0, timeoutMs & 4294967295, 1279);
			}
			pumpMessages();
		}
		return if({ Mem:loadS32(ptr: slot, byteOffset: 4) != 0 }, { 0 }, { 1 });
	}

	replace Function of Int is dpi(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 96; }
		local Int is d: Mem:loadS32(ptr: slot, byteOffset: 96);
		return if({ d > 0 }, { d }, { 96 });
	}

	replace Function is setPhysicalDpi(Int is enabled){
		local Int is p: WindowsWindowState:physicalDpiFlag;
		if { p != 0 } then { Mem:storeI32(ptr: p, byteOffset: 0, val: if({ enabled != 0 }, { 1 }, { 0 })); }
	}

	replace Function of Int is close(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		local Int is fSetData: fnAt(slot: 10);
		local Int is fDest: fnAt(slot: 2);
		if { hwnd != 0 && fSetData != 0 } then { DynLib:callI64(fSetData, hwnd as RawPtr, WindowsWindowLayout:GWLP_USERDATA, 0); }
		if { hwnd != 0 && fDest != 0 } then { DynLib:callI32(fDest, hwnd as RawPtr); }
		local Int is hCust: Mem:loadI64(ptr: slot, byteOffset: 56);
		local Int is hHide: Mem:loadI64(ptr: slot, byteOffset: 64);
		local Int is hIcon: Mem:loadI64(ptr: slot, byteOffset: 72);
		local Int is fDelCur: fnAt(slot: 21);
		local Int is fDelIcon: fnAt(slot: 20);
		if { hCust != 0 && fDelCur != 0 } then { DynLib:callI32(fDelCur, hCust as RawPtr); }
		if { hHide != 0 && fDelCur != 0 } then { DynLib:callI32(fDelCur, hHide as RawPtr); }
		if { hIcon != 0 && fDelIcon != 0 } then { DynLib:callI32(fDelIcon, hIcon as RawPtr); }
		WindowsWindowState:freeSlotBuffers(slot: slot);
		return 1;
	}

	replace Function of Int is nextKey(Int is handle){
		return WindowsWindowState:popKey(slot: WindowsWindowState:slotFor(handle: handle));
	}

	replace Function of Int is nextChar(Int is handle){
		return WindowsWindowState:popChar(slot: WindowsWindowState:slotFor(handle: handle));
	}

	replace Function of Int is width(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 80) }, { 0 });
	}

	replace Function of Int is height(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 84) }, { 0 });
	}

	replace Function of Int is pointerX(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 100) }, { 0 });
	}

	replace Function of Int is pointerY(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 104) }, { 0 });
	}

	replace Function of Int is pollClick(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 || Mem:loadS32(ptr: slot, byteOffset: 24) == 0 } then { return 0; }
		Mem:storeI32(ptr: slot, byteOffset: 24, val: 0);
		return 1;
	}

	replace Function of Int is clickX(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 108) }, { 0 });
	}

	replace Function of Int is clickY(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 112) }, { 0 });
	}

	replace Function of Int is pollRightClick(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 || Mem:loadS32(ptr: slot, byteOffset: 28) == 0 } then { return 0; }
		Mem:storeI32(ptr: slot, byteOffset: 28, val: 0);
		return 1;
	}

	replace Function of Int is rightClickX(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 116) }, { 0 });
	}

	replace Function of Int is rightClickY(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 120) }, { 0 });
	}

	replace Function of Int is pollEvent(Int is handle, Int is out5I32Ptr){
		return WindowsWindowState:popEvent(slot: WindowsWindowState:slotFor(handle: handle), out5I32Ptr: out5I32Ptr);
	}

	replace Function of Int is pollScrollY(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 0; }
		local Int is v: Mem:loadS32(ptr: slot, byteOffset: 128);
		Mem:storeI32(ptr: slot, byteOffset: 128, val: 0);
		return v;
	}

	replace Function of Int is pollScrollX(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 0; }
		local Int is v: Mem:loadS32(ptr: slot, byteOffset: 124);
		Mem:storeI32(ptr: slot, byteOffset: 124, val: 0);
		return v;
	}

	replace Function of Int is pointerDown(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 16) }, { 0 });
	}

	replace Function of Int is setTitle(Int is handle, Int is titleCstr){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fText: fnAt(slot: 9);
		if { slot == 0 || fText == 0 || titleCstr == 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		local Int is wTitle: Win32Utf16:fromUtf8Cstr(utf8Cstr: titleCstr);
		local Int is ok: if({ wTitle != 0 }, { DynLib:callI32(fText, hwnd as RawPtr, wTitle as RawPtr) }, { 0 });
		if { wTitle != 0 } then { Mem:free(ptr: wTitle); }
		return if({ ok != 0 }, { 1 }, { 0 });
	}

	replace Function of Int is mods(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		return if({ slot != 0 }, { Mem:loadS32(ptr: slot, byteOffset: 140) }, { 0 });
	}

	local Function of Int is cursorIdForKind(Int is kind){
		if { kind == 1 } then { return 32649; } # IDC_HAND
		if { kind == 2 } then { return 32513; } # IDC_IBEAM
		if { kind == 3 } then { return 32515; } # IDC_CROSS
		if { kind == 4 || kind == 5 } then { return 32644; } # IDC_SIZEWE
		if { kind == 6 || kind == 7 } then { return 32645; } # IDC_SIZENS
		if { kind == 8 } then { return 32646; } # IDC_SIZEALL
		if { kind == 9 } then { return 32642; } # IDC_SIZENWSE
		if { kind == 10 } then { return 32643; } # IDC_SIZENESW
		return 32512; # IDC_ARROW
	}

	replace Function of Int is setCursor(Int is handle, Int is kind){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fLoad: fnAt(slot: 17);
		local Int is fSet: fnAt(slot: 18);
		if { slot == 0 || fLoad == 0 } then { return 0; }
		local Int is hCur: 0;
		if { kind != 11 } then {
			hCur: DynLib:callPtr(fLoad, 0 as RawPtr, cursorIdForKind(kind: kind) as RawPtr) as Int;
		}
		Mem:storeI64(ptr: slot, byteOffset: 48, val: hCur);
		if { fSet != 0 } then { DynLib:callPtr(fSet, hCur as RawPtr); }
		return 1;
	}

	replace Function of Int is setCustomCursor(Int is handle, Int is pixelsAddr, Int is width, Int is height, Int is hotX, Int is hotY){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 || pixelsAddr == 0 || width <= 0 || height <= 0 } then { return 0; }
		local Int is fBmp: auxAt(slot: 5);
		local Int is fIcon: fnAt(slot: 19);
		local Int is fDelObj: auxAt(slot: 3);
		local Int is fDelCur: fnAt(slot: 21);
		local Int is fSet: fnAt(slot: 18);
		if { fBmp == 0 || fIcon == 0 } then { return 0; }
		local Int is hColor: DynLib:callPtr(fBmp, width, height, 1, 32, pixelsAddr as RawPtr) as Int;
		local Int is hMask: DynLib:callPtr(fBmp, width, height, 1, 1, 0 as RawPtr) as Int;
		local CStructBuf is ii: (bytes: WindowsWindowLayout:SIZE_ICONINFO);
		local Int is hCur: 0;
		if { hColor != 0 && hMask != 0 && ii:addr() != 0 } then {
			ii:setI32(offset: WindowsWindowLayout:OFF_ICONINFO_FICON, val: 0);
			ii:setI32(offset: WindowsWindowLayout:OFF_ICONINFO_XHOTSPOT, val: hotX);
			ii:setI32(offset: WindowsWindowLayout:OFF_ICONINFO_YHOTSPOT, val: hotY);
			ii:setI64(offset: WindowsWindowLayout:OFF_ICONINFO_HBMMASK, val: hMask);
			ii:setI64(offset: WindowsWindowLayout:OFF_ICONINFO_HBMCOLOR, val: hColor);
			hCur: DynLib:callPtr(fIcon, ii:addr() as RawPtr) as Int;
		}
		ii:free();
		if { fDelObj != 0 && hColor != 0 } then { DynLib:callI32(fDelObj, hColor as RawPtr); }
		if { fDelObj != 0 && hMask != 0 } then { DynLib:callI32(fDelObj, hMask as RawPtr); }
		if { hCur == 0 } then { return 0; }
		local Int is old: Mem:loadI64(ptr: slot, byteOffset: 56);
		if { old != 0 && fDelCur != 0 } then { DynLib:callI32(fDelCur, old as RawPtr); }
		Mem:storeI64(ptr: slot, byteOffset: 56, val: hCur);
		Mem:storeI64(ptr: slot, byteOffset: 48, val: hCur);
		if { fSet != 0 } then { DynLib:callPtr(fSet, hCur as RawPtr); }
		return 1;
	}

	replace Function of Int is setMinSize(Int is handle, Int is minW, Int is minH){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 0; }
		Mem:storeI32(ptr: slot, byteOffset: 88, val: if({ minW > 0 }, { minW }, { 0 }));
		Mem:storeI32(ptr: slot, byteOffset: 92, val: if({ minH > 0 }, { minH }, { 0 }));
		return 1;
	}

	replace Function of Int is setAppId(Int is handle, Int is appIdCstr){
		return 1;
	}

	replace Function of Int is setIcon(Int is handle, Int is pixelsAddr, Int is width, Int is height){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 || pixelsAddr == 0 || width <= 0 || height <= 0 } then { return 0; }
		local Int is fBmp: auxAt(slot: 5);
		local Int is fIcon: fnAt(slot: 19);
		local Int is fSend: fnAt(slot: 15);
		local Int is fDelObj: auxAt(slot: 3);
		local Int is fDelIcon: fnAt(slot: 20);
		if { fBmp == 0 || fIcon == 0 || fSend == 0 } then { return 0; }
		local Int is hColor: DynLib:callPtr(fBmp, width, height, 1, 32, pixelsAddr as RawPtr) as Int;
		local Int is hMask: DynLib:callPtr(fBmp, width, height, 1, 1, 0 as RawPtr) as Int;
		local CStructBuf is ii: (bytes: WindowsWindowLayout:SIZE_ICONINFO);
		local Int is hIcon: 0;
		if { hColor != 0 && hMask != 0 && ii:addr() != 0 } then {
			ii:setI32(offset: WindowsWindowLayout:OFF_ICONINFO_FICON, val: 1);
			ii:setI64(offset: WindowsWindowLayout:OFF_ICONINFO_HBMMASK, val: hMask);
			ii:setI64(offset: WindowsWindowLayout:OFF_ICONINFO_HBMCOLOR, val: hColor);
			hIcon: DynLib:callPtr(fIcon, ii:addr() as RawPtr) as Int;
		}
		ii:free();
		if { fDelObj != 0 && hColor != 0 } then { DynLib:callI32(fDelObj, hColor as RawPtr); }
		if { fDelObj != 0 && hMask != 0 } then { DynLib:callI32(fDelObj, hMask as RawPtr); }
		if { hIcon == 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		DynLib:callI64(fSend, hwnd as RawPtr, WindowsWindowLayout:WM_SETICON, WindowsWindowLayout:ICON_SMALL, hIcon);
		DynLib:callI64(fSend, hwnd as RawPtr, WindowsWindowLayout:WM_SETICON, WindowsWindowLayout:ICON_BIG, hIcon);
		local Int is old: Mem:loadI64(ptr: slot, byteOffset: 72);
		if { old != 0 && fDelIcon != 0 } then { DynLib:callI32(fDelIcon, old as RawPtr); }
		Mem:storeI64(ptr: slot, byteOffset: 72, val: hIcon);
		return 1;
	}

	replace Function of Int is setClipboard(Int is handle, Int is textCstr){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fOpen: fnAt(slot: 26);
		local Int is fClose: fnAt(slot: 27);
		local Int is fEmpty: fnAt(slot: 28);
		local Int is fSetData: fnAt(slot: 30);
		local Int is fAlloc: auxAt(slot: 7);
		local Int is fLock: auxAt(slot: 8);
		local Int is fUnlock: auxAt(slot: 9);
		if { slot == 0 || textCstr == 0 || fOpen == 0 || fClose == 0 || fEmpty == 0 || fSetData == 0 ||
			fAlloc == 0 || fLock == 0 || fUnlock == 0 } then { return 0; }
		local Int is wText: Win32Utf16:fromUtf8Cstr(utf8Cstr: textCstr);
		if { wText == 0 } then { return 0; }
		local Int is wLen: 0;
		while { (Mem:loadByte(ptr: wText, byteOffset: wLen) & 255) != 0 || (Mem:loadByte(ptr: wText, byteOffset: wLen + 1) & 255) != 0 } {
			wLen: wLen + 2;
		}
		local Int is bytes: wLen + 2;
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		local Int is ok: 0;
		if { DynLib:callI32(fOpen, hwnd as RawPtr) != 0 } then {
			DynLib:callI32(fEmpty);
			local Int is hMem: DynLib:callPtr(fAlloc, WindowsWindowLayout:GMEM_MOVEABLE, bytes) as Int;
			if { hMem != 0 } then {
				local Int is dst: DynLib:callPtr(fLock, hMem as RawPtr) as Int;
				if { dst != 0 } then {
					Mem:copy(dst: dst, src: wText, bytes: bytes);
					DynLib:callI32(fUnlock, hMem as RawPtr);
				}
				if { (DynLib:callPtr(fSetData, WindowsWindowLayout:CF_UNICODETEXT, hMem as RawPtr) as Int) != 0 } then {
					ok: 1;
				}
			}
			DynLib:callI32(fClose);
		}
		Mem:free(ptr: wText);
		return ok;
	}

	replace Function of Int is getClipboard(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fOpen: fnAt(slot: 26);
		local Int is fClose: fnAt(slot: 27);
		local Int is fGetData: fnAt(slot: 29);
		local Int is fLock: auxAt(slot: 8);
		local Int is fUnlock: auxAt(slot: 9);
		if { slot == 0 || fOpen == 0 || fClose == 0 || fGetData == 0 || fLock == 0 || fUnlock == 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		if { DynLib:callI32(fOpen, hwnd as RawPtr) == 0 } then { return 0; }
		local Int is hMem: DynLib:callPtr(fGetData, WindowsWindowLayout:CF_UNICODETEXT) as Int;
		local Int is result: 0;
		if { hMem != 0 } then {
			local Int is wPtr: DynLib:callPtr(fLock, hMem as RawPtr) as Int;
			if { wPtr != 0 } then {
				local Int is old: Mem:loadI64(ptr: slot, byteOffset: 216);
				if { old != 0 } then { Mem:free(ptr: old); }
				result: Win32Utf16:toUtf8Alloc(utf16Ptr: wPtr);
				Mem:storeI64(ptr: slot, byteOffset: 216, val: result);
				DynLib:callI32(fUnlock, hMem as RawPtr);
			}
		}
		DynLib:callI32(fClose);
		return result;
	}

	replace Function of Int is popDroppedFile(Int is handle){
		return WindowsWindowState:popDropPath(slot: WindowsWindowState:slotFor(handle: handle));
	}

	replace Function of Int is setInterceptClose(Int is handle, Int is enabled){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 0; }
		Mem:storeI32(ptr: slot, byteOffset: 8, val: if({ enabled != 0 }, { 1 }, { 0 }));
		return 1;
	}

	replace Function of Int is consumeCloseRequest(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 || Mem:loadS32(ptr: slot, byteOffset: 12) == 0 } then { return 0; }
		Mem:storeI32(ptr: slot, byteOffset: 12, val: 0);
		return 1;
	}

	local Function of Boolean is queryMonitorWorkRect(Int is hwnd, CStructBuf is outRect){
		local Int is fMon: fnAt(slot: 24);
		local Int is fInfo: fnAt(slot: 25);
		if { fMon == 0 || fInfo == 0 } then { return false; }
		local Int is hMon: DynLib:callPtr(fMon, hwnd as RawPtr, WindowsWindowLayout:MONITOR_DEFAULTTONEAREST) as Int;
		if { hMon == 0 } then { return false; }
		local CStructBuf is mi: (bytes: WindowsWindowLayout:SIZE_MONITORINFO);
		local Boolean is ok: false;
		if { mi:addr() != 0 } then {
			mi:setI32(offset: WindowsWindowLayout:OFF_MONITORINFO_CBSIZE, val: WindowsWindowLayout:SIZE_MONITORINFO);
			if { DynLib:callI32(fInfo, hMon as RawPtr, mi:addr() as RawPtr) != 0 } then {
				Mem:copy(dst: outRect:addr(), src: mi:addr() + WindowsWindowLayout:OFF_MONITORINFO_RCWORK, bytes: WindowsWindowLayout:SIZE_RECT);
				ok: true;
			}
		}
		mi:free();
		return ok;
	}

	replace Function of Int is screenWidth(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 1920; }
		local CStructBuf is rc: (bytes: WindowsWindowLayout:SIZE_RECT);
		local Int is w: 1920;
		if { queryMonitorWorkRect(hwnd: Mem:loadI64(ptr: slot, byteOffset: 32), outRect: rc) } then {
			w: rc:getS32(offset: WindowsWindowLayout:OFF_RECT_RIGHT) - rc:getS32(offset: WindowsWindowLayout:OFF_RECT_LEFT);
		}
		rc:free();
		return if({ w > 0 }, { w }, { 1920 });
	}

	replace Function of Int is screenHeight(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 } then { return 1080; }
		local CStructBuf is rc: (bytes: WindowsWindowLayout:SIZE_RECT);
		local Int is h: 1080;
		if { queryMonitorWorkRect(hwnd: Mem:loadI64(ptr: slot, byteOffset: 32), outRect: rc) } then {
			h: rc:getS32(offset: WindowsWindowLayout:OFF_RECT_BOTTOM) - rc:getS32(offset: WindowsWindowLayout:OFF_RECT_TOP);
		}
		rc:free();
		return if({ h > 0 }, { h }, { 1080 });
	}

	replace Function of Int is screenRefreshRateHz(Int is handle){
		return if({ handle == 0 }, { 0 }, { 0 });
	}

	replace Function of Int is setSize(Int is handle, Int is width, Int is height){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fPos: fnAt(slot: 5);
		if { slot == 0 || fPos == 0 || width <= 0 || height <= 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		local Int is style: if({ Mem:loadS32(ptr: slot, byteOffset: 148) != 0 }, {
			WindowsWindowLayout:WS_POPUP | WindowsWindowLayout:WS_SYSMENU
		}, {
			WindowsWindowLayout:WS_OVERLAPPEDWINDOW
		});
		local Int is exStyle: if({ Mem:loadS32(ptr: slot, byteOffset: 148) != 0 }, { WindowsWindowLayout:WS_EX_LAYERED }, { 0 });
		local CStructBuf is rc: (bytes: WindowsWindowLayout:SIZE_RECT);
		rc:setI32(offset: WindowsWindowLayout:OFF_RECT_RIGHT, val: width);
		rc:setI32(offset: WindowsWindowLayout:OFF_RECT_BOTTOM, val: height);
		local Int is fAdj: fnAt(slot: 8);
		if { fAdj != 0 } then { DynLib:callI32(fAdj, rc:addr() as RawPtr, style & 4294967295, 0, exStyle & 4294967295); }
		local Int is winW: rc:getS32(offset: WindowsWindowLayout:OFF_RECT_RIGHT) - rc:getS32(offset: WindowsWindowLayout:OFF_RECT_LEFT);
		local Int is winH: rc:getS32(offset: WindowsWindowLayout:OFF_RECT_BOTTOM) - rc:getS32(offset: WindowsWindowLayout:OFF_RECT_TOP);
		rc:free();
		Mem:storeI32(ptr: slot, byteOffset: 80, val: width);
		Mem:storeI32(ptr: slot, byteOffset: 84, val: height);
		local Int is flags: WindowsWindowLayout:SWP_NOMOVE | WindowsWindowLayout:SWP_NOZORDER | WindowsWindowLayout:SWP_NOACTIVATE;
		return if({ DynLib:callI32(fPos, hwnd as RawPtr, 0 as RawPtr, 0, 0, winW, winH, flags) != 0 }, { 1 }, { 0 });
	}

	replace Function of Int is center(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fWinRect: fnAt(slot: 7);
		local Int is fPos: fnAt(slot: 5);
		if { slot == 0 || fWinRect == 0 || fPos == 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		local CStructBuf is wr: (bytes: WindowsWindowLayout:SIZE_RECT);
		local CStructBuf is work: (bytes: WindowsWindowLayout:SIZE_RECT);
		local Int is ok: 0;
		if { DynLib:callI32(fWinRect, hwnd as RawPtr, wr:addr() as RawPtr) != 0 && queryMonitorWorkRect(hwnd: hwnd, outRect: work) } then {
			local Int is ww: wr:getS32(offset: WindowsWindowLayout:OFF_RECT_RIGHT) - wr:getS32(offset: WindowsWindowLayout:OFF_RECT_LEFT);
			local Int is wh: wr:getS32(offset: WindowsWindowLayout:OFF_RECT_BOTTOM) - wr:getS32(offset: WindowsWindowLayout:OFF_RECT_TOP);
			local Int is wl: work:getS32(offset: WindowsWindowLayout:OFF_RECT_LEFT);
			local Int is wt: work:getS32(offset: WindowsWindowLayout:OFF_RECT_TOP);
			local Int is workW: work:getS32(offset: WindowsWindowLayout:OFF_RECT_RIGHT) - wl;
			local Int is workH: work:getS32(offset: WindowsWindowLayout:OFF_RECT_BOTTOM) - wt;
			local Int is x: wl + (workW - ww) / 2;
			local Int is y: wt + (workH - wh) / 2;
			local Int is flags: WindowsWindowLayout:SWP_NOSIZE | WindowsWindowLayout:SWP_NOZORDER | WindowsWindowLayout:SWP_NOACTIVATE;
			ok: if({ DynLib:callI32(fPos, hwnd as RawPtr, 0 as RawPtr, x, y, 0, 0, flags) != 0 }, { 1 }, { 0 });
		}
		wr:free();
		work:free();
		return ok;
	}

	replace Function of Int is maximize(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fShow: fnAt(slot: 3);
		if { slot == 0 || fShow == 0 } then { return 0; }
		return if({ DynLib:callI32(fShow, Mem:loadI64(ptr: slot, byteOffset: 32) as RawPtr, WindowsWindowLayout:SW_MAXIMIZE) != 0 }, { 1 }, { 0 });
	}

	replace Function of Int is startMove(Int is handle){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fRel: fnAt(slot: 16);
		local Int is fSend: fnAt(slot: 15);
		if { slot == 0 || fSend == 0 } then { return 0; }
		if { fRel != 0 } then { DynLib:callI32(fRel); }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		DynLib:callI64(fSend, hwnd as RawPtr, WindowsWindowLayout:WM_NCLBUTTONDOWN, WindowsWindowLayout:HTCAPTION, 0);
		return 1;
	}

	replace Function of Int is setDecorated(Int is handle, Int is enabled){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fSetLong: fnAt(slot: 10);
		local Int is fPos: fnAt(slot: 5);
		if { slot == 0 || fSetLong == 0 || fPos == 0 } then { return 0; }
		local Int is u32: DynLib:open(path: 'user32.dll');
		local Int is fGetLong: if({ u32 != 0 }, { DynLib:sym(handle: u32, name: 'GetWindowLongPtrW') }, { 0 });
		if { fGetLong == 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		# GWL_STYLE = -16, WS_CAPTION = 0x00C00000, WS_THICKFRAME = 0x00040000, WS_SYSMENU = 0x00080000
		local Int is style: DynLib:callI64(fGetLong, hwnd as RawPtr, -16);
		local Int is mask: 12582912 | 262144 | 524288;
		local Int is nextStyle: if({ enabled != 0 }, { style | mask }, { style & (~mask) });
		DynLib:callI64(fSetLong, hwnd as RawPtr, -16, nextStyle);
		# SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED = 0x37
		DynLib:callI32(fPos, hwnd as RawPtr, 0 as RawPtr, 0, 0, 0, 0, 55);
		return 1;
	}

	replace Function of Int is setAlwaysOnTop(Int is handle, Int is enabled){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fPos: fnAt(slot: 5);
		if { slot == 0 || fPos == 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		# HWND_TOPMOST = -1, HWND_NOTOPMOST = -2, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE = 0x13
		local Int is zAfter: if({ enabled != 0 }, { -1 }, { -2 });
		DynLib:callI32(fPos, hwnd as RawPtr, zAfter as RawPtr, 0, 0, 0, 0, 19);
		return 1;
	}

	replace Function of Int is setOpacity(Int is handle, Int is percent){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		local Int is fSetLong: fnAt(slot: 10);
		if { slot == 0 || fSetLong == 0 } then { return 0; }
		local Int is u32: DynLib:open(path: 'user32.dll');
		if { u32 == 0 } then { return 0; }
		local Int is fGetLong: DynLib:sym(handle: u32, name: 'GetWindowLongPtrW');
		local Int is fSetLayer: DynLib:sym(handle: u32, name: 'SetLayeredWindowAttributes');
		if { fGetLong == 0 || fSetLayer == 0 } then { return 0; }
		local Int is pct: percent;
		if { pct < 10 } then { pct: 10; }
		if { pct > 100 } then { pct: 100; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		# GWL_EXSTYLE = -20, WS_EX_LAYERED = 0x00080000 (524288), LWA_ALPHA = 2
		local Int is exStyle: DynLib:callI64(fGetLong, hwnd as RawPtr, -20);
		if { (exStyle & 524288) == 0 } then {
			DynLib:callI64(fSetLong, hwnd as RawPtr, -20, exStyle | 524288);
		}
		local Int is alpha: (pct * 255 + 50) / 100;
		if { alpha > 255 } then { alpha: 255; }
		DynLib:callI32(fSetLayer, hwnd as RawPtr, 0, alpha, 2);
		return 1;
	}

	replace Function of Int is supportsOsMenuBar(){ return 0; }
	replace Function of Int is menuBegin(Int is appTitleCstr){ return 0; }
	replace Function of Int is menuAddMenu(Int is titleCstr){ return 0; }
	replace Function of Int is menuAddItem(
		Int is parentMenuHandle, Int is itemUid, Int is labelCstr, Int is kind,
		Int is checked, Int is enabled, Int is iconPixelsAddr, Int is iconW, Int is iconH, Int is hasSubmenu
	){ return 0; }
	replace Function of Int is menuUpdateItem(Int is itemUid, Int is labelCstr, Int is checked, Int is enabled){ return 0; }
	replace Function of Int is menuCommit(){ return 0; }
	replace Function of Int is pollMenuAction(){ return 0; }

	local Function is cachePixels(Int is slot, Int is pixelsAddr, Int is width, Int is height, Int is needed){
		if { pixelsAddr == 0 } then { return; }
		local Int is curCap: Mem:loadI64(ptr: slot, byteOffset: 240);
		local Int is curPtr: Mem:loadI64(ptr: slot, byteOffset: 224);
		if { needed > curCap } then {
			local Int is nextPtr: Mem:alloc(bytes: needed);
			if { nextPtr == 0 } then { return; }
			if { curPtr != 0 } then { Mem:free(ptr: curPtr); }
			curPtr: nextPtr;
			Mem:storeI64(ptr: slot, byteOffset: 224, val: curPtr);
			Mem:storeI64(ptr: slot, byteOffset: 240, val: needed);
		}
		if { curPtr != 0 } then {
			Mem:copy(dst: curPtr, src: pixelsAddr, bytes: needed);
			Mem:storeI32(ptr: slot, byteOffset: 232, val: width);
			Mem:storeI32(ptr: slot, byteOffset: 236, val: height);
		}
	}

	local Function of Int is presentLayered(Int is hwnd, Int is pixelsAddr, Int is width, Int is height, Int is needed){
		local Int is fGetDc: fnAt(slot: 22);
		local Int is fRelDc: fnAt(slot: 23);
		local Int is fWinRect: fnAt(slot: 7);
		local Int is fMemDc: auxAt(slot: 0);
		local Int is fDelDc: auxAt(slot: 1);
		local Int is fSel: auxAt(slot: 2);
		local Int is fDelObj: auxAt(slot: 3);
		local Int is fDib: auxAt(slot: 4);
		local Int is fUpd: auxAt(slot: 6);
		if { fGetDc == 0 || fRelDc == 0 || fMemDc == 0 || fDib == 0 || fUpd == 0 } then { return 0; }
		local Int is screenDc: DynLib:callPtr(fGetDc, 0 as RawPtr) as Int;
		if { screenDc == 0 } then { return 0; }
		local Int is memDc: DynLib:callPtr(fMemDc, screenDc as RawPtr) as Int;
		if { memDc == 0 } then {
			DynLib:callI32(fRelDc, 0 as RawPtr, screenDc as RawPtr);
			return 0;
		}
		local CStructBuf is bmi: (bytes: WindowsWindowLayout:SIZE_BITMAPINFO);
		local CStructBuf is bitsBox: (bytes: 8);
		bmi:setI32(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BISIZE, val: WindowsWindowLayout:SIZE_BITMAPINFOHEADER);
		bmi:setI32(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIWIDTH, val: width);
		bmi:setI32(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIHEIGHT, val: -height);
		bmi:setByte(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIPLANES, val: 1);
		bmi:setByte(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIBITCOUNT, val: 32);
		local Int is hBmp: DynLib:callPtr(
			fDib, memDc as RawPtr, bmi:addr() as RawPtr,
			WindowsWindowLayout:DIB_RGB_COLORS, bitsBox:addr() as RawPtr, 0 as RawPtr, 0
		) as Int;
		local Int is ok: 0;
		local Int is dibBits: bitsBox:getI64(offset: 0);
		if { pixelsAddr != 0 && hBmp != 0 && dibBits != 0 } then {
			Mem:copy(dst: dibBits, src: pixelsAddr, bytes: needed);
			local Int is oldBmp: DynLib:callPtr(fSel, memDc as RawPtr, hBmp as RawPtr) as Int;
			local CStructBuf is wr: (bytes: WindowsWindowLayout:SIZE_RECT);
			local CStructBuf is ptDst: (bytes: 8);
			local CStructBuf is sz: (bytes: 8);
			local CStructBuf is ptSrc: (bytes: 8);
			local CStructBuf is bf: (bytes: 4);
			if { fWinRect != 0 && DynLib:callI32(fWinRect, hwnd as RawPtr, wr:addr() as RawPtr) != 0 } then {
				ptDst:setI32(offset: 0, val: wr:getS32(offset: WindowsWindowLayout:OFF_RECT_LEFT));
				ptDst:setI32(offset: 4, val: wr:getS32(offset: WindowsWindowLayout:OFF_RECT_TOP));
			}
			sz:setI32(offset: 0, val: width);
			sz:setI32(offset: 4, val: height);
			bf:setByte(offset: 0, val: WindowsWindowLayout:AC_SRC_OVER);
			bf:setByte(offset: 2, val: 255);
			bf:setByte(offset: 3, val: WindowsWindowLayout:AC_SRC_ALPHA);
			local Int is updOk: DynLib:callI32(
				fUpd, hwnd as RawPtr, screenDc as RawPtr, ptDst:addr() as RawPtr,
				sz:addr() as RawPtr, memDc as RawPtr, ptSrc:addr() as RawPtr,
				0, bf:addr() as RawPtr, WindowsWindowLayout:ULW_ALPHA
			);
			ok: if({ updOk != 0 }, { 1 }, { 0 });
			wr:free();
			ptDst:free();
			sz:free();
			ptSrc:free();
			bf:free();
			DynLib:callPtr(fSel, memDc as RawPtr, oldBmp as RawPtr);
		}
		bmi:free();
		bitsBox:free();
		if { hBmp != 0 && fDelObj != 0 } then { DynLib:callI32(fDelObj, hBmp as RawPtr); }
		if { fDelDc != 0 } then { DynLib:callI32(fDelDc, memDc as RawPtr); }
		DynLib:callI32(fRelDc, 0 as RawPtr, screenDc as RawPtr);
		return ok;
	}

	replace Function of Int is present(Int is handle, Int is pixelsAddr, Int is width, Int is height){
		local Int is slot: WindowsWindowState:slotFor(handle: handle);
		if { slot == 0 || pixelsAddr == 0 || width <= 0 || height <= 0 } then { return 0; }
		local Int is hwnd: Mem:loadI64(ptr: slot, byteOffset: 32);
		if { hwnd == 0 } then { return 0; }
		local Int is needed: width * height * 4;
		cachePixels(slot: slot, pixelsAddr: pixelsAddr, width: width, height: height, needed: needed);
		if { Mem:loadS32(ptr: slot, byteOffset: 148) != 0 } then {
			return presentLayered(hwnd: hwnd, pixelsAddr: pixelsAddr, width: width, height: height, needed: needed);
		}
		local Int is fGetDc: fnAt(slot: 22);
		local Int is fRelDc: fnAt(slot: 23);
		local Int is fStretch: WindowsWindowCallbacks:fnTable;
		if { fGetDc == 0 || fRelDc == 0 || fStretch == 0 } then { return 0; }
		local Int is stretchFn: Mem:loadI64(ptr: fStretch, byteOffset: 88);
		if { stretchFn == 0 } then { return 0; }
		local Int is hdc: DynLib:callPtr(fGetDc, hwnd as RawPtr) as Int;
		if { hdc == 0 } then { return 0; }
		local CStructBuf is bmi: (bytes: WindowsWindowLayout:SIZE_BITMAPINFO);
		bmi:setI32(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BISIZE, val: WindowsWindowLayout:SIZE_BITMAPINFOHEADER);
		bmi:setI32(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIWIDTH, val: width);
		bmi:setI32(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIHEIGHT, val: -height);
		bmi:setByte(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIPLANES, val: 1);
		bmi:setByte(offset: WindowsWindowLayout:OFF_BITMAPINFOHEADER_BIBITCOUNT, val: 32);
		local Int is drawn: DynLib:callI32(
			stretchFn, hdc as RawPtr, 0, 0, width, height,
			0, 0, width, height, pixelsAddr as RawPtr, bmi:addr() as RawPtr,
			WindowsWindowLayout:DIB_RGB_COLORS, WindowsWindowLayout:SRCCOPY
		);
		bmi:free();
		DynLib:callI32(fRelDc, hwnd as RawPtr, hdc as RawPtr);
		return if({ drawn > 0 }, { 1 }, { 0 });
	}
}
