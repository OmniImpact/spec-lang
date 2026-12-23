#! Package base:sysabi:windows
#! Pure-Spec Windows [ConsoleAbi] calling `kernel32.dll` via `DynLib`.
#! Includes guarded `AttachConsole(ATTACH_PARENT_PROCESS)` for GUI (`-mwindows`) apps
#! with a one-time leading `\n` on the first write so output doesn't collide with the shell prompt.

Class of ConsoleAbi is WindowsConsoleAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', ConsoleAbi],
		['base', 'sysabi', 'windows', WindowsConsoleLayout]
	];

	# Native table slots (8 bytes each, 12 slots = 96 bytes):
	# 0: GetStdHandle, 1: GetConsoleMode, 2: SetConsoleMode, 3: GetConsoleScreenBufferInfo
	# 4: GetFileType, 5: AttachConsole, 6: ReadFile, 7: WriteFile
	# 8: WaitForSingleObject, 9: GetNumberOfConsoleInputEvents, 10: PeekConsoleInputW, 11: ReadConsoleInputW
	held Int is fnTable: WindowsConsoleAbi():buildTable();
	# State buf (16 bytes): [0] attachedFlag (i32), [4] needLeadingNl (i32), [8] attachAttempted (i32)
	held Int is stateBuf: WindowsConsoleAbi():allocState();

	Function of Int is buildTable(){
		local Int is h: DynLib:open(path: 'kernel32.dll');
		if { h == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 96);
		if { t == 0 } then {
			DynLib:close(handle: h);
			return 0;
		}
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_GETSTDHANDLE));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_GETCONSOLEMODE));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_SETCONSOLEMODE));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_GETCONSOLESCREENBUFFERINFO));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_GETFILETYPE));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_ATTACHCONSOLE));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_READFILE));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_WRITEFILE));
		Mem:storeI64(ptr: t, byteOffset: 64, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_WAITFORSINGLEOBJECT));
		Mem:storeI64(ptr: t, byteOffset: 72, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_GETNUMBEROFCONSOLEINPUTEVENTS));
		Mem:storeI64(ptr: t, byteOffset: 80, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_PEEKCONSOLEINPUTW));
		Mem:storeI64(ptr: t, byteOffset: 88, val: DynLib:sym(handle: h, name: WindowsConsoleLayout:SYM_READCONSOLEINPUTW));
		return t;
	}

	Function of Int is allocState(){
		local Int is s: Mem:alloc(bytes: 16);
		if { s != 0 } then { Mem:set(dst: s, byteVal: 0, bytes: 16); }
		return s;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsConsoleAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Int is stdHandle(Int is which){
		local Int is fGet: fnAt(slot: 0);
		if { fGet == 0 } then { return 0; }
		local Int is h: DynLib:callPtr(fGet, which & 4294967295) as Int;
		if { h == -1 } then { return 0; }
		return h;
	}

	local Function of Int is ensureOutputHandle(Int is which){
		local Int is h: stdHandle(which: which);
		if { h != 0 } then { return h; }
		local Int is st: WindowsConsoleAbi:stateBuf;
		if { st != 0 && Mem:loadS32(ptr: st, byteOffset: 8) == 0 } then {
			Mem:storeI32(ptr: st, byteOffset: 8, val: 1);
			local Int is fAttach: fnAt(slot: 5);
			if { fAttach != 0 } then {
				# ATTACH_PARENT_PROCESS = (DWORD)-1 = 0xFFFFFFFF
				if { DynLib:callI32(fAttach, 4294967295) != 0 } then {
					Mem:storeI32(ptr: st, byteOffset: 0, val: 1);
					Mem:storeI32(ptr: st, byteOffset: 4, val: 1);
				}
			}
		}
		return stdHandle(which: which);
	}

	local Function is writeRaw(Int is h, Int is dataAddr, Int is len){
		if { h == 0 || dataAddr == 0 || len <= 0 } then { return; }
		local Int is fWrite: fnAt(slot: 7);
		if { fWrite == 0 } then { return; }
		local Int is st: WindowsConsoleAbi:stateBuf;
		if { st != 0 && Mem:loadS32(ptr: st, byteOffset: 4) != 0 } then {
			Mem:storeI32(ptr: st, byteOffset: 4, val: 0);
			local CStructBuf is nlBox: (bytes: 8);
			if { nlBox:addr() != 0 } then {
				nlBox:setByte(offset: 0, val: 10);
				DynLib:callI32(fWrite, h as RawPtr, nlBox:addr() as RawPtr, 1, (nlBox:addr() + 4) as RawPtr, 0 as RawPtr);
			}
			nlBox:free();
		}
		local CStructBuf is writtenBox: (bytes: 4);
		if { writtenBox:addr() != 0 } then {
			DynLib:callI32(fWrite, h as RawPtr, dataAddr as RawPtr, len & 4294967295, writtenBox:addr() as RawPtr, 0 as RawPtr);
		}
		writtenBox:free();
	}

	local Function is writeLineTo(Int is which, Int is dataAddr, Int is len){
		local Int is h: ensureOutputHandle(which: which);
		if { h == 0 } then { return; }
		if { dataAddr != 0 && len > 0 } then {
			writeRaw(h: h, dataAddr: dataAddr, len: len);
		}
		local CStructBuf is nlBox: (bytes: 8);
		if { nlBox:addr() != 0 } then {
			nlBox:setByte(offset: 0, val: 10);
			local Int is fWrite: fnAt(slot: 7);
			if { fWrite != 0 } then {
				DynLib:callI32(fWrite, h as RawPtr, nlBox:addr() as RawPtr, 1, (nlBox:addr() + 4) as RawPtr, 0 as RawPtr);
			}
		}
		nlBox:free();
	}

	replace Function is print(Int is dataAddr, Int is len){
		writeRaw(h: ensureOutputHandle(which: WindowsConsoleLayout:STD_OUTPUT_HANDLE), dataAddr: dataAddr, len: len);
	}

	replace Function is printLine(Int is dataAddr, Int is len){
		writeLineTo(which: WindowsConsoleLayout:STD_OUTPUT_HANDLE, dataAddr: dataAddr, len: len);
	}

	replace Function is errorLine(Int is dataAddr, Int is len){
		writeLineTo(which: WindowsConsoleLayout:STD_ERROR_HANDLE, dataAddr: dataAddr, len: len);
	}

	replace Function of Int is readLine(Int is outLenAddr){
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: 0); }
		local Int is h: stdHandle(which: WindowsConsoleLayout:STD_INPUT_HANDLE);
		local Int is fRead: fnAt(slot: 6);
		if { h == 0 || fRead == 0 } then { return 0; }
		local Int is cap: 256;
		local Int is len: 0;
		local Int is buf: Mem:alloc(bytes: cap);
		if { buf == 0 } then { return 0; }
		local CStructBuf is chBox: (bytes: 8);
		local Boolean is gotAny: false;
		local Boolean is done: false;
		while { !done } {
			local Int is got: 0;
			if { chBox:addr() != 0 &&
				DynLib:callI32(fRead, h as RawPtr, chBox:addr() as RawPtr, 1, (chBox:addr() + 4) as RawPtr, 0 as RawPtr) != 0 } then {
				got: chBox:getU32(offset: 4);
			}
			if { got <= 0 } then {
				done: true;
			} else {
				gotAny: true;
				local Int is b: chBox:getByte(offset: 0) & 255;
				if { b == 10 } then {
					done: true;
				} else if { b != 13 } then {
					if { len + 2 >= cap } then {
						local Int is nextCap: cap * 2;
						local Int is nextBuf: Mem:alloc(bytes: nextCap);
						if { nextBuf == 0 } then {
							done: true;
						} else {
							Mem:copy(dst: nextBuf, src: buf, bytes: len);
							Mem:free(ptr: buf);
							buf: nextBuf;
							cap: nextCap;
						}
					}
					if { !done } then {
						Mem:storeByte(ptr: buf, byteOffset: len, val: b);
						len++;
					}
				}
			}
		}
		chBox:free();
		if { !gotAny } then {
			Mem:free(ptr: buf);
			return 0;
		}
		Mem:storeByte(ptr: buf, byteOffset: len, val: 0);
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: len); }
		return buf;
	}

	replace Function of Int is readBytes(Int is dstAddr, Int is count){
		if { dstAddr == 0 || count <= 0 } then { return 0; }
		local Int is h: stdHandle(which: WindowsConsoleLayout:STD_INPUT_HANDLE);
		local Int is fRead: fnAt(slot: 6);
		if { h == 0 || fRead == 0 } then { return 0; }
		local CStructBuf is gotBox: (bytes: 4);
		local Int is got: 0;
		if { gotBox:addr() != 0 &&
			DynLib:callI32(fRead, h as RawPtr, dstAddr as RawPtr, count & 4294967295, gotBox:addr() as RawPtr, 0 as RawPtr) != 0 } then {
			got: gotBox:getU32(offset: 0);
		}
		gotBox:free();
		return got;
	}

	replace Function is setBinaryMode(){
		# Raw Win32 ReadFile/WriteFile handles do not perform CRT newline translation.
		return;
	}

	replace Function is setRawMode(Boolean is enabled){
		local Int is h: stdHandle(which: WindowsConsoleLayout:STD_INPUT_HANDLE);
		local Int is fGet: fnAt(slot: 1);
		local Int is fSet: fnAt(slot: 2);
		if { h == 0 || fGet == 0 || fSet == 0 } then { return; }
		local CStructBuf is modeBox: (bytes: 4);
		if { modeBox:addr() != 0 && DynLib:callI32(fGet, h as RawPtr, modeBox:addr() as RawPtr) != 0 } then {
			local Int is mode: modeBox:getU32(offset: 0);
			local Int is rawFlags: WindowsConsoleLayout:ENABLE_ECHO_INPUT |
				WindowsConsoleLayout:ENABLE_LINE_INPUT |
				WindowsConsoleLayout:ENABLE_PROCESSED_INPUT;
			local Int is nextMode: if({ enabled }, { mode & (~rawFlags) }, { mode | rawFlags });
			DynLib:callI32(fSet, h as RawPtr, nextMode & 4294967295);
		}
		modeBox:free();
	}

	replace Function of Int is pollByte(Int is timeoutMs){
		local Int is h: stdHandle(which: WindowsConsoleLayout:STD_INPUT_HANDLE);
		local Int is fWait: fnAt(slot: 8);
		local Int is fRead: fnAt(slot: 6);
		if { h == 0 || fWait == 0 || fRead == 0 } then { return -1; }
		local Int is ms: if({ timeoutMs < 0 }, { WindowsConsoleLayout:INFINITE }, { timeoutMs & 4294967295 });
		local Int is rc: DynLib:callU32(fWait, h as RawPtr, ms) & 4294967295;
		if { rc != WindowsConsoleLayout:WAIT_OBJECT_0 } then { return -1; }
		local CStructBuf is chBox: (bytes: 8);
		local Int is result: -1;
		if { chBox:addr() != 0 &&
			DynLib:callI32(fRead, h as RawPtr, chBox:addr() as RawPtr, 1, (chBox:addr() + 4) as RawPtr, 0 as RawPtr) != 0 &&
			chBox:getU32(offset: 4) > 0 } then {
			result: chBox:getByte(offset: 0) & 255;
		}
		chBox:free();
		return result;
	}

	local Function of Int is readS16(CStructBuf is buf, Int is off){
		local Int is lo: buf:getByte(offset: off) & 255;
		local Int is hi: buf:getByte(offset: off + 1) & 255;
		local Int is v: (hi << 8) | lo;
		if { v >= 32768 } then { return v - 65536; }
		return v;
	}

	replace Function of Int is termWidth(){
		local Int is h: stdHandle(which: WindowsConsoleLayout:STD_OUTPUT_HANDLE);
		local Int is fInfo: fnAt(slot: 3);
		if { h == 0 || fInfo == 0 } then { return 78; }
		local CStructBuf is csbi: (bytes: WindowsConsoleLayout:SIZE_CONSOLE_SCREEN_BUFFER_INFO);
		local Int is cols: 78;
		if { csbi:addr() != 0 && DynLib:callI32(fInfo, h as RawPtr, csbi:addr() as RawPtr) != 0 } then {
			local Int is srOff: WindowsConsoleLayout:OFF_CONSOLE_SCREEN_BUFFER_INFO_SRWINDOW;
			local Int is left: readS16(buf: csbi, off: srOff + WindowsConsoleLayout:OFF_SMALL_RECT_LEFT);
			local Int is right: readS16(buf: csbi, off: srOff + WindowsConsoleLayout:OFF_SMALL_RECT_RIGHT);
			local Int is w: right - left + 1;
			if { w > 0 } then { cols: w; }
		}
		csbi:free();
		return cols;
	}

	replace Function of Int is termHeight(){
		local Int is h: stdHandle(which: WindowsConsoleLayout:STD_OUTPUT_HANDLE);
		local Int is fInfo: fnAt(slot: 3);
		if { h == 0 || fInfo == 0 } then { return 24; }
		local CStructBuf is csbi: (bytes: WindowsConsoleLayout:SIZE_CONSOLE_SCREEN_BUFFER_INFO);
		local Int is rows: 24;
		if { csbi:addr() != 0 && DynLib:callI32(fInfo, h as RawPtr, csbi:addr() as RawPtr) != 0 } then {
			local Int is srOff: WindowsConsoleLayout:OFF_CONSOLE_SCREEN_BUFFER_INFO_SRWINDOW;
			local Int is top: readS16(buf: csbi, off: srOff + WindowsConsoleLayout:OFF_SMALL_RECT_TOP);
			local Int is bottom: readS16(buf: csbi, off: srOff + WindowsConsoleLayout:OFF_SMALL_RECT_BOTTOM);
			local Int is ht: bottom - top + 1;
			if { ht > 0 } then { rows: ht; }
		}
		csbi:free();
		return rows;
	}

	replace Function of Boolean is isTty(){
		local Int is h: stdHandle(which: WindowsConsoleLayout:STD_OUTPUT_HANDLE);
		local Int is fType: fnAt(slot: 4);
		local Int is fMode: fnAt(slot: 1);
		if { h == 0 || fType == 0 } then { return false; }
		if { (DynLib:callU32(fType, h as RawPtr) & 4294967295) != WindowsConsoleLayout:FILE_TYPE_CHAR } then {
			return false;
		}
		if { fMode == 0 } then { return true; }
		local CStructBuf is modeBox: (bytes: 4);
		local Boolean is ok: modeBox:addr() != 0 && DynLib:callI32(fMode, h as RawPtr, modeBox:addr() as RawPtr) != 0;
		modeBox:free();
		return ok;
	}

	replace Function of Boolean is enableVt(){
		local Int is h: stdHandle(which: WindowsConsoleLayout:STD_OUTPUT_HANDLE);
		local Int is fGet: fnAt(slot: 1);
		local Int is fSet: fnAt(slot: 2);
		if { h == 0 || fGet == 0 || fSet == 0 } then { return false; }
		local CStructBuf is modeBox: (bytes: 4);
		local Boolean is ok: false;
		if { modeBox:addr() != 0 && DynLib:callI32(fGet, h as RawPtr, modeBox:addr() as RawPtr) != 0 } then {
			local Int is mode: modeBox:getU32(offset: 0) | WindowsConsoleLayout:ENABLE_VIRTUAL_TERMINAL_PROCESSING;
			ok: DynLib:callI32(fSet, h as RawPtr, mode & 4294967295) != 0;
		}
		modeBox:free();
		return ok;
	}
}
