#! Package base:sysabi:linux
#! Pure-Spec Linux implementation of [FileWatcherAbi] via `libc.so.6` `inotify`.

Class of FileWatcherAbi is LinuxFileWatcherAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', FileWatcherAbi],
		['base', 'sysabi', 'linux', [LinuxFileWatcherLayout, LinuxLibc, LinuxWatchSession]]
	];

	local held LinuxWatchSession is emptySession: ();

	SpinLock is initLock: ();
	SpinLock is sessionLock: ();
	Int is nextHandle: 1;
	Map of LinuxWatchSession is sessions: Map();
	Int is fnInotifyInit1: 0;
	Int is fnInotifyAddWatch: 0;
	Int is fnPoll: 0;
	Int is fnRead: 0;
	Int is fnClose: 0;
	Boolean is loaded: false;

	local Function is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			fnInotifyInit1: LinuxLibc:shared:sym(name: LinuxFileWatcherLayout:SYM_INOTIFY_INIT1);
			fnInotifyAddWatch: LinuxLibc:shared:sym(name: LinuxFileWatcherLayout:SYM_INOTIFY_ADD_WATCH);
			fnPoll: LinuxLibc:shared:sym(name: LinuxFileWatcherLayout:SYM_POLL);
			fnRead: LinuxLibc:shared:sym(name: LinuxFileWatcherLayout:SYM_READ);
			fnClose: LinuxLibc:shared:sym(name: LinuxFileWatcherLayout:SYM_CLOSE);
			loaded: true;
		}
		initLock:unlock();
	}

	local Function is closeSessionFd(LinuxWatchSession is sess){
		if { fnClose != 0 && sess:infd >= 0 } then {
			DynLib:callI32(fnClose, sess:infd);
			sess:infd: -1;
		}
	}

	local Function of Boolean is addWatchToSession(LinuxWatchSession is sess, String is dirPath){
		if { fnInotifyAddWatch == 0 || sess:infd < 0 || dirPath == '' } then { return false; }
		local Int is mask: LinuxFileWatcherLayout:IN_CREATE
			| LinuxFileWatcherLayout:IN_DELETE
			| LinuxFileWatcherLayout:IN_MODIFY
			| LinuxFileWatcherLayout:IN_MOVED_FROM
			| LinuxFileWatcherLayout:IN_MOVED_TO
			| LinuxFileWatcherLayout:IN_CLOSE_WRITE
			| LinuxFileWatcherLayout:IN_ATTRIB
			| LinuxFileWatcherLayout:IN_DELETE_SELF;
		local Int is wd: DynLib:callI32(fnInotifyAddWatch, sess:infd, LinuxLibc:shared:cstrOf(s: dirPath) as RawPtr, mask);
		if { wd < 0 } then { return false; }
		sess:setWatch(wd: wd, path: dirPath);
		return true;
	}

	local Function of Boolean is popEventToOut(LinuxWatchSession is sess, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		if { !sess:hasEvent() } then { return false; }
		local Int is kind: sess:popKind();
		local String is path: sess:popPath();
		if { outKindAddr != 0 } then { Mem:storeI64(ptr: outKindAddr, byteOffset: 0, val: kind); }
		if { outPathBuf != 0 && pathCap > 0 } then {
			local Int is n: path:byteLength();
			if { n >= pathCap } then { n: pathCap - 1; }
			if { n > 0 } then { Mem:copy(dst: outPathBuf, src: LinuxLibc:shared:cstrOf(s: path), bytes: n); }
			Mem:storeByte(ptr: outPathBuf, byteOffset: n, val: 0);
		}
		return true;
	}

	replace Function of Int is open(Int is outBackendAddr){
		ensureLoaded();
		if { fnInotifyInit1 == 0 } then {
			if { outBackendAddr != 0 } then { Mem:storeI64(ptr: outBackendAddr, byteOffset: 0, val: 3); }
			return 0;
		}
		local Int is flags: LinuxFileWatcherLayout:IN_NONBLOCK | LinuxFileWatcherLayout:IN_CLOEXEC;
		local Int is infd: DynLib:callI32(fnInotifyInit1, flags);
		if { infd < 0 } then {
			if { outBackendAddr != 0 } then { Mem:storeI64(ptr: outBackendAddr, byteOffset: 0, val: 3); }
			return 0;
		}
		local LinuxWatchSession is sess: (infd: infd);
		sessionLock:lock();
		local Int is handle: nextHandle;
		nextHandle: nextHandle + 1;
		sessions:set(key: handle:toString(), value: sess);
		sessionLock:unlock();
		if { outBackendAddr != 0 } then { Mem:storeI64(ptr: outBackendAddr, byteOffset: 0, val: 0); }
		return handle;
	}

	replace Function of Boolean is addDir(Int is watchHandle, Int is dirCstr){
		ensureLoaded();
		if { watchHandle <= 0 || dirCstr == 0 || Mem:loadByte(ptr: dirCstr, byteOffset: 0) == 0 } then { return false; }
		local String is key: watchHandle:toString();
		local Boolean is ok: false;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local LinuxWatchSession is sess: sessions:get(key: key, default: LinuxFileWatcherAbi:emptySession);
			if { !sess:closing } then {
				local String is dirPath: LinuxLibc:shared:cstrToOwnedStr(addr: dirCstr);
				ok: addWatchToSession(sess: sess, dirPath: dirPath);
			}
		}
		sessionLock:unlock();
		return ok;
	}

	local Function of Int is tryPopOrAcquireFd(String is key, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		local Int is res: -2;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local LinuxWatchSession is sess: sessions:get(key: key, default: LinuxFileWatcherAbi:emptySession);
			if { !sess:closing } then {
				if { popEventToOut(sess: sess, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap) } then {
					res: -1;
				} else {
					sess:activePollers: sess:activePollers + 1;
					res: sess:infd;
				}
			}
		}
		sessionLock:unlock();
		return res;
	}

	local Function is releasePoller(String is key){
		local LinuxWatchSession is toClose: LinuxFileWatcherAbi:emptySession;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local LinuxWatchSession is sess: sessions:get(key: key, default: LinuxFileWatcherAbi:emptySession);
			if { sess:activePollers > 0 } then { sess:activePollers: sess:activePollers - 1; }
			if { sess:closing && sess:activePollers == 0 } then {
				sessions:remove(key: key);
				toClose: sess;
			}
		}
		sessionLock:unlock();
		if { toClose:infd >= 0 } then { closeSessionFd(sess: toClose); }
	}

	local Function is handleInotifyEvent(LinuxWatchSession is sess, Int is evPtr){
		local Int is wd: Mem:loadS32(ptr: evPtr, byteOffset: LinuxFileWatcherLayout:OFF_INOTIFY_EVENT_WD);
		local Int is mask: Mem:loadU32(ptr: evPtr, byteOffset: LinuxFileWatcherLayout:OFF_INOTIFY_EVENT_MASK);
		local Int is nameLen: Mem:loadU32(ptr: evPtr, byteOffset: LinuxFileWatcherLayout:OFF_INOTIFY_EVENT_LEN);
		local String is basePath: sess:findWdPath(wd: wd);
		if { basePath == '' } then { return; }
		local String is full: basePath;
		if { nameLen > 0 && Mem:loadByte(ptr: evPtr, byteOffset: LinuxFileWatcherLayout:OFF_INOTIFY_EVENT_NAME) != 0 } then {
			local String is name: LinuxLibc:shared:cstrToOwnedStr(addr: evPtr + LinuxFileWatcherLayout:OFF_INOTIFY_EVENT_NAME);
			full: if({ basePath:endsWith(suffix: '/') }, { "{{basePath}}{{name}}" }, { "{{basePath}}/{{name}}" });
		}
		local Int is kind: 1;
		if { (mask & LinuxFileWatcherLayout:IN_CREATE) != 0 } then {
			kind: 0;
		} else if { (mask & (LinuxFileWatcherLayout:IN_DELETE | LinuxFileWatcherLayout:IN_DELETE_SELF)) != 0 } then {
			kind: 2;
		} else if { (mask & (LinuxFileWatcherLayout:IN_MOVED_FROM | LinuxFileWatcherLayout:IN_MOVED_TO)) != 0 } then {
			kind: 3;
		}
		sess:pushEvent(kind: kind, path: full);
		if { (mask & LinuxFileWatcherLayout:IN_CREATE) != 0 && (mask & LinuxFileWatcherLayout:IN_ISDIR) != 0 } then {
			addWatchToSession(sess: sess, dirPath: full);
		}
	}

	local Function of Int is processEvents(String is key, Int is buf, Int is nBytes, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		local Int is res: -1;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local LinuxWatchSession is sess: sessions:get(key: key, default: LinuxFileWatcherAbi:emptySession);
			if { !sess:closing } then {
				local Int is off: 0;
				while { off + LinuxFileWatcherLayout:SIZE_INOTIFY_EVENT <= nBytes } {
					local Int is evPtr: buf + off;
					local Int is nameLen: Mem:loadU32(ptr: evPtr, byteOffset: LinuxFileWatcherLayout:OFF_INOTIFY_EVENT_LEN);
					handleInotifyEvent(sess: sess, evPtr: evPtr);
					off: off + LinuxFileWatcherLayout:SIZE_INOTIFY_EVENT + nameLen;
				}
				res: if({ popEventToOut(sess: sess, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap) }, { 1 }, { 0 });
			}
		}
		sessionLock:unlock();
		return res;
	}

	replace Function of Int is poll(Int is watchHandle, Int is timeoutMs, Int is outKindAddr, Int is outPathBuf, Int is pathCap){
		ensureLoaded();
		if { watchHandle <= 0 || fnPoll == 0 || fnRead == 0 } then { return -1; }
		local String is key: watchHandle:toString();
		local Int is fdOrStatus: tryPopOrAcquireFd(key: key, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap);
		if { fdOrStatus == -2 } then { return -1; }
		if { fdOrStatus == -1 } then { return 1; }
		local Int is ms: if({ timeoutMs < 0 }, { 0 }, { timeoutMs });
		local Int is pfd: Mem:alloc(bytes: LinuxFileWatcherLayout:SIZE_POLLFD);
		if { pfd == 0 } then {
			releasePoller(key: key);
			return -1;
		}
		local Int is ev: LinuxFileWatcherLayout:POLLIN;
		Mem:storeI32(ptr: pfd, byteOffset: LinuxFileWatcherLayout:OFF_POLLFD_FD, val: fdOrStatus);
		Mem:storeByte(ptr: pfd, byteOffset: LinuxFileWatcherLayout:OFF_POLLFD_EVENTS, val: ev & 255);
		Mem:storeByte(ptr: pfd, byteOffset: LinuxFileWatcherLayout:OFF_POLLFD_EVENTS + 1, val: (ev >> 8) & 255);
		Mem:storeByte(ptr: pfd, byteOffset: LinuxFileWatcherLayout:OFF_POLLFD_REVENTS, val: 0);
		Mem:storeByte(ptr: pfd, byteOffset: LinuxFileWatcherLayout:OFF_POLLFD_REVENTS + 1, val: 0);
		local Int is pr: DynLib:callI32(fnPoll, pfd as RawPtr, 1, ms);
		Mem:free(ptr: pfd);
		if { pr <= 0 } then {
			releasePoller(key: key);
			if { pr < 0 && LinuxLibc:shared:currentErrno() == LinuxFileWatcherLayout:EINTR } then { return 0; }
			return if({ pr == 0 }, { 0 }, { -1 });
		}
		local Int is bufSize: 16384;
		local Int is buf: Mem:alloc(bytes: bufSize);
		if { buf == 0 } then {
			releasePoller(key: key);
			return -1;
		}
		local Int is nBytes: DynLib:callI64(fnRead, fdOrStatus, buf as RawPtr, bufSize);
		if { nBytes <= 0 } then {
			Mem:free(ptr: buf);
			releasePoller(key: key);
			return 0;
		}
		local Int is res: processEvents(key: key, buf: buf, nBytes: nBytes, outKindAddr: outKindAddr, outPathBuf: outPathBuf, pathCap: pathCap);
		Mem:free(ptr: buf);
		releasePoller(key: key);
		return res;
	}

	replace Function is close(Int is watchHandle){
		ensureLoaded();
		if { watchHandle <= 0 } then { return; }
		local String is key: watchHandle:toString();
		local LinuxWatchSession is toClose: LinuxFileWatcherAbi:emptySession;
		sessionLock:lock();
		if { sessions:has(key: key) } then {
			local LinuxWatchSession is sess: sessions:get(key: key, default: LinuxFileWatcherAbi:emptySession);
			sess:closing: true;
			if { sess:activePollers == 0 } then {
				sessions:remove(key: key);
				toClose: sess;
			}
		}
		sessionLock:unlock();
		if { toClose:infd >= 0 } then { closeSessionFd(sess: toClose); }
	}
}
