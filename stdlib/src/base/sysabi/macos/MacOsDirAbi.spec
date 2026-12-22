#! Package base:sysabi:macos
#! Pure-Spec macOS implementation of [DirAbi] via `libSystem.B.dylib` (`opendir`, `readdir`, `stat`, `_NSGetExecutablePath`, `getpwuid_r`, `getgrgid_r`).

Class of DirAbi is MacOsDirAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', DirAbi],
		['base', 'sysabi', 'macos', MacOsDirLayout]
	];

	SpinLock is initLock: ();
	Int is fnOpendir: 0;
	Int is fnReaddir: 0;
	Int is fnClosedir: 0;
	Int is fnStat: 0;
	Int is fnMkdir: 0;
	Int is fnRmdir: 0;
	Int is fnGetpwuidR: 0;
	Int is fnGetgrgidR: 0;
	Int is fnNsGetExePath: 0;
	Int is fnRealpath: 0;
	Int is fnErrorPtr: 0;
	Int is fnStrerror: 0;
	Boolean is loaded: false;

	local Function of Int is resolveInode64Sym(Int is lib, String is name){
		local Int is p: DynLib:sym(handle: lib, name: "{{name}}\$INODE64");
		if { p != 0 } then { return p; }
		return DynLib:sym(handle: lib, name: name);
	}

	local Function is ensureLoaded(){
		if { loaded } then { return; }
		initLock:lock();
		if { !loaded } then {
			local Int is lib: DynLib:open(path: '/usr/lib/libSystem.B.dylib');
			if { lib != 0 } then {
				fnOpendir: resolveInode64Sym(lib: lib, name: MacOsDirLayout:SYM_OPENDIR);
				fnReaddir: resolveInode64Sym(lib: lib, name: MacOsDirLayout:SYM_READDIR);
				fnClosedir: DynLib:sym(handle: lib, name: MacOsDirLayout:SYM_CLOSEDIR);
				fnStat: resolveInode64Sym(lib: lib, name: MacOsDirLayout:SYM_STAT);
				fnMkdir: DynLib:sym(handle: lib, name: MacOsDirLayout:SYM_MKDIR);
				fnRmdir: DynLib:sym(handle: lib, name: MacOsDirLayout:SYM_RMDIR);
				fnGetpwuidR: DynLib:sym(handle: lib, name: MacOsDirLayout:SYM_GETPWUID_R);
				fnGetgrgidR: DynLib:sym(handle: lib, name: MacOsDirLayout:SYM_GETGRGID_R);
				fnNsGetExePath: DynLib:sym(handle: lib, name: MacOsDirLayout:SYM__NSGETEXECUTABLEPATH);
				fnRealpath: DynLib:sym(handle: lib, name: MacOsDirLayout:SYM_REALPATH);
				fnErrorPtr: DynLib:sym(handle: lib, name: '__error');
				fnStrerror: DynLib:sym(handle: lib, name: MacOsDirLayout:SYM_STRERROR);
			}
			loaded: true;
		}
		initLock:unlock();
	}

	local Function of Int is loadU16LE(Int is ptr, Int is byteOffset){
		local Int is lo: Mem:loadByte(ptr: ptr, byteOffset: byteOffset);
		local Int is hi: Mem:loadByte(ptr: ptr, byteOffset: byteOffset + 1);
		return lo | (hi << 8);
	}

	local Function of Boolean is isDotOrDotDot(Int is namePtr){
		local Int is b0: Mem:loadByte(ptr: namePtr, byteOffset: 0);
		if { b0 != 46 } then { return false; }
		local Int is b1: Mem:loadByte(ptr: namePtr, byteOffset: 1);
		if { b1 == 0 } then { return true; }
		return b1 == 46 && Mem:loadByte(ptr: namePtr, byteOffset: 2) == 0;
	}

	replace Function of Int is dirOpen(Int is pathCstr){
		ensureLoaded();
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 || fnOpendir == 0 } then { return 0; }
		return DynLib:callPtr(fnOpendir, pathCstr as RawPtr) as Int;
	}

	replace Function of Int is dirNext(Int is handle){
		ensureLoaded();
		if { handle == 0 || fnReaddir == 0 } then { return 0; }
		local Int is ent: DynLib:callPtr(fnReaddir, handle as RawPtr) as Int;
		while { ent != 0 } {
			local Int is namePtr: ent + MacOsDirLayout:OFF_DIRENT_D_NAME;
			if { !isDotOrDotDot(namePtr: namePtr) } then {
				return namePtr;
			}
			ent: DynLib:callPtr(fnReaddir, handle as RawPtr) as Int;
		}
		return 0;
	}

	replace Function is dirClose(Int is handle){
		ensureLoaded();
		if { handle == 0 || fnClosedir == 0 } then { return; }
		DynLib:callI32(fnClosedir, handle as RawPtr);
	}

	replace Function of Int is lastErrorCstr(){
		ensureLoaded();
		if { fnErrorPtr == 0 || fnStrerror == 0 } then { return 0; }
		local Int is ep: DynLib:callPtr(fnErrorPtr) as Int;
		if { ep == 0 } then { return 0; }
		local Int is err: Mem:loadS32(ptr: ep, byteOffset: 0);
		return DynLib:callPtr(fnStrerror, err) as Int;
	}

	local Function of Int is resolveExePathInto(Int is bufAddr, Int is bufSize){
		ensureLoaded();
		if { bufAddr == 0 || bufSize <= 1 || fnNsGetExePath == 0 } then { return 0; }
		local Int is rawCap: 4096;
		local Int is rawBuf: Mem:alloc(bytes: rawCap + 8);
		if { rawBuf == 0 } then { return 0; }
		local Int is szPtr: rawBuf + rawCap;
		Mem:storeI32(ptr: szPtr, byteOffset: 0, val: rawCap);
		local Int is rc: DynLib:callI32(fnNsGetExePath, rawBuf as RawPtr, szPtr as RawPtr);
		if { rc != 0 } then {
			Mem:free(ptr: rawBuf);
			return 0;
		}
		local Int is srcPtr: rawBuf;
		local Int is resolvedBuf: 0;
		if { fnRealpath != 0 } then {
			resolvedBuf: Mem:alloc(bytes: 4096);
			if { resolvedBuf != 0 } then {
				local Int is rp: DynLib:callPtr(fnRealpath, rawBuf as RawPtr, resolvedBuf as RawPtr) as Int;
				if { rp != 0 } then {
					srcPtr: resolvedBuf;
				}
			}
		}
		local Int is slen: Mem:cstrLen(cstrAddr: srcPtr);
		local Int is copyLen: if({ slen >= bufSize }, { bufSize - 1 }, { slen });
		if { copyLen > 0 } then {
			Mem:copy(dst: bufAddr, src: srcPtr, bytes: copyLen);
		}
		Mem:storeByte(ptr: bufAddr, byteOffset: copyLen, val: 0);
		if { resolvedBuf != 0 } then { Mem:free(ptr: resolvedBuf); }
		Mem:free(ptr: rawBuf);
		return copyLen;
	}

	replace Function of Int is exePath(Int is bufAddr, Int is bufSize){
		return resolveExePathInto(bufAddr: bufAddr, bufSize: bufSize);
	}

	replace Function of Int is exeDir(Int is bufAddr, Int is bufSize){
		if { bufAddr == 0 || bufSize <= 1 } then { return 0; }
		local Int is len: resolveExePathInto(bufAddr: bufAddr, bufSize: bufSize);
		if { len <= 0 } then {
			Mem:storeByte(ptr: bufAddr, byteOffset: 0, val: 46);
			Mem:storeByte(ptr: bufAddr, byteOffset: 1, val: 0);
			return 1;
		}
		local Int is slash: -1;
		local Int is i: len - 1;
		while { i >= 0 && slash < 0 } {
			if { Mem:loadByte(ptr: bufAddr, byteOffset: i) == 47 } then {
				slash: i;
			}
			i: i - 1;
		}
		if { slash < 0 } then {
			Mem:storeByte(ptr: bufAddr, byteOffset: 0, val: 46);
			Mem:storeByte(ptr: bufAddr, byteOffset: 1, val: 0);
			return 1;
		}
		if { slash == 0 } then {
			Mem:storeByte(ptr: bufAddr, byteOffset: 1, val: 0);
			return 1;
		}
		Mem:storeByte(ptr: bufAddr, byteOffset: slash, val: 0);
		return slash;
	}

	replace Function of Int is fileSize(Int is pathCstr){
		ensureLoaded();
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 || fnStat == 0 } then { return -1; }
		local Int is stBuf: Mem:alloc(bytes: MacOsDirLayout:SIZE_STAT);
		if { stBuf == 0 } then { return -1; }
		local Int is rc: DynLib:callI32(fnStat, pathCstr as RawPtr, stBuf as RawPtr);
		local Int is sz: -1;
		if { rc == 0 } then {
			sz: Mem:loadI64(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_SIZE);
		}
		Mem:free(ptr: stBuf);
		return sz;
	}

	replace Function of Boolean is makeDir(Int is pathCstr){
		ensureLoaded();
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 || fnMkdir == 0 } then { return false; }
		return DynLib:callI32(fnMkdir, pathCstr as RawPtr, 493) == 0;
	}

	replace Function of Boolean is removeDir(Int is pathCstr){
		ensureLoaded();
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 || fnRmdir == 0 } then { return false; }
		return DynLib:callI32(fnRmdir, pathCstr as RawPtr) == 0;
	}

	replace Function of Boolean is fileStat(Int is pathCstr, Int is outBufAddr){
		ensureLoaded();
		if { outBufAddr == 0 } then { return false; }
		Mem:set(dst: outBufAddr, byteVal: 0, bytes: 64);
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 || fnStat == 0 } then { return false; }
		local Int is stBuf: Mem:alloc(bytes: MacOsDirLayout:SIZE_STAT);
		if { stBuf == 0 } then { return false; }
		local Int is rc: DynLib:callI32(fnStat, pathCstr as RawPtr, stBuf as RawPtr);
		if { rc != 0 } then {
			Mem:free(ptr: stBuf);
			return false;
		}
		local Int is mode: loadU16LE(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_MODE);
		local Int is isDir: if({ (mode & MacOsDirLayout:S_IFMT) == MacOsDirLayout:S_IFDIR }, { 1 }, { 0 });
		local Int is sz: Mem:loadI64(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_SIZE);
		local Int is mSec: Mem:loadI64(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_MTIMESPEC_TV_SEC);
		local Int is mNsec: Mem:loadI64(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_MTIMESPEC_TV_NSEC);
		local Int is bSec: Mem:loadI64(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_BIRTHTIMESPEC_TV_SEC);
		local Int is bNsec: Mem:loadI64(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_BIRTHTIMESPEC_TV_NSEC);
		local Int is uid: Mem:loadI32(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_UID);
		local Int is gid: Mem:loadI32(ptr: stBuf, byteOffset: MacOsDirLayout:OFF_STAT_ST_GID);
		Mem:free(ptr: stBuf);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 0, val: 1);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 8, val: isDir);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 16, val: sz);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 24, val: mSec * 1000000000 + mNsec);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 32, val: bSec * 1000000000 + bNsec);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 40, val: uid);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 48, val: gid);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 56, val: mode);
		return true;
	}

	local Function of Int is copyNameOut(Int is namePtr, Int is outBufAddr, Int is cap){
		if { namePtr == 0 || outBufAddr == 0 || cap <= 0 } then { return 0; }
		local Int is n: Mem:cstrLen(cstrAddr: namePtr);
		if { n >= cap } then { n: cap - 1; }
		if { n > 0 } then {
			Mem:copy(dst: outBufAddr, src: namePtr, bytes: n);
		}
		Mem:storeByte(ptr: outBufAddr, byteOffset: n, val: 0);
		return n;
	}

	replace Function of Int is uidName(Int is uid, Int is outBufAddr, Int is cap){
		ensureLoaded();
		if { outBufAddr == 0 || cap <= 0 } then { return 0; }
		Mem:storeByte(ptr: outBufAddr, byteOffset: 0, val: 0);
		if { fnGetpwuidR == 0 } then { return 0; }
		local Int is pwdOff: 0;
		local Int is resOff: MacOsDirLayout:SIZE_PASSWD;
		local Int is strOff: resOff + 8;
		local Int is scratch: Mem:alloc(bytes: strOff + 1024);
		if { scratch == 0 } then { return 0; }
		Mem:storeI64(ptr: scratch, byteOffset: resOff, val: 0);
		local Int is rc: DynLib:callI32(
			fnGetpwuidR, uid, (scratch + pwdOff) as RawPtr, (scratch + strOff) as RawPtr, 1024, (scratch + resOff) as RawPtr
		);
		local Int is n: 0;
		if { rc == 0 } then {
			local Int is resPtr: Mem:loadI64(ptr: scratch, byteOffset: resOff);
			if { resPtr != 0 } then {
				local Int is namePtr: Mem:loadI64(ptr: resPtr, byteOffset: MacOsDirLayout:OFF_PASSWD_PW_NAME);
				n: copyNameOut(namePtr: namePtr, outBufAddr: outBufAddr, cap: cap);
			}
		}
		Mem:free(ptr: scratch);
		return n;
	}

	replace Function of Int is gidName(Int is gid, Int is outBufAddr, Int is cap){
		ensureLoaded();
		if { outBufAddr == 0 || cap <= 0 } then { return 0; }
		Mem:storeByte(ptr: outBufAddr, byteOffset: 0, val: 0);
		if { fnGetgrgidR == 0 } then { return 0; }
		local Int is grpOff: 0;
		local Int is resOff: MacOsDirLayout:SIZE_GROUP;
		local Int is strOff: resOff + 8;
		local Int is scratch: Mem:alloc(bytes: strOff + 1024);
		if { scratch == 0 } then { return 0; }
		Mem:storeI64(ptr: scratch, byteOffset: resOff, val: 0);
		local Int is rc: DynLib:callI32(
			fnGetgrgidR, gid, (scratch + grpOff) as RawPtr, (scratch + strOff) as RawPtr, 1024, (scratch + resOff) as RawPtr
		);
		local Int is n: 0;
		if { rc == 0 } then {
			local Int is resPtr: Mem:loadI64(ptr: scratch, byteOffset: resOff);
			if { resPtr != 0 } then {
				local Int is namePtr: Mem:loadI64(ptr: resPtr, byteOffset: MacOsDirLayout:OFF_GROUP_GR_NAME);
				n: copyNameOut(namePtr: namePtr, outBufAddr: outBufAddr, cap: cap);
			}
		}
		Mem:free(ptr: scratch);
		return n;
	}
}
