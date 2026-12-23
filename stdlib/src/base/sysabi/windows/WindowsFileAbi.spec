#! Package base:sysabi:windows
#! Pure-Spec Windows [FileAbi] calling `ucrtbase.dll` + `kernel32.dll` via `DynLib`
#! using UTF-16 (`*W`) APIs for full Unicode path support.

Class of FileAbi is WindowsFileAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', FileAbi],
		['base', 'sysabi', 'windows', [Win32Utf16, WindowsDirLayout]]
	];

	# Native table slots (8 bytes each, 14 slots = 112 bytes):
	# 0: _wfopen, 1: fread, 2: fwrite, 3: _fseeki64, 4: _ftelli64, 5: fflush, 6: fclose
	# 7: GetFileAttributesW, 8: DeleteFileW, 9: MoveFileExW, 10: GetTempPathW, 11: GetTempFileNameW
	# 12: GetLastError, 13: FormatMessageA
	held Int is fnTable: WindowsFileAbi():buildTable();

	Function of Int is buildTable(){
		local Int is hCrt: DynLib:open(path: 'ucrtbase.dll');
		local Int is hK32: DynLib:open(path: 'kernel32.dll');
		if { hCrt == 0 || hK32 == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 112);
		if { t == 0 } then { return 0; }
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: hCrt, name: '_wfopen'));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: hCrt, name: 'fread'));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: hCrt, name: 'fwrite'));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: hCrt, name: '_fseeki64'));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: hCrt, name: '_ftelli64'));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: hCrt, name: 'fflush'));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: hCrt, name: 'fclose'));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: hK32, name: WindowsDirLayout:SYM_GETFILEATTRIBUTESW));
		Mem:storeI64(ptr: t, byteOffset: 64, val: DynLib:sym(handle: hK32, name: WindowsDirLayout:SYM_DELETEFILEW));
		Mem:storeI64(ptr: t, byteOffset: 72, val: DynLib:sym(handle: hK32, name: WindowsDirLayout:SYM_MOVEFILEEXW));
		Mem:storeI64(ptr: t, byteOffset: 80, val: DynLib:sym(handle: hK32, name: WindowsDirLayout:SYM_GETTEMPPATHW));
		Mem:storeI64(ptr: t, byteOffset: 88, val: DynLib:sym(handle: hK32, name: WindowsDirLayout:SYM_GETTEMPFILENAMEW));
		Mem:storeI64(ptr: t, byteOffset: 96, val: DynLib:sym(handle: hK32, name: WindowsDirLayout:SYM_GETLASTERROR));
		Mem:storeI64(ptr: t, byteOffset: 104, val: DynLib:sym(handle: hK32, name: WindowsDirLayout:SYM_FORMATMESSAGEA));
		return t;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsFileAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Int is openWide(Int is pathCstr, Int is modeCstr){
		local Int is fOpen: fnAt(slot: 0);
		if { fOpen == 0 || pathCstr == 0 || modeCstr == 0 } then { return 0; }
		local Int is wPath: Win32Utf16:fromUtf8Cstr(utf8Cstr: pathCstr);
		local Int is wMode: Win32Utf16:fromUtf8Cstr(utf8Cstr: modeCstr);
		local Int is fp: 0;
		if { wPath != 0 && wMode != 0 } then {
			fp: DynLib:callPtr(fOpen, wPath as RawPtr, wMode as RawPtr) as Int;
		}
		if { wPath != 0 } then { Mem:free(ptr: wPath); }
		if { wMode != 0 } then { Mem:free(ptr: wMode); }
		return fp;
	}

	replace Function of Int is fileRead(Int is pathCstr, Int is outLenAddr){
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: 0); }
		local Int is mPtr: CStructBuf:allocCStr(s: 'rb');
		local Int is fp: openWide(pathCstr: pathCstr, modeCstr: mPtr);
		if { mPtr != 0 } then { Mem:free(ptr: mPtr); }
		if { fp == 0 } then { return -1; }
		local Int is fSeek: fnAt(slot: 3);
		local Int is fTell: fnAt(slot: 4);
		local Int is fRead: fnAt(slot: 1);
		local Int is fClose: fnAt(slot: 6);
		DynLib:callI32(fSeek, fp as RawPtr, 0, 2);
		local Int is sz: DynLib:callI64(fTell, fp as RawPtr);
		if { sz < 0 } then {
			DynLib:callI32(fClose, fp as RawPtr);
			return -1;
		}
		DynLib:callI32(fSeek, fp as RawPtr, 0, 0);
		local Int is allocSz: if({ sz > 0 }, { sz + 1 }, { 1 });
		local Int is buf: Mem:alloc(bytes: allocSz);
		if { buf == 0 } then {
			DynLib:callI32(fClose, fp as RawPtr);
			return -2;
		}
		local Int is got: if({ sz > 0 }, { DynLib:callI64(fRead, buf as RawPtr, 1, sz, fp as RawPtr) }, { 0 });
		DynLib:callI32(fClose, fp as RawPtr);
		if { got < 0 } then { got: 0; }
		Mem:storeByte(ptr: buf, byteOffset: got, val: 0);
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: got); }
		return buf;
	}

	replace Function of Int is fileWrite(Int is pathCstr, Int is dataAddr, Int is len, Int is append){
		local String is mode: if({ append != 0 }, { 'ab' }, { 'wb' });
		local Int is mPtr: CStructBuf:allocCStr(s: mode);
		local Int is fp: openWide(pathCstr: pathCstr, modeCstr: mPtr);
		if { mPtr != 0 } then { Mem:free(ptr: mPtr); }
		if { fp == 0 } then { return -1; }
		local Int is fWrite: fnAt(slot: 2);
		local Int is fFlush: fnAt(slot: 5);
		local Int is fClose: fnAt(slot: 6);
		local Int is wrote: 0;
		if { dataAddr != 0 && len > 0 } then {
			wrote: DynLib:callI64(fWrite, dataAddr as RawPtr, 1, len, fp as RawPtr);
		}
		DynLib:callI32(fFlush, fp as RawPtr);
		DynLib:callI32(fClose, fp as RawPtr);
		if { len > 0 && wrote != len } then { return -1; }
		return wrote;
	}

	replace Function of Boolean is fileExists(Int is pathCstr){
		local Int is fAttr: fnAt(slot: 7);
		if { fAttr == 0 || pathCstr == 0 } then { return false; }
		local Int is wPath: Win32Utf16:fromUtf8Cstr(utf8Cstr: pathCstr);
		if { wPath == 0 } then { return false; }
		local Int is attrs: DynLib:callU32(fAttr, wPath as RawPtr) & 4294967295;
		Mem:free(ptr: wPath);
		return attrs != WindowsDirLayout:INVALID_FILE_ATTRIBUTES;
	}

	replace Function of Boolean is fileRemove(Int is pathCstr){
		local Int is fDel: fnAt(slot: 8);
		if { fDel == 0 || pathCstr == 0 } then { return false; }
		local Int is wPath: Win32Utf16:fromUtf8Cstr(utf8Cstr: pathCstr);
		if { wPath == 0 } then { return false; }
		local Boolean is ok: DynLib:callI32(fDel, wPath as RawPtr) != 0;
		Mem:free(ptr: wPath);
		return ok;
	}

	replace Function of Boolean is fileRename(Int is srcCstr, Int is dstCstr){
		local Int is fMove: fnAt(slot: 9);
		if { fMove == 0 || srcCstr == 0 || dstCstr == 0 } then { return false; }
		local Int is wSrc: Win32Utf16:fromUtf8Cstr(utf8Cstr: srcCstr);
		local Int is wDst: Win32Utf16:fromUtf8Cstr(utf8Cstr: dstCstr);
		local Boolean is ok: false;
		if { wSrc != 0 && wDst != 0 } then {
			# MOVEFILE_REPLACE_EXISTING (0x1) | MOVEFILE_COPY_ALLOWED (0x2)
			ok: DynLib:callI32(fMove, wSrc as RawPtr, wDst as RawPtr, 3) != 0;
		}
		if { wSrc != 0 } then { Mem:free(ptr: wSrc); }
		if { wDst != 0 } then { Mem:free(ptr: wDst); }
		return ok;
	}

	local Function of Int is copyExtIntoWide(Int is tplCstr, Int is wOut){
		if { tplCstr == 0 || wOut == 0 } then { return 0; }
		local Int is tLen: Mem:cstrLen(cstrAddr: tplCstr);
		local Int is dot: -1;
		local Int is i: tLen - 1;
		while { i >= 0 && dot < 0 } {
			local Int is b: Mem:loadByte(ptr: tplCstr, byteOffset: i) & 255;
			if { b == 47 || b == 92 } then { i: -1; }
			else if { b == 46 } then { dot: i; }
			else { i--; }
		}
		if { dot < 0 } then { return 0; }
		local Int is extLen: tLen - dot;
		if { extLen <= 1 || extLen >= 32 } then { return 0; }
		local Int is wLen: 0;
		while { (Mem:loadByte(ptr: wOut, byteOffset: wLen) & 255) != 0 ||
			(Mem:loadByte(ptr: wOut, byteOffset: wLen + 1) & 255) != 0 } {
			wLen: wLen + 2;
		}
		local Int is wDot: wLen;
		local Int is j: wLen - 2;
		while { j >= 0 } {
			local Int is c: (Mem:loadByte(ptr: wOut, byteOffset: j) & 255) |
				((Mem:loadByte(ptr: wOut, byteOffset: j + 1) & 255) << 8);
			if { c == 47 || c == 92 } then { j: -1; }
			else if { c == 46 } then { wDot: j; j: -1; }
			else { j: j - 2; }
		}
		local Int is k: 0;
		while { k < extLen && (wDot + k * 2 + 2) < 520 } {
			Mem:storeByte(ptr: wOut, byteOffset: wDot + k * 2, val: Mem:loadByte(ptr: tplCstr, byteOffset: dot + k));
			Mem:storeByte(ptr: wOut, byteOffset: wDot + k * 2 + 1, val: 0);
			k++;
		}
		Mem:storeByte(ptr: wOut, byteOffset: wDot + k * 2, val: 0);
		Mem:storeByte(ptr: wOut, byteOffset: wDot + k * 2 + 1, val: 0);
		return 1;
	}

	local Function of Boolean is isTmpPrefix(Int is cstr, Int is len){
		if { len < 4 } then { return false; }
		local Int is b0: Mem:loadByte(ptr: cstr, byteOffset: 0) & 255;
		local Int is b1: Mem:loadByte(ptr: cstr, byteOffset: 1) & 255;
		local Int is b2: Mem:loadByte(ptr: cstr, byteOffset: 2) & 255;
		local Int is b3: Mem:loadByte(ptr: cstr, byteOffset: 3) & 255;
		if { (b0 != 47 && b0 != 92) || b1 != 116 || b2 != 109 || b3 != 112 } then { return false; }
		if { len == 4 } then { return true; }
		local Int is b4: Mem:loadByte(ptr: cstr, byteOffset: 4) & 255;
		return b4 == 47 || b4 == 92;
	}

	local Function of Boolean is resolveTempDirWide(Int is tplCstr, Int is fTempDir, Int is wDir){
		local Int is tLen: if({ tplCstr != 0 }, { Mem:cstrLen(cstrAddr: tplCstr) }, { 0 });
		local Int is lastSep: -1;
		local Int is i: tLen - 1;
		while { i >= 0 && lastSep < 0 } {
			local Int is b: Mem:loadByte(ptr: tplCstr, byteOffset: i) & 255;
			if { b == 47 || b == 92 } then { lastSep: i; } else { i--; }
		}
		if { lastSep > 0 && !isTmpPrefix(cstr: tplCstr, len: tLen) } then {
			local Int is dBuf: Mem:alloc(bytes: lastSep + 1);
			if { dBuf == 0 } then { return false; }
			Mem:copy(dst: dBuf, src: tplCstr, bytes: lastSep);
			Mem:storeByte(ptr: dBuf, byteOffset: lastSep, val: 0);
			local Int is wCustom: Win32Utf16:fromUtf8Cstr(utf8Cstr: dBuf);
			Mem:free(ptr: dBuf);
			if { wCustom == 0 } then { return false; }
			local Int is wLen: 0;
			while { wLen < 518 && ((Mem:loadByte(ptr: wCustom, byteOffset: wLen) & 255) != 0 ||
				(Mem:loadByte(ptr: wCustom, byteOffset: wLen + 1) & 255) != 0) } {
				wLen: wLen + 2;
			}
			Mem:copy(dst: wDir, src: wCustom, bytes: wLen + 2);
			Mem:free(ptr: wCustom);
			return true;
		}
		local Int is dn: DynLib:callU32(fTempDir, 260, wDir as RawPtr) & 4294967295;
		return dn > 0 && dn < 260;
	}

	replace Function of Int is fileTemp(Int is tplCstr){
		local Int is fTempDir: fnAt(slot: 10);
		local Int is fTempName: fnAt(slot: 11);
		local Int is fMove: fnAt(slot: 9);
		if { fTempDir == 0 || fTempName == 0 } then { return 0; }
		local Int is wDir: Mem:alloc(bytes: 520);
		local Int is wOrig: Mem:alloc(bytes: 520);
		local Int is wFinal: Mem:alloc(bytes: 520);
		local Int is pfx: Mem:alloc(bytes: 16);
		local Int is result: 0;
		if { wDir != 0 && wOrig != 0 && wFinal != 0 && pfx != 0 } then {
			# UTF-16 "spc\0"
			Mem:set(dst: pfx, byteVal: 0, bytes: 16);
			Mem:storeByte(ptr: pfx, byteOffset: 0, val: 115);
			Mem:storeByte(ptr: pfx, byteOffset: 2, val: 112);
			Mem:storeByte(ptr: pfx, byteOffset: 4, val: 99);
			if { resolveTempDirWide(tplCstr: tplCstr, fTempDir: fTempDir, wDir: wDir) &&
				(DynLib:callU32(fTempName, wDir as RawPtr, pfx as RawPtr, 0, wOrig as RawPtr) & 4294967295) != 0 } then {
				Mem:copy(dst: wFinal, src: wOrig, bytes: 520);
				if { copyExtIntoWide(tplCstr: tplCstr, wOut: wFinal) != 0 && fMove != 0 &&
					DynLib:callI32(fMove, wOrig as RawPtr, wFinal as RawPtr, 3) != 0 } then {
					result: Win32Utf16:toUtf8Alloc(utf16Ptr: wFinal);
				} else {
					result: Win32Utf16:toUtf8Alloc(utf16Ptr: wOrig);
				}
			}
		}
		if { wDir != 0 } then { Mem:free(ptr: wDir); }
		if { wOrig != 0 } then { Mem:free(ptr: wOrig); }
		if { wFinal != 0 } then { Mem:free(ptr: wFinal); }
		if { pfx != 0 } then { Mem:free(ptr: pfx); }
		return result;
	}

	replace Function of Int is lastErrorCstr(){
		return 0;
	}

	replace Function of Int is rawOpen(Int is pathCstr, Int is modeCstr){
		return openWide(pathCstr: pathCstr, modeCstr: modeCstr);
	}

	replace Function of Int is rawReadChunk(Int is handle, Int is dstAddr, Int is maxBytes){
		local Int is fRead: fnAt(slot: 1);
		if { fRead == 0 || handle == 0 || dstAddr == 0 || maxBytes <= 0 } then { return -1; }
		return DynLib:callI64(fRead, dstAddr as RawPtr, 1, maxBytes, handle as RawPtr);
	}

	replace Function of Int is rawWriteChunk(Int is handle, Int is srcAddr, Int is len){
		local Int is fWrite: fnAt(slot: 2);
		if { fWrite == 0 || handle == 0 || srcAddr == 0 || len < 0 } then { return -1; }
		if { len == 0 } then { return 0; }
		return DynLib:callI64(fWrite, srcAddr as RawPtr, 1, len, handle as RawPtr);
	}

	replace Function of Int is rawSeek(Int is handle, Int is offset, Int is whence){
		local Int is fSeek: fnAt(slot: 3);
		if { fSeek == 0 || handle == 0 } then { return -1; }
		return DynLib:callI32(fSeek, handle as RawPtr, offset, whence & 4294967295);
	}

	replace Function of Int is rawTell(Int is handle){
		local Int is fTell: fnAt(slot: 4);
		if { fTell == 0 || handle == 0 } then { return -1; }
		return DynLib:callI64(fTell, handle as RawPtr);
	}

	replace Function of Int is rawFlush(Int is handle){
		local Int is fFlush: fnAt(slot: 5);
		if { fFlush == 0 || handle == 0 } then { return -1; }
		return DynLib:callI32(fFlush, handle as RawPtr);
	}

	replace Function of Int is rawClose(Int is handle){
		local Int is fClose: fnAt(slot: 6);
		if { fClose == 0 || handle == 0 } then { return -1; }
		return DynLib:callI32(fClose, handle as RawPtr);
	}
}
