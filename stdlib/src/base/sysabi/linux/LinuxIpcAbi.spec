#! Package base:sysabi:linux
#! Pure-Spec Linux implementation of [IpcAbi] backed by `AF_UNIX` `SOCK_STREAM` sockets.

Class of IpcAbi is LinuxIpcAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', IpcAbi],
		['base', 'sysabi', 'linux', [LinuxLibc, LinuxSocketLayout]]
	];

	local Int is AF_UNIX: 1;
	local Int is SOCK_UN_SIZE: 110;
	local Int is MAX_SUN_PATH: 107;
	local Int is EAGAIN: 11;
	local Int is POLLHUP: 16;
	local Int is POLLERR: 8;

	local SpinLock is initLock: ();
	local Int is fnSocket: 0;
	local Int is fnBind: 0;
	local Int is fnListen: 0;
	local Int is fnAccept: 0;
	local Int is fnConnect: 0;
	local Int is fnSend: 0;
	local Int is fnRecv: 0;
	local Int is fnPoll: 0;
	local Int is fnClose: 0;
	local Int is fnUnlink: 0;
	local Int is fnUsleep: 0;
	local Boolean is loaded: false;

	local Function is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			fnSocket: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_SOCKET);
			fnBind: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_BIND);
			fnListen: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_LISTEN);
			fnAccept: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_ACCEPT);
			fnConnect: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_CONNECT);
			fnSend: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_SEND);
			fnRecv: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_RECV);
			fnPoll: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_POLL);
			fnClose: LinuxLibc:shared:sym(name: LinuxSocketLayout:SYM_CLOSE);
			fnUnlink: LinuxLibc:shared:sym(name: 'unlink');
			fnUsleep: LinuxLibc:shared:sym(name: 'usleep');
			loaded: true;
		}
		initLock:unlock();
	}

	local Function of Int is fillSockaddrUn(Int is nameCstr){
		if { nameCstr == 0 } then { return 0; }
		local Int is len: Mem:cstrLen(cstrAddr: nameCstr);
		if { len <= 0 || len > MAX_SUN_PATH } then { return 0; }
		local Int is addr: Mem:alloc(bytes: SOCK_UN_SIZE);
		if { addr == 0 } then { return 0; }
		Mem:set(dst: addr, byteVal: 0, bytes: SOCK_UN_SIZE);
		# Linux sa_family_t is u16 LE at offset 0.
		Mem:storeByte(ptr: addr, byteOffset: 0, val: AF_UNIX);
		Mem:storeByte(ptr: addr, byteOffset: 1, val: 0);
		Mem:copy(dst: addr + 2, src: nameCstr, bytes: len);
		return addr;
	}

	local Function of Int is pollFd(Int is fd, Int is events, Int is timeoutMs){
		if { fd < 0 || fnPoll == 0 } then { return -1; }
		local Int is pfd: Mem:alloc(bytes: LinuxSocketLayout:SIZE_POLLFD);
		if { pfd == 0 } then { return -1; }
		Mem:set(dst: pfd, byteVal: 0, bytes: LinuxSocketLayout:SIZE_POLLFD);
		Mem:storeI32(ptr: pfd, byteOffset: LinuxSocketLayout:OFF_POLLFD_FD, val: fd);
		Mem:storeByte(ptr: pfd, byteOffset: LinuxSocketLayout:OFF_POLLFD_EVENTS, val: events & 255);
		Mem:storeByte(ptr: pfd, byteOffset: LinuxSocketLayout:OFF_POLLFD_EVENTS + 1, val: (events >> 8) & 255);
		local Int is rc: DynLib:callI32(fnPoll, pfd as RawPtr, 1, timeoutMs);
		local Int is rev: (Mem:loadByte(ptr: pfd, byteOffset: LinuxSocketLayout:OFF_POLLFD_REVENTS) & 255)
			| ((Mem:loadByte(ptr: pfd, byteOffset: LinuxSocketLayout:OFF_POLLFD_REVENTS + 1) & 255) << 8);
		Mem:free(ptr: pfd);
		if { rc < 0 } then { return -1; }
		if { rc == 0 } then { return 0; }
		if { (rev & (events | POLLHUP | POLLERR)) != 0 } then { return 1; }
		return 0;
	}

	replace Function of Int is listen(Int is nameCstr){
		ensureLoaded();
		if { fnSocket == 0 || fnBind == 0 || fnListen == 0 || fnClose == 0 } then { return -1; }
		local Int is addr: fillSockaddrUn(nameCstr: nameCstr);
		if { addr == 0 } then { return -1; }
		if { fnUnlink != 0 } then {
			DynLib:callI32(fnUnlink, nameCstr as RawPtr);
		}
		local Int is fd: DynLib:callI32(fnSocket, AF_UNIX, LinuxSocketLayout:SOCK_STREAM, 0);
		if { fd < 0 } then {
			Mem:free(ptr: addr);
			return -1;
		}
		local Int is bRc: DynLib:callI32(fnBind, fd, addr as RawPtr, SOCK_UN_SIZE);
		Mem:free(ptr: addr);
		if { bRc != 0 } then {
			DynLib:callI32(fnClose, fd);
			return -1;
		}
		if { DynLib:callI32(fnListen, fd, 4) != 0 } then {
			DynLib:callI32(fnClose, fd);
			if { fnUnlink != 0 } then { DynLib:callI32(fnUnlink, nameCstr as RawPtr); }
			return -1;
		}
		return fd;
	}

	replace Function of Int is accept(Int is handle, Int is timeoutMs){
		ensureLoaded();
		if { handle < 0 || fnAccept == 0 } then { return -1; }
		if { timeoutMs >= 0 } then {
			local Int is pr: pollFd(fd: handle, events: LinuxSocketLayout:POLLIN, timeoutMs: timeoutMs);
			if { pr <= 0 } then { return pr; }
		}
		local Int is client: DynLib:callI32(fnAccept, handle, 0 as RawPtr, 0 as RawPtr);
		return if({ client < 0 }, { -1 }, { client });
	}

	replace Function of Int is connect(Int is nameCstr, Int is timeoutMs){
		ensureLoaded();
		if { fnSocket == 0 || fnConnect == 0 || fnClose == 0 } then { return -1; }
		local Int is addr: fillSockaddrUn(nameCstr: nameCstr);
		if { addr == 0 } then { return -1; }
		local Int is waited: 0;
		local Int is limitMs: if({ timeoutMs > 0 }, { timeoutMs }, { 5000 });
		while { waited <= limitMs } {
			local Int is fd: DynLib:callI32(fnSocket, AF_UNIX, LinuxSocketLayout:SOCK_STREAM, 0);
			if { fd < 0 } then {
				Mem:free(ptr: addr);
				return -1;
			}
			local Int is rc: DynLib:callI32(fnConnect, fd, addr as RawPtr, SOCK_UN_SIZE);
			if { rc == 0 } then {
				Mem:free(ptr: addr);
				return fd;
			}
			DynLib:callI32(fnClose, fd);
			if { waited >= limitMs } then {
				Mem:free(ptr: addr);
				return -1;
			}
			if { fnUsleep != 0 } then { DynLib:callI32(fnUsleep, 20000); }
			waited: waited + 20;
		}
		Mem:free(ptr: addr);
		return -1;
	}

	replace Function of Int is send(Int is handle, Int is dataAddr, Int is len){
		ensureLoaded();
		if { handle < 0 || dataAddr == 0 || len < 0 || fnSend == 0 } then { return -1; }
		if { len == 0 } then { return 0; }
		local Int is sent: DynLib:callI64(fnSend, handle, dataAddr as RawPtr, len, LinuxSocketLayout:MSG_NOSIGNAL);
		return if({ sent < 0 }, { -1 }, { sent });
	}

	replace Function of Int is recv(Int is handle, Int is dstAddr, Int is maxBytes, Int is timeoutMs){
		ensureLoaded();
		if { handle < 0 || dstAddr == 0 || maxBytes <= 0 || fnRecv == 0 } then { return -1; }
		if { timeoutMs >= 0 } then {
			local Int is pr: pollFd(fd: handle, events: LinuxSocketLayout:POLLIN, timeoutMs: timeoutMs);
			if { pr == 0 } then { return -2; }
			if { pr < 0 } then { return -1; }
		}
		local Int is n: DynLib:callI64(fnRecv, handle, dstAddr as RawPtr, maxBytes, 0);
		if { n < 0 } then {
			local Int is err: LinuxLibc:shared:currentErrno();
			if { err == EAGAIN } then { return -2; }
			return -1;
		}
		return n;
	}

	replace Function of Int is close(Int is handle, Boolean is isServer, Int is nameCstr){
		ensureLoaded();
		if { handle >= 0 && fnClose != 0 } then {
			DynLib:callI32(fnClose, handle);
		}
		if { isServer && nameCstr != 0 && fnUnlink != 0 } then {
			DynLib:callI32(fnUnlink, nameCstr as RawPtr);
		}
		return 0;
	}
}
