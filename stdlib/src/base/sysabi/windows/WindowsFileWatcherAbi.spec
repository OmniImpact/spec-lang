#! Package base:sysabi:windows
#! Pure-Spec Windows [FileWatcherAbi] calling `kernel32.dll` (`ReadDirectoryChangesW` overlapped I/O) via `DynLib`.

Class of FileWatcherAbi is WindowsFileWatcherAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', FileWatcherAbi],
		['base', 'sysabi', 'windows', [Win32Utf16, WindowsDirLayout, WindowsFileWatcherLayout]]
	];

	# Native table slots (8 bytes each, 10 slots = 80 bytes):
	# 0: CreateFileW, 1: ReadDirectoryChangesW, 2: CreateEventW, 3: ResetEvent
	# 4: WaitForMultipleObjects, 5: GetOverlappedResult, 6: CancelIoEx, 7: CloseHandle, 8: GetLastError
	# 9: GetFileAttributesW
	held Int is fnTable: WindowsFileWatcherAbi():buildTable();
	held Int is MAX_DIRS: 32;
	held Int is BUF_BYTES: 4096;

	Function of Int is buildTable(){
		local Int is h: DynLib:open(path: 'kernel32.dll');
		if { h == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 80);
		if { t == 0 } then {
			DynLib:close(handle: h);
			return 0;
		}
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_CREATEFILEW));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_READDIRECTORYCHANGESW));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_CREATEEVENTW));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_RESETEVENT));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_WAITFORMULTIPLEOBJECTS));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_GETOVERLAPPEDRESULT));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_CANCELIOEX));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_CLOSEHANDLE));
		Mem:storeI64(ptr: t, byteOffset: 64, val: DynLib:sym(handle: h, name: WindowsFileWatcherLayout:SYM_GETLASTERROR));
		Mem:storeI64(ptr: t, byteOffset: 72, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_GETFILEATTRIBUTESW));
		return t;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsFileWatcherAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	# Watcher state layout:
	# [0] count (i64), [8] events array (MAX_DIRS * 8), [8 + 256] slots array (MAX_DIRS * 8)
	# Each slot pointer:
	#   [0] hDir (i64), [8] hEvent (i64), [16] bufPtr (i64), [24] pendingOff (i32), [28] pendingLen (i32),
	#   [32] dirPathPtr (i64), [40] OVERLAPPED (SIZE_OVERLAPPED)
	replace Function of Int is open(Int is outBackendAddr){
		if { outBackendAddr != 0 } then {
			# 2 = FileWatchBackend:WINDOWS
			Mem:storeI64(ptr: outBackendAddr, byteOffset: 0, val: 2);
		}
		local Int is fCreate: fnAt(slot: 0);
		local Int is fRead: fnAt(slot: 1);
		local Int is fEvt: fnAt(slot: 2);
		if { fCreate == 0 || fRead == 0 || fEvt == 0 } then { return 0; }
		local Int is total: 8 + (WindowsFileWatcherAbi:MAX_DIRS * 16);
		local Int is st: Mem:alloc(bytes: total);
		if { st == 0 } then { return 0; }
		Mem:set(dst: st, byteVal: 0, bytes: total);
		return st;
	}

	local Function of Boolean is armSlot(Int is slot){
		local Int is fRead: fnAt(slot: 1);
		local Int is fReset: fnAt(slot: 3);
		local Int is hDir: Mem:loadI64(ptr: slot, byteOffset: 0);
		local Int is hEvt: Mem:loadI64(ptr: slot, byteOffset: 8);
		local Int is bufPtr: Mem:loadI64(ptr: slot, byteOffset: 16);
		local Int is ov: slot + 40;
		if { fRead == 0 || hDir == 0 || hEvt == 0 || bufPtr == 0 } then { return false; }
		if { fReset != 0 } then { DynLib:callI32(fReset, hEvt as RawPtr); }
		Mem:set(dst: ov, byteVal: 0, bytes: WindowsFileWatcherLayout:SIZE_OVERLAPPED);
		Mem:storeI64(ptr: ov, byteOffset: WindowsFileWatcherLayout:OFF_OVERLAPPED_HEVENT, val: hEvt);
		local Int is filter: WindowsFileWatcherLayout:FILE_NOTIFY_CHANGE_FILE_NAME |
			WindowsFileWatcherLayout:FILE_NOTIFY_CHANGE_DIR_NAME |
			WindowsFileWatcherLayout:FILE_NOTIFY_CHANGE_LAST_WRITE |
			WindowsFileWatcherLayout:FILE_NOTIFY_CHANGE_SIZE;
		local Int is rc: DynLib:callI32(
			fRead, hDir as RawPtr, bufPtr as RawPtr, WindowsFileWatcherAbi:BUF_BYTES,
			0, filter, 0 as RawPtr, ov as RawPtr, 0 as RawPtr
		);
		if { rc != 0 } then { return true; }
		local Int is fErr: fnAt(slot: 8);
		if { fErr != 0 && (DynLib:callU32(fErr) & 4294967295) == WindowsFileWatcherLayout:ERROR_IO_PENDING } then {
			return true;
		}
		return false;
	}

	replace Function of Boolean is addDir(Int is watchHandle, Int is dirCstr){
		if { watchHandle == 0 || dirCstr == 0 } then { return false; }
		local Int is count: Mem:loadI64(ptr: watchHandle, byteOffset: 0);
		if { count >= WindowsFileWatcherAbi:MAX_DIRS } then { return false; }
		local Int is wDir: Win32Utf16:fromUtf8Cstr(utf8Cstr: dirCstr);
		if { wDir == 0 } then { return false; }
		local Int is fCreate: fnAt(slot: 0);
		local Int is fEvt: fnAt(slot: 2);
		local Int is fClose: fnAt(slot: 7);
		local Int is share: WindowsFileWatcherLayout:FILE_SHARE_READ |
			WindowsFileWatcherLayout:FILE_SHARE_WRITE |
			WindowsFileWatcherLayout:FILE_SHARE_DELETE;
		local Int is flags: WindowsFileWatcherLayout:FILE_FLAG_BACKUP_SEMANTICS |
			WindowsFileWatcherLayout:FILE_FLAG_OVERLAPPED;
		local Int is hDir: DynLib:callPtr(
			fCreate, wDir as RawPtr, WindowsFileWatcherLayout:FILE_LIST_DIRECTORY,
			share, 0 as RawPtr, WindowsFileWatcherLayout:OPEN_EXISTING, flags, 0 as RawPtr
		) as Int;
		Mem:free(ptr: wDir);
		if { hDir == 0 || hDir == -1 } then { return false; }
		local Int is hEvt: DynLib:callPtr(fEvt, 0 as RawPtr, 1, 0, 0 as RawPtr) as Int;
		local Int is bufPtr: Mem:alloc(bytes: WindowsFileWatcherAbi:BUF_BYTES);
		local Int is dLen: Mem:cstrLen(cstrAddr: dirCstr);
		local Int is dCopy: Mem:alloc(bytes: dLen + 1);
		local Int is slot: Mem:alloc(bytes: 40 + WindowsFileWatcherLayout:SIZE_OVERLAPPED);
		if { hEvt == 0 || bufPtr == 0 || dCopy == 0 || slot == 0 } then {
			if { fClose != 0 } then { DynLib:callI32(fClose, hDir as RawPtr); }
			if { hEvt != 0 && fClose != 0 } then { DynLib:callI32(fClose, hEvt as RawPtr); }
			if { bufPtr != 0 } then { Mem:free(ptr: bufPtr); }
			if { dCopy != 0 } then { Mem:free(ptr: dCopy); }
			if { slot != 0 } then { Mem:free(ptr: slot); }
			return false;
		}
		Mem:copy(dst: dCopy, src: dirCstr, bytes: dLen);
		Mem:storeByte(ptr: dCopy, byteOffset: dLen, val: 0);
		Mem:set(dst: slot, byteVal: 0, bytes: 40 + WindowsFileWatcherLayout:SIZE_OVERLAPPED);
		Mem:storeI64(ptr: slot, byteOffset: 0, val: hDir);
		Mem:storeI64(ptr: slot, byteOffset: 8, val: hEvt);
		Mem:storeI64(ptr: slot, byteOffset: 16, val: bufPtr);
		Mem:storeI64(ptr: slot, byteOffset: 32, val: dCopy);
		if { !armSlot(slot: slot) } then {
			if { fClose != 0 } then {
				DynLib:callI32(fClose, hDir as RawPtr);
				DynLib:callI32(fClose, hEvt as RawPtr);
			}
			Mem:free(ptr: bufPtr);
			Mem:free(ptr: dCopy);
			Mem:free(ptr: slot);
			return false;
		}
		local Int is evArr: watchHandle + 8;
		local Int is slArr: evArr + (WindowsFileWatcherAbi:MAX_DIRS * 8);
		Mem:storeI64(ptr: evArr, byteOffset: count * 8, val: hEvt);
		Mem:storeI64(ptr: slArr, byteOffset: count * 8, val: slot);
		Mem:storeI64(ptr: watchHandle, byteOffset: 0, val: count + 1);
		return true;
	}

	local Function of Int is mapAction(Int is action){
		if { action == WindowsFileWatcherLayout:FILE_ACTION_ADDED } then { return 0; }
		if { action == WindowsFileWatcherLayout:FILE_ACTION_REMOVED } then { return 2; }
		if { action == WindowsFileWatcherLayout:FILE_ACTION_RENAMED_OLD_NAME } then { return 3; }
		if { action == WindowsFileWatcherLayout:FILE_ACTION_RENAMED_NEW_NAME } then { return 0; }
		return 1;
	}

	local Function of Boolean is isDirPath(Int is fullUtf8Cstr){
		local Int is fAttr: fnAt(slot: 9);
		if { fAttr == 0 || fullUtf8Cstr == 0 } then { return false; }
		local Int is wPath: Win32Utf16:fromUtf8Cstr(utf8Cstr: fullUtf8Cstr);
		if { wPath == 0 } then { return false; }
		local Int is attrs: DynLib:callU32(fAttr, wPath as RawPtr) & 4294967295;
		Mem:free(ptr: wPath);
		return attrs != WindowsDirLayout:INVALID_FILE_ATTRIBUTES &&
			(attrs & WindowsDirLayout:FILE_ATTRIBUTE_DIRECTORY) != 0;
	}

	local Function of Int is emitNotify(Int is slot, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		local Int is bufPtr: Mem:loadI64(ptr: slot, byteOffset: 16);
		local Int is off: Mem:loadS32(ptr: slot, byteOffset: 24);
		local Int is info: bufPtr + off;
		local Int is nextOff: Mem:loadU32(ptr: info, byteOffset: WindowsFileWatcherLayout:OFF_FILE_NOTIFY_INFORMATION_NEXTENTRYOFFSET);
		local Int is action: Mem:loadU32(ptr: info, byteOffset: WindowsFileWatcherLayout:OFF_FILE_NOTIFY_INFORMATION_ACTION);
		local Int is fnBytes: Mem:loadU32(ptr: info, byteOffset: WindowsFileWatcherLayout:OFF_FILE_NOTIFY_INFORMATION_FILENAMELENGTH);
		local Int is fnPtr: info + WindowsFileWatcherLayout:OFF_FILE_NOTIFY_INFORMATION_FILENAME;
		local Int is kind: mapAction(action: action);
		local Boolean is skipDirMod: false;
		if { outKindAddr != 0 } then {
			Mem:storeI64(ptr: outKindAddr, byteOffset: 0, val: kind);
		}
		if { outPathBuf != 0 && pathCap > 1 } then {
			local Int is wCopy: Mem:alloc(bytes: fnBytes + 2);
			if { wCopy != 0 } then {
				Mem:copy(dst: wCopy, src: fnPtr, bytes: fnBytes);
				Mem:storeByte(ptr: wCopy, byteOffset: fnBytes, val: 0);
				Mem:storeByte(ptr: wCopy, byteOffset: fnBytes + 1, val: 0);
				local Int is dirPtr: Mem:loadI64(ptr: slot, byteOffset: 32);
				local Int is dLen: Mem:cstrLen(cstrAddr: dirPtr);
				local Int is pos: 0;
				if { dLen > 0 && dLen + 2 < pathCap } then {
					Mem:copy(dst: outPathBuf, src: dirPtr, bytes: dLen);
					Mem:storeByte(ptr: outPathBuf, byteOffset: dLen, val: 47);
					pos: dLen + 1;
				}
				Win32Utf16:toUtf8PathBuf(utf16Ptr: wCopy, dstAddr: outPathBuf + pos, dstCap: pathCap - pos);
				Mem:free(ptr: wCopy);
				if { kind == 1 && isDirPath(fullUtf8Cstr: outPathBuf) } then {
					skipDirMod: true;
				}
			}
		}
		if { nextOff == 0 } then {
			Mem:storeI32(ptr: slot, byteOffset: 24, val: 0);
			Mem:storeI32(ptr: slot, byteOffset: 28, val: 0);
			armSlot(slot: slot);
		} else {
			Mem:storeI32(ptr: slot, byteOffset: 24, val: off + nextOff);
		}
		return if({ skipDirMod }, { -2 }, { 1 });
	}

	replace Function of Int is poll(Int is watchHandle, Int is timeoutMs, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		if { watchHandle == 0 } then { return -1; }
		local Int is count: Mem:loadI64(ptr: watchHandle, byteOffset: 0);
		if { count <= 0 } then { return 0; }
		local Int is evArr: watchHandle + 8;
		local Int is slArr: evArr + (WindowsFileWatcherAbi:MAX_DIRS * 8);
		local Int is fWait: fnAt(slot: 4);
		local Int is fRes: fnAt(slot: 5);
		local Int is attempt: 0;
		while { attempt < 16 } {
			# Drain any already-pending entries first.
			local Int is i: 0;
			while { i < count } {
				local Int is slot: Mem:loadI64(ptr: slArr, byteOffset: i * 8);
				if { slot != 0 && Mem:loadS32(ptr: slot, byteOffset: 28) > 0 } then {
					local Int is er: emitNotify(slot: slot, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap);
					if { er != -2 } then { return er; }
				} else {
					i++;
				}
			}
			if { fWait == 0 || fRes == 0 } then { return -1; }
			local Int is waitMs: if({ attempt == 0 }, { if({ timeoutMs < 0 }, { 0 }, { timeoutMs & 4294967295 }) }, { 10 });
			local Int is idx: DynLib:callU32(fWait, count & 4294967295, evArr as RawPtr, 0, waitMs) & 4294967295;
			if { idx == WindowsFileWatcherLayout:WAIT_TIMEOUT } then { return 0; }
			if { idx >= count } then { return -1; }
			local Int is hitSlot: Mem:loadI64(ptr: slArr, byteOffset: idx * 8);
			if { hitSlot == 0 } then { return 0; }
			local CStructBuf is gotBox: (bytes: 4);
			local Int is bytes: 0;
			local Int is hDir: Mem:loadI64(ptr: hitSlot, byteOffset: 0);
			if { gotBox:addr() != 0 && DynLib:callI32(fRes, hDir as RawPtr, (hitSlot + 40) as RawPtr, gotBox:addr() as RawPtr, 0) != 0 } then {
				bytes: gotBox:getU32(offset: 0);
			}
			gotBox:free();
			if { bytes <= 0 } then {
				armSlot(slot: hitSlot);
				return 0;
			}
			Mem:storeI32(ptr: hitSlot, byteOffset: 24, val: 0);
			Mem:storeI32(ptr: hitSlot, byteOffset: 28, val: bytes);
			local Int is hr: emitNotify(slot: hitSlot, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap);
			if { hr != -2 } then { return hr; }
			if { timeoutMs <= 0 && Mem:loadS32(ptr: hitSlot, byteOffset: 28) <= 0 } then { return 0; }
			attempt++;
		}
		return 0;
	}

	replace Function is close(Int is watchHandle){
		if { watchHandle == 0 } then { return; }
		local Int is count: Mem:loadI64(ptr: watchHandle, byteOffset: 0);
		local Int is evArr: watchHandle + 8;
		local Int is slArr: evArr + (WindowsFileWatcherAbi:MAX_DIRS * 8);
		local Int is fCancel: fnAt(slot: 6);
		local Int is fClose: fnAt(slot: 7);
		local Int is i: 0;
		while { i < count } {
			local Int is slot: Mem:loadI64(ptr: slArr, byteOffset: i * 8);
			if { slot != 0 } then {
				local Int is hDir: Mem:loadI64(ptr: slot, byteOffset: 0);
				local Int is hEvt: Mem:loadI64(ptr: slot, byteOffset: 8);
				local Int is bufPtr: Mem:loadI64(ptr: slot, byteOffset: 16);
				local Int is dirPtr: Mem:loadI64(ptr: slot, byteOffset: 32);
				if { fCancel != 0 && hDir != 0 } then { DynLib:callI32(fCancel, hDir as RawPtr, 0 as RawPtr); }
				if { fClose != 0 && hDir != 0 } then { DynLib:callI32(fClose, hDir as RawPtr); }
				if { fClose != 0 && hEvt != 0 } then { DynLib:callI32(fClose, hEvt as RawPtr); }
				if { bufPtr != 0 } then { Mem:free(ptr: bufPtr); }
				if { dirPtr != 0 } then { Mem:free(ptr: dirPtr); }
				Mem:free(ptr: slot);
			}
			i++;
		}
		Mem:free(ptr: watchHandle);
	}
}
