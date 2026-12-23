#! Package base:sysabi:windows
#! Pure-Spec Windows [DirAbi] calling `kernel32.dll` via `DynLib`
#! using UTF-16 (`*W`) APIs for full Unicode path support.

Class of DirAbi is WindowsDirAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', DirAbi],
		['base', 'sysabi', 'windows', [Win32Utf16, WindowsDirLayout]]
	];

	# Native table slots (8 bytes each, 9 slots = 72 bytes):
	# 0: FindFirstFileW, 1: FindNextFileW, 2: FindClose, 3: GetFileAttributesExW
	# 4: CreateDirectoryW, 5: RemoveDirectoryW, 6: GetModuleFileNameW, 7: GetLastError, 8: GetUserNameA
	held Int is fnTable: WindowsDirAbi():buildTable();
	# 100ns ticks between 1601-01-01 and 1970-01-01.
	held Int is FILETIME_UNIX_EPOCH_TICKS: 116444736000000000;

	Function of Int is buildTable(){
		local Int is h: DynLib:open(path: 'kernel32.dll');
		if { h == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 72);
		if { t == 0 } then {
			DynLib:close(handle: h);
			return 0;
		}
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_FINDFIRSTFILEW));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_FINDNEXTFILEW));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_FINDCLOSE));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_GETFILEATTRIBUTESEXW));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_CREATEDIRECTORYW));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_REMOVEDIRECTORYW));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_GETMODULEFILENAMEW));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: h, name: WindowsDirLayout:SYM_GETLASTERROR));
		local Int is hAdv: DynLib:open(path: 'advapi32.dll');
		local Int is fUser: if({ hAdv != 0 }, { DynLib:sym(handle: hAdv, name: 'GetUserNameA') }, { 0 });
		Mem:storeI64(ptr: t, byteOffset: 64, val: fUser);
		return t;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsDirAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Int is makeWildcardUtf16(Int is pathCstr){
		if { pathCstr == 0 } then { return 0; }
		local Int is len: Mem:cstrLen(cstrAddr: pathCstr);
		local Int is pat: Mem:alloc(bytes: len + 4);
		if { pat == 0 } then { return 0; }
		if { len > 0 } then { Mem:copy(dst: pat, src: pathCstr, bytes: len); }
		local Int is last: if({ len > 0 }, { Mem:loadByte(ptr: pathCstr, byteOffset: len - 1) & 255 }, { 0 });
		local Int is pos: len;
		if { last != 47 && last != 92 } then {
			Mem:storeByte(ptr: pat, byteOffset: pos, val: 92);
			pos++;
		}
		Mem:storeByte(ptr: pat, byteOffset: pos, val: 42);
		Mem:storeByte(ptr: pat, byteOffset: pos + 1, val: 0);
		local Int is wPat: Win32Utf16:fromUtf8Cstr(utf8Cstr: pat);
		Mem:free(ptr: pat);
		return wPat;
	}

	local Function of Boolean is isDotEntry(Int is namePtr){
		local Int is b0: Mem:loadByte(ptr: namePtr, byteOffset: 0) & 255;
		local Int is b1: Mem:loadByte(ptr: namePtr, byteOffset: 1) & 255;
		if { b0 == 46 && b1 == 0 } then { return true; }
		local Int is b2: Mem:loadByte(ptr: namePtr, byteOffset: 2) & 255;
		return b0 == 46 && b1 == 46 && b2 == 0;
	}

	local Function of Int is fileTimeToUnixNs(Int is dataAddr, Int is ftOff){
		local Int is lo: Mem:loadU32(ptr: dataAddr, byteOffset: ftOff + WindowsDirLayout:OFF_FILETIME_DWLOWDATETIME);
		local Int is hi: Mem:loadU32(ptr: dataAddr, byteOffset: ftOff + WindowsDirLayout:OFF_FILETIME_DWHIGHDATETIME);
		local Int is ticks: (hi << 32) | lo;
		if { ticks <= WindowsDirAbi:FILETIME_UNIX_EPOCH_TICKS } then { return 0; }
		return (ticks - WindowsDirAbi:FILETIME_UNIX_EPOCH_TICKS) * 100;
	}

	# Dir handle layout (16 bytes + FIND_DATAW + 1024-byte UTF-8 name buffer):
	# [0] hFind (i64), [8] hasPending (i32), [16] WIN32_FIND_DATAW, [16 + SIZE_WIN32_FIND_DATAW] nameBuf (1024)
	replace Function of Int is dirOpen(Int is pathCstr){
		local Int is fFirst: fnAt(slot: 0);
		if { fFirst == 0 || pathCstr == 0 } then { return 0; }
		local Int is wPat: makeWildcardUtf16(pathCstr: pathCstr);
		if { wPat == 0 } then { return 0; }
		local Int is fdOff: 16;
		local Int is nameOff: fdOff + WindowsDirLayout:SIZE_WIN32_FIND_DATAW;
		local Int is state: Mem:alloc(bytes: nameOff + 1024);
		if { state == 0 } then {
			Mem:free(ptr: wPat);
			return 0;
		}
		Mem:set(dst: state, byteVal: 0, bytes: nameOff + 1024);
		local Int is hFind: DynLib:callPtr(fFirst, wPat as RawPtr, (state + fdOff) as RawPtr) as Int;
		Mem:free(ptr: wPat);
		if { hFind == 0 || hFind == -1 } then {
			Mem:free(ptr: state);
			return 0;
		}
		Mem:storeI64(ptr: state, byteOffset: 0, val: hFind);
		Mem:storeI32(ptr: state, byteOffset: 8, val: 1);
		return state;
	}

	replace Function of Int is dirNext(Int is handle){
		if { handle == 0 } then { return 0; }
		local Int is fNext: fnAt(slot: 1);
		local Int is hFind: Mem:loadI64(ptr: handle, byteOffset: 0);
		local Int is fdOff: 16;
		local Int is nameOff: fdOff + WindowsDirLayout:SIZE_WIN32_FIND_DATAW;
		local Int is wNamePtr: handle + fdOff + WindowsDirLayout:OFF_WIN32_FIND_DATAW_CFILENAME;
		local Int is outPtr: handle + nameOff;
		while { true } {
			local Boolean is ok: false;
			if { Mem:loadS32(ptr: handle, byteOffset: 8) != 0 } then {
				Mem:storeI32(ptr: handle, byteOffset: 8, val: 0);
				ok: true;
			} else if { fNext != 0 } then {
				ok: DynLib:callI32(fNext, hFind as RawPtr, (handle + fdOff) as RawPtr) != 0;
			}
			if { !ok } then { return 0; }
			local Int is n: Win32Utf16:toUtf8Buf(utf16Ptr: wNamePtr, dstAddr: outPtr, dstCap: 1024);
			if { n > 0 && !isDotEntry(namePtr: outPtr) } then {
				return outPtr;
			}
		}
		return 0;
	}

	replace Function is dirClose(Int is handle){
		if { handle == 0 } then { return; }
		local Int is fClose: fnAt(slot: 2);
		local Int is hFind: Mem:loadI64(ptr: handle, byteOffset: 0);
		if { fClose != 0 && hFind != 0 && hFind != -1 } then {
			DynLib:callI32(fClose, hFind as RawPtr);
		}
		Mem:free(ptr: handle);
	}

	replace Function of Int is lastErrorCstr(){
		return 0;
	}

	replace Function of Int is exePath(Int is bufAddr, Int is bufSize){
		if { bufAddr == 0 || bufSize <= 1 } then { return 0; }
		local Int is fMod: fnAt(slot: 6);
		if { fMod == 0 } then { return 0; }
		local Int is wBuf: Mem:alloc(bytes: 65536);
		if { wBuf == 0 } then { return 0; }
		local Int is wn: DynLib:callU32(fMod, 0 as RawPtr, wBuf as RawPtr, 32768) & 4294967295;
		local Int is n: 0;
		if { wn > 0 && wn < 32768 } then {
			n: Win32Utf16:toUtf8PathBuf(utf16Ptr: wBuf, dstAddr: bufAddr, dstCap: bufSize);
		}
		Mem:free(ptr: wBuf);
		return n;
	}

	replace Function of Int is exeDir(Int is bufAddr, Int is bufSize){
		local Int is n: exePath(bufAddr: bufAddr, bufSize: bufSize);
		if { n <= 0 } then { return 0; }
		local Int is i: n - 1;
		while { i >= 0 } {
			local Int is b: Mem:loadByte(ptr: bufAddr, byteOffset: i) & 255;
			if { b == 47 || b == 92 } then {
				Mem:storeByte(ptr: bufAddr, byteOffset: i, val: 0);
				return i;
			}
			i--;
		}
		return n;
	}

	replace Function of Int is fileSize(Int is pathCstr){
		local Int is fEx: fnAt(slot: 3);
		if { fEx == 0 || pathCstr == 0 } then { return -1; }
		local Int is wPath: Win32Utf16:fromUtf8Cstr(utf8Cstr: pathCstr);
		if { wPath == 0 } then { return -1; }
		local CStructBuf is data: (bytes: WindowsDirLayout:SIZE_WIN32_FILE_ATTRIBUTE_DATA);
		local Int is sz: -1;
		if { data:addr() != 0 &&
			DynLib:callI32(fEx, wPath as RawPtr, WindowsDirLayout:GetFileExInfoStandard, data:addr() as RawPtr) != 0 } then {
			local Int is hi: data:getU32(offset: WindowsDirLayout:OFF_WIN32_FILE_ATTRIBUTE_DATA_NFILESIZEHIGH);
			local Int is lo: data:getU32(offset: WindowsDirLayout:OFF_WIN32_FILE_ATTRIBUTE_DATA_NFILESIZELOW);
			sz: (hi << 32) | lo;
		}
		data:free();
		Mem:free(ptr: wPath);
		return sz;
	}

	replace Function of Boolean is makeDir(Int is pathCstr){
		local Int is fMk: fnAt(slot: 4);
		if { fMk == 0 || pathCstr == 0 } then { return false; }
		local Int is wPath: Win32Utf16:fromUtf8Cstr(utf8Cstr: pathCstr);
		if { wPath == 0 } then { return false; }
		local Boolean is ok: DynLib:callI32(fMk, wPath as RawPtr, 0 as RawPtr) != 0;
		Mem:free(ptr: wPath);
		return ok;
	}

	replace Function of Boolean is removeDir(Int is pathCstr){
		local Int is fRm: fnAt(slot: 5);
		if { fRm == 0 || pathCstr == 0 } then { return false; }
		local Int is wPath: Win32Utf16:fromUtf8Cstr(utf8Cstr: pathCstr);
		if { wPath == 0 } then { return false; }
		local Boolean is ok: DynLib:callI32(fRm, wPath as RawPtr) != 0;
		Mem:free(ptr: wPath);
		return ok;
	}

	replace Function of Boolean is fileStat(Int is pathCstr, Int is outBufAddr){
		if { outBufAddr == 0 } then { return false; }
		Mem:set(dst: outBufAddr, byteVal: 0, bytes: 64);
		local Int is fEx: fnAt(slot: 3);
		if { fEx == 0 || pathCstr == 0 } then { return false; }
		local Int is wPath: Win32Utf16:fromUtf8Cstr(utf8Cstr: pathCstr);
		if { wPath == 0 } then { return false; }
		local CStructBuf is data: (bytes: WindowsDirLayout:SIZE_WIN32_FILE_ATTRIBUTE_DATA);
		local Boolean is ok: false;
		if { data:addr() != 0 &&
			DynLib:callI32(fEx, wPath as RawPtr, WindowsDirLayout:GetFileExInfoStandard, data:addr() as RawPtr) != 0 } then {
			local Int is attrs: data:getU32(offset: WindowsDirLayout:OFF_WIN32_FILE_ATTRIBUTE_DATA_DWFILEATTRIBUTES);
			local Int is isDir: if({ (attrs & WindowsDirLayout:FILE_ATTRIBUTE_DIRECTORY) != 0 }, { 1 }, { 0 });
			local Int is hi: data:getU32(offset: WindowsDirLayout:OFF_WIN32_FILE_ATTRIBUTE_DATA_NFILESIZEHIGH);
			local Int is lo: data:getU32(offset: WindowsDirLayout:OFF_WIN32_FILE_ATTRIBUTE_DATA_NFILESIZELOW);
			Mem:storeI64(ptr: outBufAddr, byteOffset: 0, val: 1);
			Mem:storeI64(ptr: outBufAddr, byteOffset: 8, val: isDir);
			Mem:storeI64(ptr: outBufAddr, byteOffset: 16, val: (hi << 32) | lo);
			local Int is mtimeOff: WindowsDirLayout:OFF_WIN32_FILE_ATTRIBUTE_DATA_FTLASTWRITETIME;
			local Int is ctimeOff: WindowsDirLayout:OFF_WIN32_FILE_ATTRIBUTE_DATA_FTCREATIONTIME;
			Mem:storeI64(ptr: outBufAddr, byteOffset: 24, val: fileTimeToUnixNs(dataAddr: data:addr(), ftOff: mtimeOff));
			Mem:storeI64(ptr: outBufAddr, byteOffset: 32, val: fileTimeToUnixNs(dataAddr: data:addr(), ftOff: ctimeOff));
			ok: true;
		}
		data:free();
		Mem:free(ptr: wPath);
		return ok;
	}

	local Function of Int is writeAsciiFallback(Int is outBufAddr, Int is cap, String is text){
		if { outBufAddr == 0 || cap <= 0 } then { return 0; }
		local Int is n: text:length();
		if { n >= cap } then { n: cap - 1; }
		local Int is sPtr: CStructBuf:allocCStr(s: text);
		if { sPtr != 0 } then {
			if { n > 0 } then { Mem:copy(dst: outBufAddr, src: sPtr, bytes: n); }
			Mem:free(ptr: sPtr);
		} else {
			n: 0;
		}
		Mem:storeByte(ptr: outBufAddr, byteOffset: n, val: 0);
		return n;
	}

	replace Function of Int is uidName(Int is uid, Int is outBufAddr, Int is cap){
		if { outBufAddr == 0 || cap <= 0 } then { return 0; }
		Mem:storeByte(ptr: outBufAddr, byteOffset: 0, val: 0);
		local Int is fUser: fnAt(slot: 8);
		if { fUser != 0 } then {
			local CStructBuf is szBox: (bytes: 4);
			if { szBox:addr() != 0 } then {
				szBox:setI32(offset: 0, val: cap);
				local Int is ok: DynLib:callI32(fUser, outBufAddr as RawPtr, szBox:addr() as RawPtr);
				local Int is sz: szBox:getU32(offset: 0);
				szBox:free();
				if { ok != 0 && sz > 1 } then { return sz - 1; }
			}
		}
		return writeAsciiFallback(outBufAddr: outBufAddr, cap: cap, text: 'User');
	}

	replace Function of Int is gidName(Int is gid, Int is outBufAddr, Int is cap){
		if { outBufAddr == 0 || cap <= 0 } then { return 0; }
		return writeAsciiFallback(outBufAddr: outBufAddr, cap: cap, text: 'Users');
	}
}
