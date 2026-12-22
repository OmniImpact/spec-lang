#! Package base:sysabi:windows
#! Pure-Spec Windows [SocketAbi] calling `ws2_32.dll` via `DynLib`.

Class of SocketAbi is WindowsSocketAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', SocketAbi],
		['base', 'sysabi', 'windows', WindowsSocketLayout]
	];

	# Native table slots (8 bytes each, 22 slots = 176 bytes):
	# 0: WSAStartup, 1: WSAGetLastError, 2: socket, 3: bind, 4: listen, 5: accept
	# 6: connect, 7: send, 8: recv, 9: sendto, 10: recvfrom, 11: setsockopt
	# 12: getsockopt, 13: getsockname, 14: getaddrinfo, 15: freeaddrinfo, 16: getnameinfo
	# 17: WSAPoll, 18: closesocket, 19: ioctlsocket, 20: htons, 21: ntohs
	held Int is fnTable: WindowsSocketAbi():buildTable();
	held Int is wsaInitFlag: WindowsSocketAbi():allocInitFlag();

	Function of Int is buildTable(){
		local Int is h: DynLib:open(path: 'ws2_32.dll');
		if { h == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 176);
		if { t == 0 } then {
			DynLib:close(handle: h);
			return 0;
		}
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_WSASTARTUP));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_WSAGETLASTERROR));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_SOCKET));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_BIND));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_LISTEN));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_ACCEPT));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_CONNECT));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_SEND));
		Mem:storeI64(ptr: t, byteOffset: 64, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_RECV));
		Mem:storeI64(ptr: t, byteOffset: 72, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_SENDTO));
		Mem:storeI64(ptr: t, byteOffset: 80, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_RECVFROM));
		Mem:storeI64(ptr: t, byteOffset: 88, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_SETSOCKOPT));
		Mem:storeI64(ptr: t, byteOffset: 96, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_GETSOCKOPT));
		Mem:storeI64(ptr: t, byteOffset: 104, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_GETSOCKNAME));
		Mem:storeI64(ptr: t, byteOffset: 112, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_GETADDRINFO));
		Mem:storeI64(ptr: t, byteOffset: 120, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_FREEADDRINFO));
		Mem:storeI64(ptr: t, byteOffset: 128, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_GETNAMEINFO));
		Mem:storeI64(ptr: t, byteOffset: 136, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_WSAPOLL));
		Mem:storeI64(ptr: t, byteOffset: 144, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_CLOSESOCKET));
		Mem:storeI64(ptr: t, byteOffset: 152, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_IOCTLSOCKET));
		Mem:storeI64(ptr: t, byteOffset: 160, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_HTONS));
		Mem:storeI64(ptr: t, byteOffset: 168, val: DynLib:sym(handle: h, name: WindowsSocketLayout:SYM_NTOHS));
		return t;
	}

	Function of Int is allocInitFlag(){
		local Int is p: Mem:alloc(bytes: 8);
		if { p != 0 } then { Mem:set(dst: p, byteVal: 0, bytes: 8); }
		return p;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsSocketAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Boolean is ensureWsa(){
		local Int is flag: WindowsSocketAbi:wsaInitFlag;
		if { flag == 0 } then { return false; }
		if { Mem:loadS32(ptr: flag, byteOffset: 0) != 0 } then { return true; }
		local Int is fStart: fnAt(slot: 0);
		if { fStart == 0 } then { return false; }
		local CStructBuf is wsa: (bytes: WindowsSocketLayout:SIZE_WSADATA);
		local Boolean is ok: false;
		if { wsa:addr() != 0 && DynLib:callI32(fStart, 514, wsa:addr() as RawPtr) == 0 } then {
			Mem:storeI32(ptr: flag, byteOffset: 0, val: 1);
			ok: true;
		}
		wsa:free();
		return ok;
	}

	local Function of Int is formatPortCstr(Int is port){
		local Int is buf: Mem:alloc(bytes: 16);
		if { buf == 0 } then { return 0; }
		local Int is p: if({ port < 0 }, { 0 }, { port });
		if { p == 0 } then {
			Mem:storeByte(ptr: buf, byteOffset: 0, val: 48);
			Mem:storeByte(ptr: buf, byteOffset: 1, val: 0);
			return buf;
		}
		local Int is tmp: Mem:alloc(bytes: 16);
		local Int is n: 0;
		while { p > 0 && n < 12 } {
			Mem:storeByte(ptr: tmp, byteOffset: n, val: 48 + (p % 10));
			p: p / 10;
			n++;
		}
		local Int is i: 0;
		while { i < n } {
			Mem:storeByte(ptr: buf, byteOffset: i, val: Mem:loadByte(ptr: tmp, byteOffset: n - 1 - i));
			i++;
		}
		Mem:storeByte(ptr: buf, byteOffset: n, val: 0);
		Mem:free(ptr: tmp);
		return buf;
	}

	local Function of Int is resolveAddrInfo(Int is hostCstr, Int is port, Int is sockType, Int is flags){
		local Int is fGai: fnAt(slot: 14);
		if { fGai == 0 } then { return 0; }
		local Int is portStr: formatPortCstr(port: port);
		local CStructBuf is hints: (bytes: WindowsSocketLayout:SIZE_ADDRINFO);
		local CStructBuf is resBox: (bytes: 8);
		local Int is res: 0;
		if { portStr != 0 && hints:addr() != 0 && resBox:addr() != 0 } then {
			hints:setI32(offset: WindowsSocketLayout:OFF_ADDRINFO_AI_FLAGS, val: flags);
			hints:setI32(offset: WindowsSocketLayout:OFF_ADDRINFO_AI_FAMILY, val: WindowsSocketLayout:AF_UNSPEC);
			hints:setI32(offset: WindowsSocketLayout:OFF_ADDRINFO_AI_SOCKTYPE, val: sockType);
			local Int is rc: DynLib:callI32(
				fGai, hostCstr as RawPtr, portStr as RawPtr, hints:addr() as RawPtr, resBox:addr() as RawPtr
			);
			if { rc == 0 } then {
				res: resBox:getI64(offset: 0);
			}
		}
		if { portStr != 0 } then { Mem:free(ptr: portStr); }
		hints:free();
		resBox:free();
		return res;
	}

	local Function is freeAddrInfo(Int is ai){
		local Int is fFree: fnAt(slot: 15);
		if { fFree != 0 && ai != 0 } then {
			DynLib:callVoid(fFree, ai as RawPtr);
		}
	}

	local Function is setNonBlocking(Int is fd, Int is on){
		local Int is fIoctl: fnAt(slot: 19);
		if { fIoctl == 0 } then { return; }
		local CStructBuf is modeBox: (bytes: 4);
		if { modeBox:addr() != 0 } then {
			modeBox:setI32(offset: 0, val: on);
			DynLib:callI32(fIoctl, fd, WindowsSocketLayout:FIONBIO & 4294967295, modeBox:addr() as RawPtr);
		}
		modeBox:free();
	}

	local Function of Int is createSockFromAi(Int is ai){
		local Int is fSock: fnAt(slot: 2);
		if { fSock == 0 || ai == 0 } then { return -1; }
		local Int is fam: Mem:loadS32(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_FAMILY);
		local Int is st: Mem:loadS32(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_SOCKTYPE);
		local Int is proto: Mem:loadS32(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_PROTOCOL);
		return DynLib:callI64(fSock, fam, st, proto);
	}

	local Function of Boolean is finishNonBlockingConnect(Int is s, Int is timeoutMs){
		local Int is fGetOpt: fnAt(slot: 12);
		if { poll(fd: s, mode: 2, timeoutMs: timeoutMs) != 1 || fGetOpt == 0 } then { return false; }
		local CStructBuf is soErr: (bytes: 4);
		local CStructBuf is soLen: (bytes: 4);
		soLen:setI32(offset: 0, val: 4);
		local Int is ok: DynLib:callI32(
			fGetOpt, s, WindowsSocketLayout:SOL_SOCKET, WindowsSocketLayout:SO_ERROR,
			soErr:addr() as RawPtr, soLen:addr() as RawPtr
		);
		local Boolean is connected: ok == 0 && soErr:getS32(offset: 0) == 0;
		soErr:free();
		soLen:free();
		if { connected } then { setNonBlocking(fd: s, on: 0); }
		return connected;
	}

	replace Function of Int is tcpConnect(Int is hostCstr, Int is port, Int is timeoutMs){
		if { !ensureWsa() || hostCstr == 0 } then { return -1; }
		local Int is fConn: fnAt(slot: 6);
		local Int is fErr: fnAt(slot: 1);
		if { fConn == 0 } then { return -1; }
		local Int is res: resolveAddrInfo(hostCstr: hostCstr, port: port, sockType: WindowsSocketLayout:SOCK_STREAM, flags: 0);
		if { res == 0 } then { return -1; }
		local Int is fd: -1;
		local Int is ai: res;
		while { ai != 0 && fd < 0 } {
			local Int is s: createSockFromAi(ai: ai);
			if { s != WindowsSocketLayout:INVALID_SOCKET } then {
				local Int is addr: Mem:loadI64(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_ADDR);
				local Int is addrLen: Mem:loadU32(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_ADDRLEN);
				if { timeoutMs > 0 } then { setNonBlocking(fd: s, on: 1); }
				local Int is rc: DynLib:callI32(fConn, s, addr as RawPtr, addrLen);
				if { rc == 0 } then {
					if { timeoutMs > 0 } then { setNonBlocking(fd: s, on: 0); }
					fd: s;
				} else if { timeoutMs > 0 && fErr != 0 } then {
					local Int is wsaErr: DynLib:callI32(fErr);
					if { (wsaErr == WindowsSocketLayout:WSAEWOULDBLOCK || wsaErr == WindowsSocketLayout:WSAEINPROGRESS) &&
						finishNonBlockingConnect(s: s, timeoutMs: timeoutMs) } then {
						fd: s;
					}
				}
				if { fd < 0 } then { :close(fd: s); }
			}
			ai: Mem:loadI64(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_NEXT);
		}
		freeAddrInfo(ai: res);
		return fd;
	}

	replace Function of Int is tcpListen(Int is hostCstr, Int is port, Int is backlog){
		if { !ensureWsa() } then { return -1; }
		local Int is fSetOpt: fnAt(slot: 11);
		local Int is fBind: fnAt(slot: 3);
		local Int is fListen: fnAt(slot: 4);
		if { fBind == 0 || fListen == 0 } then { return -1; }
		local Int is res: resolveAddrInfo(
			hostCstr: hostCstr, port: port, sockType: WindowsSocketLayout:SOCK_STREAM,
			flags: WindowsSocketLayout:AI_PASSIVE
		);
		if { res == 0 } then { return -1; }
		local Int is fd: -1;
		local Int is ai: res;
		while { ai != 0 && fd < 0 } {
			local Int is s: createSockFromAi(ai: ai);
			if { s != WindowsSocketLayout:INVALID_SOCKET } then {
				if { fSetOpt != 0 } then {
					local CStructBuf is one: (bytes: 4);
					one:setI32(offset: 0, val: 1);
					DynLib:callI32(fSetOpt, s, WindowsSocketLayout:SOL_SOCKET, WindowsSocketLayout:SO_REUSEADDR, one:addr() as RawPtr, 4);
					one:free();
				}
				local Int is addr: Mem:loadI64(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_ADDR);
				local Int is addrLen: Mem:loadU32(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_ADDRLEN);
				local Int is bLen: if({ backlog > 0 }, { backlog }, { 128 });
				if { DynLib:callI32(fBind, s, addr as RawPtr, addrLen) == 0 && DynLib:callI32(fListen, s, bLen) == 0 } then {
					fd: s;
				} else {
					:close(fd: s);
				}
			}
			ai: Mem:loadI64(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_NEXT);
		}
		freeAddrInfo(ai: res);
		return fd;
	}

	replace Function of Int is accept(Int is fd){
		if { !ensureWsa() || fd < 0 } then { return -1; }
		local Int is fAccept: fnAt(slot: 5);
		if { fAccept == 0 } then { return -1; }
		local Int is client: DynLib:callI64(fAccept, fd, 0 as RawPtr, 0 as RawPtr);
		if { client == WindowsSocketLayout:INVALID_SOCKET } then { return -1; }
		return client;
	}

	replace Function of Int is send(Int is fd, Int is dataAddr, Int is len){
		if { !ensureWsa() || fd < 0 || dataAddr == 0 || len < 0 } then { return -1; }
		local Int is fSend: fnAt(slot: 7);
		if { fSend == 0 } then { return -1; }
		return DynLib:callI32(fSend, fd, dataAddr as RawPtr, len & 4294967295, 0);
	}

	replace Function of Int is recv(Int is fd, Int is dstAddr, Int is maxBytes){
		if { !ensureWsa() || fd < 0 || dstAddr == 0 || maxBytes <= 0 } then { return -1; }
		local Int is fRecv: fnAt(slot: 8);
		if { fRecv == 0 } then { return -1; }
		return DynLib:callI32(fRecv, fd, dstAddr as RawPtr, maxBytes & 4294967295, 0);
	}

	replace Function of Int is close(Int is fd){
		local Int is fClose: fnAt(slot: 18);
		if { fClose != 0 && fd >= 0 } then {
			DynLib:callI32(fClose, fd);
		}
		return 0;
	}

	replace Function of Int is poll(Int is fd, Int is mode, Int is timeoutMs){
		if { !ensureWsa() || fd < 0 } then { return -1; }
		local Int is fPoll: fnAt(slot: 17);
		if { fPoll == 0 } then { return -1; }
		local Int is events: 0;
		if { (mode & 1) != 0 } then { events: events | WindowsSocketLayout:POLLIN; }
		if { (mode & 2) != 0 } then { events: events | WindowsSocketLayout:POLLOUT; }
		local CStructBuf is pfd: (bytes: WindowsSocketLayout:SIZE_WSAPOLLFD);
		local Int is result: -1;
		if { pfd:addr() != 0 } then {
			pfd:setI64(offset: WindowsSocketLayout:OFF_WSAPOLLFD_FD, val: fd);
			pfd:setByte(offset: WindowsSocketLayout:OFF_WSAPOLLFD_EVENTS, val: events & 255);
			pfd:setByte(offset: WindowsSocketLayout:OFF_WSAPOLLFD_EVENTS + 1, val: (events >> 8) & 255);
			local Int is rc: DynLib:callI32(fPoll, pfd:addr() as RawPtr, 1, timeoutMs);
			if { rc > 0 } then {
				result: 1;
			} else if { rc == 0 } then {
				result: 0;
			}
		}
		pfd:free();
		return result;
	}

	replace Function of Int is setTimeout(Int is fd, Int is timeoutMs){
		if { !ensureWsa() || fd < 0 } then { return -1; }
		local Int is fSetOpt: fnAt(slot: 11);
		if { fSetOpt == 0 } then { return -1; }
		local Int is ms: if({ timeoutMs < 0 }, { 0 }, { timeoutMs });
		local CStructBuf is tv: (bytes: 4);
		local Int is rc: -1;
		if { tv:addr() != 0 } then {
			tv:setI32(offset: 0, val: ms & 4294967295);
			local Int is r1: DynLib:callI32(fSetOpt, fd, WindowsSocketLayout:SOL_SOCKET, WindowsSocketLayout:SO_RCVTIMEO, tv:addr() as RawPtr, 4);
			local Int is r2: DynLib:callI32(fSetOpt, fd, WindowsSocketLayout:SOL_SOCKET, WindowsSocketLayout:SO_SNDTIMEO, tv:addr() as RawPtr, 4);
			if { r1 == 0 && r2 == 0 } then { rc: 0; }
		}
		tv:free();
		return rc;
	}

	replace Function of Int is localPort(Int is fd){
		if { !ensureWsa() || fd < 0 } then { return -1; }
		local Int is fName: fnAt(slot: 13);
		local Int is fNtohs: fnAt(slot: 21);
		if { fName == 0 || fNtohs == 0 } then { return -1; }
		local CStructBuf is ss: (bytes: WindowsSocketLayout:SIZE_SOCKADDR_STORAGE);
		local CStructBuf is lenBox: (bytes: 4);
		local Int is port: -1;
		if { ss:addr() != 0 && lenBox:addr() != 0 } then {
			lenBox:setI32(offset: 0, val: WindowsSocketLayout:SIZE_SOCKADDR_STORAGE);
			if { DynLib:callI32(fName, fd, ss:addr() as RawPtr, lenBox:addr() as RawPtr) == 0 } then {
				local Int is rawPort: (ss:getByte(offset: 2) & 255) | ((ss:getByte(offset: 3) & 255) << 8);
				port: DynLib:callU32(fNtohs, rawPort) & 65535;
			}
		}
		ss:free();
		lenBox:free();
		return port;
	}

	replace Function of Int is udpBind(Int is hostCstr, Int is port){
		if { !ensureWsa() } then { return -1; }
		local Int is fBind: fnAt(slot: 3);
		if { fBind == 0 } then { return -1; }
		local Int is res: resolveAddrInfo(
			hostCstr: hostCstr, port: port, sockType: WindowsSocketLayout:SOCK_DGRAM,
			flags: WindowsSocketLayout:AI_PASSIVE
		);
		if { res == 0 } then { return -1; }
		local Int is fd: -1;
		local Int is ai: res;
		while { ai != 0 && fd < 0 } {
			local Int is s: createSockFromAi(ai: ai);
			if { s != WindowsSocketLayout:INVALID_SOCKET } then {
				local Int is addr: Mem:loadI64(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_ADDR);
				local Int is addrLen: Mem:loadU32(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_ADDRLEN);
				if { DynLib:callI32(fBind, s, addr as RawPtr, addrLen) == 0 } then {
					fd: s;
				} else {
					:close(fd: s);
				}
			}
			ai: Mem:loadI64(ptr: ai, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_NEXT);
		}
		freeAddrInfo(ai: res);
		return fd;
	}

	replace Function of Int is udpSendTo(Int is fd, Int is hostCstr, Int is port, Int is dataAddr, Int is len){
		if { !ensureWsa() || fd < 0 || hostCstr == 0 || dataAddr == 0 || len < 0 } then { return -1; }
		local Int is fSendTo: fnAt(slot: 9);
		if { fSendTo == 0 } then { return -1; }
		local Int is res: resolveAddrInfo(hostCstr: hostCstr, port: port, sockType: WindowsSocketLayout:SOCK_DGRAM, flags: 0);
		if { res == 0 } then { return -1; }
		local Int is addr: Mem:loadI64(ptr: res, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_ADDR);
		local Int is addrLen: Mem:loadU32(ptr: res, byteOffset: WindowsSocketLayout:OFF_ADDRINFO_AI_ADDRLEN);
		local Int is sent: DynLib:callI32(fSendTo, fd, dataAddr as RawPtr, len & 4294967295, 0, addr as RawPtr, addrLen);
		freeAddrInfo(ai: res);
		return sent;
	}

	replace Function of Int is udpRecvFrom(
		Int is fd, Int is dstAddr, Int is maxBytes, Int is hostBuf, Int is hostBufLen, Int is portOutAddr
	){
		if { !ensureWsa() || fd < 0 || dstAddr == 0 || maxBytes <= 0 } then { return -1; }
		local Int is fRecvFrom: fnAt(slot: 10);
		local Int is fGni: fnAt(slot: 16);
		local Int is fNtohs: fnAt(slot: 21);
		if { fRecvFrom == 0 } then { return -1; }
		local CStructBuf is ss: (bytes: WindowsSocketLayout:SIZE_SOCKADDR_STORAGE);
		local CStructBuf is ssLen: (bytes: 4);
		local Int is got: -1;
		if { ss:addr() != 0 && ssLen:addr() != 0 } then {
			ssLen:setI32(offset: 0, val: WindowsSocketLayout:SIZE_SOCKADDR_STORAGE);
			got: DynLib:callI32(
				fRecvFrom, fd, dstAddr as RawPtr, maxBytes & 4294967295, 0,
				ss:addr() as RawPtr, ssLen:addr() as RawPtr
			);
			if { got >= 0 } then {
				if { portOutAddr != 0 && fNtohs != 0 } then {
					local Int is rawPort: (ss:getByte(offset: 2) & 255) | ((ss:getByte(offset: 3) & 255) << 8);
					Mem:storeI64(ptr: portOutAddr, byteOffset: 0, val: DynLib:callU32(fNtohs, rawPort) & 65535);
				}
				if { hostBuf != 0 && hostBufLen > 0 && fGni != 0 } then {
					# NI_NUMERICHOST = 2
					DynLib:callI32(
						fGni, ss:addr() as RawPtr, ssLen:getU32(offset: 0),
						hostBuf as RawPtr, hostBufLen & 4294967295, 0 as RawPtr, 0, 2
					);
				}
			}
		}
		ss:free();
		ssLen:free();
		return got;
	}

	replace Function of Int is lastErrorCstr(){
		return 0;
	}
}
