#! Package base:sysabi:linux
#! Pure-Spec Linux implementation of [DirAbi]: core directory/stat/link ops directly
#! over kernel syscalls via `base:sys:Syscall`; `uidName`/`gidName` use `libc.so.6`.

Class of DirAbi is LinuxDirAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), as Syscall(), SpinLock]],
		['base', 'sysabi', 'interfaces', DirAbi],
		['base', 'sysabi', 'linux', [LinuxDirLayout, LinuxLibc]]
	];

	held Int is SYS_CLOSE: 3;
	held Int is SYS_GETDENTS64: 217;
	held Int is SYS_OPENAT: 257;
	held Int is SYS_MKDIRAT: 258;
	held Int is SYS_NEWFSTATAT: 262;
	held Int is SYS_UNLINKAT: 263;
	held Int is SYS_READLINKAT: 267;
	held Int is SYS_STATX: 332;

	held Int is O_RDONLY_DIRECTORY_CLOEXEC: 589824; # O_RDONLY | O_DIRECTORY | O_CLOEXEC
	held Int is AT_REMOVEDIR: 512;
	held Int is DIR_BUF_BYTES: 4096;
	held Int is DIR_HDR_BYTES: 32;

	SpinLock is initLock: ();
	Int is fnGetpwuidR: 0;
	Int is fnGetgrgidR: 0;
	Boolean is loaded: false;

	local Function is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			fnGetpwuidR: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_GETPWUID_R);
			fnGetgrgidR: LinuxLibc:shared:sym(name: LinuxDirLayout:SYM_GETGRGID_R);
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
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return 0; }
		local Int is fd: Syscall:call5(
			nr: LinuxDirAbi:SYS_OPENAT,
			a1: LinuxDirLayout:AT_FDCWD,
			a2: pathCstr,
			a3: LinuxDirAbi:O_RDONLY_DIRECTORY_CLOEXEC,
			a4: 0,
			a5: 0
		);
		if { fd < 0 } then { return 0; }
		local Int is handle: Mem:alloc(bytes: LinuxDirAbi:DIR_HDR_BYTES + LinuxDirAbi:DIR_BUF_BYTES);
		if { handle == 0 } then {
			Syscall:call5(nr: LinuxDirAbi:SYS_CLOSE, a1: fd, a2: 0, a3: 0, a4: 0, a5: 0);
			return 0;
		}
		Mem:storeI64(ptr: handle, byteOffset: 0, val: fd);
		Mem:storeI64(ptr: handle, byteOffset: 8, val: 0);
		Mem:storeI64(ptr: handle, byteOffset: 16, val: 0);
		return handle;
	}

	replace Function of Int is dirNext(Int is handle){
		if { handle == 0 } then { return 0; }
		local Int is fd: Mem:loadI64(ptr: handle, byteOffset: 0);
		local Int is pos: Mem:loadI64(ptr: handle, byteOffset: 8);
		local Int is len: Mem:loadI64(ptr: handle, byteOffset: 16);
		local Int is buf: handle + LinuxDirAbi:DIR_HDR_BYTES;
		while { true } {
			if { pos >= len } then {
				len: Syscall:call5(
					nr: LinuxDirAbi:SYS_GETDENTS64, a1: fd, a2: buf, a3: LinuxDirAbi:DIR_BUF_BYTES, a4: 0, a5: 0
				);
				pos: 0;
				Mem:storeI64(ptr: handle, byteOffset: 16, val: len);
				if { len <= 0 } then {
					Mem:storeI64(ptr: handle, byteOffset: 8, val: 0);
					return 0;
				}
			}
			local Int is ent: buf + pos;
			local Int is reclen: Mem:loadByte(ptr: ent, byteOffset: 16) | (Mem:loadByte(ptr: ent, byteOffset: 17) << 8);
			if { reclen <= 0 } then {
				Mem:storeI64(ptr: handle, byteOffset: 8, val: len);
				return 0;
			}
			pos: pos + reclen;
			Mem:storeI64(ptr: handle, byteOffset: 8, val: pos);
			local Int is namePtr: ent + LinuxDirLayout:OFF_DIRENT_D_NAME;
			if { !isDotOrDotDot(namePtr: namePtr) } then {
				return namePtr;
			}
		}
		return 0;
	}

	replace Function is dirClose(Int is handle){
		if { handle == 0 } then { return; }
		local Int is fd: Mem:loadI64(ptr: handle, byteOffset: 0);
		if { fd >= 0 } then {
			Syscall:call5(nr: LinuxDirAbi:SYS_CLOSE, a1: fd, a2: 0, a3: 0, a4: 0, a5: 0);
		}
		Mem:free(ptr: handle);
	}

	replace Function of Int is lastErrorCstr(){
		return LinuxLibc:shared:lastErrnoCstr();
	}

	local Function of Int is resolveExePathInto(Int is bufAddr, Int is bufSize){
		if { bufAddr == 0 || bufSize <= 1 } then { return 0; }
		local Int is procSelf: LinuxLibc:shared:cstrOf(s: '/proc/self/exe');
		local Int is n: Syscall:call5(
			nr: LinuxDirAbi:SYS_READLINKAT, a1: LinuxDirLayout:AT_FDCWD, a2: procSelf, a3: bufAddr, a4: bufSize - 1, a5: 0
		);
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
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return -1; }
		local Int is sxBuf: Mem:alloc(bytes: LinuxDirLayout:SIZE_STATX);
		if { sxBuf != 0 } then {
			local Int is mask: LinuxDirLayout:STATX_BASIC_STATS;
			local Int is sxRc: Syscall:call5(
				nr: LinuxDirAbi:SYS_STATX, a1: LinuxDirLayout:AT_FDCWD, a2: pathCstr, a3: 0, a4: mask, a5: sxBuf
			);
			if { sxRc == 0 } then {
				local Int is sxSz: Mem:loadI64(ptr: sxBuf, byteOffset: LinuxDirLayout:OFF_STATX_STX_SIZE);
				Mem:free(ptr: sxBuf);
				return sxSz;
			}
			Mem:free(ptr: sxBuf);
		}
		local Int is stBuf: Mem:alloc(bytes: LinuxDirLayout:SIZE_STAT);
		if { stBuf == 0 } then { return -1; }
		local Int is rc: Syscall:call5(
			nr: LinuxDirAbi:SYS_NEWFSTATAT, a1: LinuxDirLayout:AT_FDCWD, a2: pathCstr, a3: stBuf, a4: 0, a5: 0
		);
		local Int is sz: -1;
		if { rc == 0 } then {
			sz: Mem:loadI64(ptr: stBuf, byteOffset: LinuxDirLayout:OFF_STAT_ST_SIZE);
		}
		Mem:free(ptr: stBuf);
		return sz;
	}

	replace Function of Boolean is makeDir(Int is pathCstr){
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return false; }
		return Syscall:call5(
			nr: LinuxDirAbi:SYS_MKDIRAT, a1: LinuxDirLayout:AT_FDCWD, a2: pathCstr, a3: 493, a4: 0, a5: 0
		) == 0;
	}

	replace Function of Boolean is removeDir(Int is pathCstr){
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return false; }
		return Syscall:call5(
			nr: LinuxDirAbi:SYS_UNLINKAT, a1: LinuxDirLayout:AT_FDCWD, a2: pathCstr, a3: LinuxDirAbi:AT_REMOVEDIR, a4: 0, a5: 0
		) == 0;
	}

	replace Function of Boolean is fileStat(Int is pathCstr, Int is outBufAddr){
		if { outBufAddr == 0 } then { return false; }
		Mem:set(dst: outBufAddr, byteVal: 0, bytes: 64);
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return false; }
		local Int is sxBuf: Mem:alloc(bytes: LinuxDirLayout:SIZE_STATX);
		if { sxBuf != 0 } then {
			local Int is reqMask: LinuxDirLayout:STATX_BASIC_STATS | LinuxDirLayout:STATX_BTIME;
			local Int is sxRc: Syscall:call5(
				nr: LinuxDirAbi:SYS_STATX, a1: LinuxDirLayout:AT_FDCWD, a2: pathCstr, a3: 0, a4: reqMask, a5: sxBuf
			);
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
		local Int is stBuf: Mem:alloc(bytes: LinuxDirLayout:SIZE_STAT);
		if { stBuf == 0 } then { return false; }
		local Int is rc: Syscall:call5(
			nr: LinuxDirAbi:SYS_NEWFSTATAT, a1: LinuxDirLayout:AT_FDCWD, a2: pathCstr, a3: stBuf, a4: 0, a5: 0
		);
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
