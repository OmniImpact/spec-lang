#! Package base:sysabi:macos
#! Pure-Spec macOS implementation of [FileWatcherAbi] via `libSystem.B.dylib` `kqueue`/`kevent` vnode watches.

Class of FileWatcherAbi is MacOsFileWatcherAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', FileWatcherAbi],
		['base', 'sysabi', 'macos', [MacOsFileWatcherLayout, MacOsLibSystem, MacOsWatchSession]]
	];

	local held MacOsWatchSession is emptySession: ();

	SpinLock is initLock: ();
	SpinLock is sessionLock: ();
	Int is nextHandle: 1;
	Map of MacOsWatchSession is sessions: Map();
	Int is fnKqueue: 0;
	Int is fnKevent: 0;
	Int is fnOpen: 0;
	Int is fnClose: 0;
	Int is fnLstat: 0;
	Int is fnOpendir: 0;
	Int is fnReaddir: 0;
	Int is fnClosedir: 0;
	Boolean is loaded: false;

	local Function is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			fnKqueue: MacOsLibSystem:shared:sym(name: MacOsFileWatcherLayout:SYM_KQUEUE);
			fnKevent: MacOsLibSystem:shared:sym(name: MacOsFileWatcherLayout:SYM_KEVENT);
			fnOpen: MacOsLibSystem:shared:sym(name: MacOsFileWatcherLayout:SYM_OPEN);
			fnClose: MacOsLibSystem:shared:sym(name: MacOsFileWatcherLayout:SYM_CLOSE);
			fnLstat: MacOsLibSystem:shared:symInode64(name: MacOsFileWatcherLayout:SYM_LSTAT);
			fnOpendir: MacOsLibSystem:shared:symInode64(name: MacOsFileWatcherLayout:SYM_OPENDIR);
			fnReaddir: MacOsLibSystem:shared:symInode64(name: MacOsFileWatcherLayout:SYM_READDIR);
			fnClosedir: MacOsLibSystem:shared:sym(name: MacOsFileWatcherLayout:SYM_CLOSEDIR);
			loaded: true;
		}
		initLock:unlock();
	}

	local Function is closeSessionFds(MacOsWatchSession is sess){
		if { fnClose == 0 } then { return; }
		local Int is i: 0;
		local Int is n: sess:fds:length();
		while { i < n } {
			local Int is fd: sess:fds:get(index: i, default: -1);
			if { fd >= 0 } then { DynLib:callI32(fnClose, fd); }
			i: i + 1;
		}
		sess:fds:clear();
		if { sess:kq >= 0 } then {
			DynLib:callI32(fnClose, sess:kq);
			sess:kq: -1;
		}
	}

	local Function of Boolean is pathIsDir(String is path){
		if { fnLstat == 0 || path == '' } then { return false; }
		local Int is st: Mem:alloc(bytes: MacOsFileWatcherLayout:SIZE_STAT);
		if { st == 0 } then { return false; }
		Mem:set(dst: st, byteVal: 0, bytes: MacOsFileWatcherLayout:SIZE_STAT);
		local Int is rc: DynLib:callI32(fnLstat, MacOsLibSystem:shared:cstrOf(s: path) as RawPtr, st as RawPtr);
		local Int is lo: Mem:loadByte(ptr: st, byteOffset: MacOsFileWatcherLayout:OFF_STAT_ST_MODE);
		local Int is hi: Mem:loadByte(ptr: st, byteOffset: MacOsFileWatcherLayout:OFF_STAT_ST_MODE + 1);
		Mem:free(ptr: st);
		if { rc != 0 } then { return false; }
		local Int is mode: lo | (hi << 8);
		return (mode & MacOsFileWatcherLayout:S_IFMT) == MacOsFileWatcherLayout:S_IFDIR;
	}

	local Function of Boolean is addVnode(MacOsWatchSession is sess, String is path, Boolean is isDir){
		if { sess:findPath(path: path) >= 0 } then { return true; }
		if { fnOpen == 0 || fnKevent == 0 || fnClose == 0 } then { return false; }
		local Int is fd: DynLib:callVarI32(fnOpen, 2, MacOsLibSystem:shared:cstrOf(s: path) as RawPtr, MacOsFileWatcherLayout:O_EVTONLY);
		if { fd < 0 } then { return false; }
		local Int is kev: Mem:alloc(bytes: MacOsFileWatcherLayout:SIZE_KEVENT);
		if { kev == 0 } then {
			DynLib:callI32(fnClose, fd);
			return false;
		}
		Mem:set(dst: kev, byteVal: 0, bytes: MacOsFileWatcherLayout:SIZE_KEVENT);
		local Int is filter: MacOsFileWatcherLayout:EVFILT_VNODE;
		local Int is flags: MacOsFileWatcherLayout:EV_ADD | MacOsFileWatcherLayout:EV_CLEAR;
		local Int is fflags: MacOsFileWatcherLayout:NOTE_WRITE
			| MacOsFileWatcherLayout:NOTE_DELETE
			| MacOsFileWatcherLayout:NOTE_RENAME
			| MacOsFileWatcherLayout:NOTE_ATTRIB
			| MacOsFileWatcherLayout:NOTE_EXTEND;
		Mem:storeI64(ptr: kev, byteOffset: MacOsFileWatcherLayout:OFF_KEVENT_IDENT, val: fd);
		Mem:storeByte(ptr: kev, byteOffset: MacOsFileWatcherLayout:OFF_KEVENT_FILTER, val: filter & 255);
		Mem:storeByte(ptr: kev, byteOffset: MacOsFileWatcherLayout:OFF_KEVENT_FILTER + 1, val: (filter >> 8) & 255);
		Mem:storeByte(ptr: kev, byteOffset: MacOsFileWatcherLayout:OFF_KEVENT_FLAGS, val: flags & 255);
		Mem:storeByte(ptr: kev, byteOffset: MacOsFileWatcherLayout:OFF_KEVENT_FLAGS + 1, val: (flags >> 8) & 255);
		Mem:storeI32(ptr: kev, byteOffset: MacOsFileWatcherLayout:OFF_KEVENT_FFLAGS, val: fflags);
		local Int is kr: DynLib:callI32(fnKevent, sess:kq, kev as RawPtr, 1, 0 as RawPtr, 0, 0 as RawPtr);
		Mem:free(ptr: kev);
		if { kr < 0 } then {
			DynLib:callI32(fnClose, fd);
			return false;
		}
		sess:addTracked(fd: fd, path: path, isDir: isDir);
		if { isDir && fnOpendir != 0 && fnReaddir != 0 && fnClosedir != 0 } then {
			local Int is dp: DynLib:callPtr(fnOpendir, MacOsLibSystem:shared:cstrOf(s: path) as RawPtr) as Int;
			if { dp != 0 } then {
				local Boolean is needSep: path:byteLength() > 0 && !path:endsWith(suffix: '/');
				local Int is ent: DynLib:callPtr(fnReaddir, dp as RawPtr) as Int;
				while { ent != 0 } {
					local String is name: MacOsLibSystem:shared:cstrToOwnedStr(addr: ent + MacOsFileWatcherLayout:OFF_DIRENT_D_NAME);
					if { name != '' && name != '.' && name != '..' } then {
						local String is full: if({ needSep }, { "{{path}}/{{name}}" }, { "{{path}}{{name}}" });
						if { !pathIsDir(path: full) } then {
							addVnode(sess: sess, path: full, isDir: false);
						}
					}
					ent: DynLib:callPtr(fnReaddir, dp as RawPtr) as Int;
				}
				DynLib:callI32(fnClosedir, dp as RawPtr);
			}
		}
		return true;
	}

	local Function of Boolean is popEventToOut(MacOsWatchSession is sess, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		if { !sess:hasEvent() } then { return false; }
		local Int is kind: sess:popKind();
		local String is path: sess:popPath();
		if { outKindAddr != 0 } then { Mem:storeI64(ptr: outKindAddr, byteOffset: 0, val: kind); }
		if { outPathBuf != 0 && pathCap > 0 } then {
			local Int is n: path:byteLength();
			if { n >= pathCap } then { n: pathCap - 1; }
			if { n > 0 } then { Mem:copy(dst: outPathBuf, src: MacOsLibSystem:shared:cstrOf(s: path), bytes: n); }
			Mem:storeByte(ptr: outPathBuf, byteOffset: n, val: 0);
		}
		return true;
	}

	local Function is scanDirForNewEntries(MacOsWatchSession is sess, String is dirPath){
		if { fnOpendir == 0 || fnReaddir == 0 || fnClosedir == 0 } then { return; }
		local Int is dp: DynLib:callPtr(fnOpendir, MacOsLibSystem:shared:cstrOf(s: dirPath) as RawPtr) as Int;
		if { dp == 0 } then { return; }
		local Boolean is needSep: dirPath:byteLength() > 0 && !dirPath:endsWith(suffix: '/');
		local Int is ent: DynLib:callPtr(fnReaddir, dp as RawPtr) as Int;
		while { ent != 0 } {
			local String is name: MacOsLibSystem:shared:cstrToOwnedStr(addr: ent + MacOsFileWatcherLayout:OFF_DIRENT_D_NAME);
			if { name != '' && name != '.' && name != '..' } then {
				local String is full: if({ needSep }, { "{{dirPath}}/{{name}}" }, { "{{dirPath}}{{name}}" });
				if { sess:findPath(path: full) < 0 } then {
					local Boolean is isSub: pathIsDir(path: full);
					sess:pushEvent(kind: 0, path: full);
					addVnode(sess: sess, path: full, isDir: isSub);
				}
			}
			ent: DynLib:callPtr(fnReaddir, dp as RawPtr) as Int;
		}
		DynLib:callI32(fnClosedir, dp as RawPtr);
	}

	replace Function of Int is open(Int is outBackendAddr){
		ensureLoaded();
		if { fnKqueue == 0 } then {
			if { outBackendAddr != 0 } then { Mem:storeI64(ptr: outBackendAddr, byteOffset: 0, val: 3); }
			return 0;
		}
		local Int is kq: DynLib:callI32(fnKqueue);
		if { kq < 0 } then {
			if { outBackendAddr != 0 } then { Mem:storeI64(ptr: outBackendAddr, byteOffset: 0, val: 3); }
			return 0;
		}
		local MacOsWatchSession is sess: (kq: kq);
		sessionLock:lock();
		local Int is handle: nextHandle;
		nextHandle: nextHandle + 1;
		sessions:set(key: handle:toString(), value: sess);
		sessionLock:unlock();
		if { outBackendAddr != 0 } then { Mem:storeI64(ptr: outBackendAddr, byteOffset: 0, val: 1); }
		return handle;
	}

	replace Function of Boolean is addDir(Int is watchHandle, Int is dirCstr){
		ensureLoaded();
		if { watchHandle <= 0 || dirCstr == 0 || Mem:loadByte(ptr: dirCstr, byteOffset: 0) == 0 } then { return false; }
		local String is key: watchHandle:toString();
		local Boolean is ok: false;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local MacOsWatchSession is sess: sessions:get(key: key, default: MacOsFileWatcherAbi:emptySession);
			if { !sess:closing } then {
				local String is dirPath: MacOsLibSystem:shared:cstrToOwnedStr(addr: dirCstr);
				ok: addVnode(sess: sess, path: dirPath, isDir: true);
			}
		}
		sessionLock:unlock();
		return ok;
	}

	local Function of Int is tryPopOrAcquireKq(String is key, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		local Int is res: -2;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local MacOsWatchSession is sess: sessions:get(key: key, default: MacOsFileWatcherAbi:emptySession);
			if { !sess:closing } then {
				if { popEventToOut(sess: sess, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap) } then {
					res: -1;
				} else {
					sess:activePollers: sess:activePollers + 1;
					res: sess:kq;
				}
			}
		}
		sessionLock:unlock();
		return res;
	}

	local Function is releasePoller(String is key){
		local MacOsWatchSession is toClose: MacOsFileWatcherAbi:emptySession;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local MacOsWatchSession is sess: sessions:get(key: key, default: MacOsFileWatcherAbi:emptySession);
			if { sess:activePollers > 0 } then { sess:activePollers: sess:activePollers - 1; }
			if { sess:closing && sess:activePollers == 0 } then {
				sessions:remove(key: key);
				toClose: sess;
			}
		}
		sessionLock:unlock();
		if { toClose:kq >= 0 } then { closeSessionFds(sess: toClose); }
	}

	local Function is handleKevent(MacOsWatchSession is sess, Int is ident, Int is ff){
		local Int is idx: sess:findFd(fd: ident);
		if { idx < 0 } then { return; }
		local Boolean is isDir: sess:fdIsDir:get(index: idx, default: false);
		local String is trackedPath: sess:fdPaths:get(index: idx, default: '');
		local Boolean is delOrRen: (ff & (MacOsFileWatcherLayout:NOTE_DELETE | MacOsFileWatcherLayout:NOTE_RENAME)) != 0;
		if { !isDir } then {
			local Int is kind: if({ (ff & MacOsFileWatcherLayout:NOTE_DELETE) != 0 }, { 2 }, {
				if({ (ff & MacOsFileWatcherLayout:NOTE_RENAME) != 0 }, { 3 }, { 1 })
			});
			sess:pushEvent(kind: kind, path: trackedPath);
			if { delOrRen } then {
				local Int is rfd: sess:removeTracked(idx: idx);
				if { rfd >= 0 && fnClose != 0 } then { DynLib:callI32(fnClose, rfd); }
			}
			return;
		}
		if { delOrRen } then {
			local Int is kind: if({ (ff & MacOsFileWatcherLayout:NOTE_DELETE) != 0 }, { 2 }, { 3 });
			sess:pushEvent(kind: kind, path: trackedPath);
			local Int is rfd: sess:removeTracked(idx: idx);
			if { rfd >= 0 && fnClose != 0 } then { DynLib:callI32(fnClose, rfd); }
			return;
		}
		if { (ff & MacOsFileWatcherLayout:NOTE_WRITE) != 0 } then {
			scanDirForNewEntries(sess: sess, dirPath: trackedPath);
		}
	}

	local Function of Int is processKevents(String is key, Int is kevs, Int is kr, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		local Int is res: -1;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local MacOsWatchSession is sess: sessions:get(key: key, default: MacOsFileWatcherAbi:emptySession);
			if { !sess:closing } then {
				local Int is k: 0;
				while { k < kr } {
					local Int is evPtr: kevs + k * MacOsFileWatcherLayout:SIZE_KEVENT;
					local Int is ident: Mem:loadI64(ptr: evPtr, byteOffset: MacOsFileWatcherLayout:OFF_KEVENT_IDENT);
					local Int is ff: Mem:loadU32(ptr: evPtr, byteOffset: MacOsFileWatcherLayout:OFF_KEVENT_FFLAGS);
					handleKevent(sess: sess, ident: ident, ff: ff);
					k: k + 1;
				}
				res: if({ popEventToOut(sess: sess, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap) }, { 1 }, { 0 });
			}
		}
		sessionLock:unlock();
		return res;
	}

	replace Function of Int is poll(Int is watchHandle, Int is timeoutMs, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		ensureLoaded();
		if { watchHandle <= 0 || fnKevent == 0 } then { return -1; }
		local String is key: watchHandle:toString();
		local Int is kqOrStatus: tryPopOrAcquireKq(key: key, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap);
		if { kqOrStatus == -2 } then { return -1; }
		if { kqOrStatus == -1 } then { return 1; }
		local Int is ms: if({ timeoutMs < 0 }, { 0 }, { timeoutMs });
		local Int is kevs: Mem:alloc(bytes: MacOsFileWatcherLayout:SIZE_KEVENT * 16);
		local Int is ts: Mem:alloc(bytes: MacOsFileWatcherLayout:SIZE_TIMESPEC);
		if { kevs == 0 || ts == 0 } then {
			if { kevs != 0 } then { Mem:free(ptr: kevs); }
			if { ts != 0 } then { Mem:free(ptr: ts); }
			releasePoller(key: key);
			return -1;
		}
		Mem:storeI64(ptr: ts, byteOffset: MacOsFileWatcherLayout:OFF_TIMESPEC_TV_SEC, val: ms / 1000);
		Mem:storeI64(ptr: ts, byteOffset: MacOsFileWatcherLayout:OFF_TIMESPEC_TV_NSEC, val: (ms % 1000) * 1000000);
		local Int is kr: DynLib:callI32(fnKevent, kqOrStatus, 0 as RawPtr, 0, kevs as RawPtr, 16, ts as RawPtr);
		Mem:free(ptr: ts);
		if { kr <= 0 } then {
			Mem:free(ptr: kevs);
			releasePoller(key: key);
			return if({ kr == 0 }, { 0 }, { -1 });
		}
		local Int is res: processKevents(key: key, kevs: kevs, kr: kr, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap);
		Mem:free(ptr: kevs);
		releasePoller(key: key);
		return res;
	}

	replace Function is close(Int is watchHandle){
		ensureLoaded();
		if { watchHandle <= 0 } then { return; }
		local String is key: watchHandle:toString();
		local MacOsWatchSession is toClose: MacOsFileWatcherAbi:emptySession;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local MacOsWatchSession is sess: sessions:get(key: key, default: MacOsFileWatcherAbi:emptySession);
			sess:closing: true;
			if { sess:activePollers == 0 } then {
				sessions:remove(key: key);
				toClose: sess;
			}
		}
		sessionLock:unlock();
		if { toClose:kq >= 0 } then { closeSessionFds(sess: toClose); }
	}
}
