#! Package base:sysabi:linux
#! Pure-Spec Linux implementation of [DirAbi] via `libc.so.6` (`opendir`, `readdir`, `stat`, `readlink`, `getpwuid_r`, `getgrgid_r`).

Class of DirAbi is LinuxDirAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', DirAbi],
		['base', 'sysabi', 'linux', [LinuxDirLayout, LinuxLibc]]
	];

	SpinLock is initLock: ();
	Int is fnOpendir: 0;
	Int is fnReaddir: 0;
	Int is fnClosedir: 0;
	Int is fnStat: 0;
	Int is fnStatx: 0;
	Int is fnMkdir: 0;
	Int is fnRmdir: 0;
	Int is fnGetpwuidR: 0;
	Int is fnGetgrgidR: 0;
	Int is fnReadlink: 0;
	Int is fnRealpath: 0;
	Boolean is loaded: false;

	local Function is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			fnOpendir: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_OPENDIR);
			fnReaddir: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_READDIR);
			fnClosedir: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_CLOSEDIR);
			fnStat: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_STAT);
			fnStatx: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_STATX);
			fnMkdir: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_MKDIR);
			fnRmdir: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_RMDIR);
			fnGetpwuidR: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_GETPWUID_R);
			fnGetgrgidR: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_GETGRGID_R);
			fnReadlink: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_READLINK);
			fnRealpath: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_REALPATH);
			loaded: true;
		}
		initLock:unlock();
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
			local Int is namePtr: ent + LinuxDirLayout:OFF_DIRENT_D_NAME;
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
		return LinuxLibc:shared:lastErrnoCstr();
	}

	local Function of Int is resolveExePathInto(Int is bufAddr, Int is bufSize){
		ensureLoaded();
		if { bufAddr == 0 || bufSize <= 1 || fnReadlink == 0 } then { return 0; }
		local Int is procSelf: LinuxLibc:shared:cstrOf(s: '/proc/self/exe');
		local Int is n: DynLib:callI64(fnReadlink, procSelf as RawPtr, bufAddr as RawPtr, bufSize - 1);
		if { n <= 0 } then { return 0; }
		if { n >= bufSize } then { n: bufSize - 1; }
		Mem:storeByte(ptr: bufAddr, byteOffset: n, val: 0);
		return n;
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
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return -1; }
		if { fnStatx != 0 } then {
			local Int is sxBuf: Mem:alloc(bytes: LinuxDirLayout:SIZE_STATX);
			if { sxBuf != 0 } then {
				local Int is mask: LinuxDirLayout:STATX_BASIC_STATS;
				local Int is sxRc: DynLib:callI32(fnStatx, LinuxDirLayout:AT_FDCWD, pathCstr as RawPtr, 0, mask, sxBuf as RawPtr);
				if { sxRc == 0 } then {
					local Int is sxSz: Mem:loadI64(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_SIZE);
					Mem:free(ptr: sxBuf);
					return sxSz;
				}
				Mem:free(ptr: sxBuf);
			}
		}
		if { fnStat == 0 } then { return -1; }
		local Int is stBuf: Mem:alloc(bytes: LinuxDirLayout:SIZE_STAT);
		if { stBuf == 0 } then { return -1; }
		local Int is rc: DynLib:callI32(fnStat, pathCstr as RawPtr, stBuf as RawPtr);
		local Int is sz: -1;
		if { rc == 0 } then {
			sz: Mem:loadI64(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_SIZE);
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
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return false; }
		if { fnStatx != 0 } then {
			local Int is sxBuf: Mem:alloc(bytes: LinuxDirLayout:SIZE_STATX);
			if { sxBuf != 0 } then {
				local Int is reqMask: LinuxDirLayout:STATX_BASIC_STATS | LinuxDirLayout:STATX_BTIME;
				local Int is sxRc: DynLib:callI32(fnStatx, LinuxDirLayout:AT_FDCWD, pathCstr as RawPtr, 0, reqMask, sxBuf as RawPtr);
				if { sxRc == 0 } then {
					local Int is stxMask: Mem:loadU32(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_MASK);
					local Int is sxMode: Mem:loadU32(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_MODE) & 65535;
					local Int is sxIsDir: if({ (sxMode & LinuxDirLayout:S_IFMT) == LinuxDirLayout:S_IFDIR }, { 1 }, { 0 });
					local Int is sxSz: Mem:loadI64(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_SIZE);
					local Int is sxMSec: Mem:loadI64(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_MTIME_TV_SEC);
					local Int is sxMNsec: Mem:loadU32(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_MTIME_TV_NSEC);
					local Int is sxCSec: Mem:loadI64(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_CTIME_TV_SEC);
					local Int is sxCNsec: Mem:loadU32(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_CTIME_TV_NSEC);
					if { (stxMask & LinuxDirLayout:STATX_BTIME) != 0 } then {
						sxCSec: Mem:loadI64(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_BTIME_TV_SEC);
						sxCNsec: Mem:loadU32(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_BTIME_TV_NSEC);
					}
					local Int is sxUid: Mem:loadU32(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_UID);
					local Int is sxGid: Mem:loadU32(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_GID);
					Mem:free(ptr: sxBuf);
					Mem:storeI64(ptr: outBufAddr, byteOffset: 0, val: 1);
					Mem:storeI64(ptr: outBufAddr, byteOffset: 8, val: sxIsDir);
					Mem:storeI64(ptr: outBufAddr, byteOffset: 16, val: sxSz);
					Mem:storeI64(ptr: outBufAddr, byteOffset: 24, val: sxMSec * 1000000000 + sxMNsec);
					Mem:storeI64(ptr: outBufAddr, byteOffset: 32, val: sxCSec * 1000000000 + sxCNsec);
					Mem:storeI64(ptr: outBufAddr, byteOffset: 40, val: sxUid);
					Mem:storeI64(ptr: outBufAddr, byteOffset: 48, val: sxGid);
					Mem:storeI64(ptr: outBufAddr, byteOffset: 56, val: sxMode);
					return true;
				}
				Mem:free(ptr: sxBuf);
			}
		}
		if { fnStat == 0 } then { return false; }
		local Int is stBuf: Mem:alloc(bytes: LinuxDirLayout:SIZE_STAT);
		if { stBuf == 0 } then { return false; }
		local Int is rc: DynLib:callI32(fnStat, pathCstr as RawPtr, stBuf as RawPtr);
		if { rc != 0 } then {
			Mem:free(ptr: stBuf);
			return false;
		}
		local Int is mode: Mem:loadU32(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_MODE);
		local Int is isDir: if({ (mode & LinuxDirLayout:S_IFMT) == LinuxDirLayout:S_IFDIR }, { 1 }, { 0 });
		local Int is sz: Mem:loadI64(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_SIZE);
		local Int is mSec: Mem:loadI64(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_MTIM_TV_SEC);
		local Int is mNsec: Mem:loadI64(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_MTIM_TV_NSEC);
		local Int is cSec: Mem:loadI64(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_CTIM_TV_SEC);
		local Int is cNsec: Mem:loadI64(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_CTIM_TV_NSEC);
		local Int is uid: Mem:loadU32(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_UID);
		local Int is gid: Mem:loadU32(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_GID);
		Mem:free(ptr: stBuf);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 0, val: 1);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 8, val: isDir);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 16, val: sz);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 24, val: mSec * 1000000000 + mNsec);
		Mem:storeI64(ptr: outBufAddr, byteOffset: 32, val: cSec * 1000000000 + cNsec);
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
		local Int is resOff: LinuxDirLayout:SIZE_PASSWD;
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
				local Int is namePtr: Mem:loadI64(ptr: resPtr, byteOffset: LinuxDirLayout:OFF_PASSWD_PW_NAME);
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
		local Int is resOff: LinuxDirLayout:SIZE_GROUP;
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
				local Int is namePtr: Mem:loadI64(ptr: resPtr, byteOffset: LinuxDirLayout:OFF_GROUP_GR_NAME);
				n: copyNameOut(namePtr: namePtr, outBufAddr: outBufAddr, cap: cap);
			}
		}
		Mem:free(ptr: scratch);
		return n;
	}
}
