#! Package base:sysabi:macos
#! Pure-Spec macOS implementation of [SocketAbi] via `libSystem.B.dylib` BSD sockets.

Class of SocketAbi is MacOsSocketAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', SocketAbi],
		['base', 'sysabi', 'macos', [MacOsLibSystem, MacOsSocketLayout]]
	];

	SpinLock is initLock: ();
	Int is fnGetaddrinfo: 0;
	Int is fnFreeaddrinfo: 0;
	Int is fnGaiStrerror: 0;
	Int is fnSocket: 0;
	Int is fnSetsockopt: 0;
	Int is fnConnect: 0;
	Int is fnBind: 0;
	Int is fnListen: 0;
	Int is fnAccept: 0;
	Int is fnSend: 0;
	Int is fnRecv: 0;
	Int is fnSendto: 0;
	Int is fnRecvfrom: 0;
	Int is fnPoll: 0;
	Int is fnGetsockname: 0;
	Int is fnInetNtop: 0;
	Int is fnClose: 0;
	Boolean is loaded: false;

	local Function is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			fnGetaddrinfo: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_GETADDRINFO);
			fnFreeaddrinfo: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_FREEADDRINFO);
			fnGaiStrerror: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_GAI_STRERROR);
			fnSocket: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_SOCKET);
			fnSetsockopt: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_SETSOCKOPT);
			fnConnect: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_CONNECT);
			fnBind: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_BIND);
			fnListen: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_LISTEN);
			fnAccept: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_ACCEPT);
			fnSend: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_SEND);
			fnRecv: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_RECV);
			fnSendto: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_SENDTO);
			fnRecvfrom: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_RECVFROM);
			fnPoll: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_POLL);
			fnGetsockname: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_GETSOCKNAME);
			fnInetNtop: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_INET_NTOP);
			fnClose: MacOsLibSystem:shared:sym(name: MacOsSocketLayout:SYM_CLOSE);
			loaded: true;
		}
		initLock:unlock();
	}

	local Function is setErrno(Int is val){
		Mem:tlsSetI64(slot: 17, val: 0);
		MacOsLibSystem:shared:setErrno(val: val);
	}

	local Function of Int is currentErrno(){
		return MacOsLibSystem:shared:currentErrno();
	}

	local Function is setNoSigPipe(Int is fd){
		if { fd < 0 || fnSetsockopt == 0 } then { return; }
		local Int is optBuf: Mem:alloc(bytes: 4);
		if { optBuf == 0 } then { return; }
		Mem:storeI32(ptr: optBuf, byteOffset: 0, val: 1);
		DynLib:callI32(fnSetsockopt, fd, MacOsSocketLayout:SOL_SOCKET, MacOsSocketLayout:SO_NOSIGPIPE, optBuf as RawPtr, 4);
		Mem:free(ptr: optBuf);
	}

	local Function is applyTimeouts(Int is fd, Int is timeoutMs){
		if { fd < 0 || fnSetsockopt == 0 } then { return; }
		local Int is tv: Mem:alloc(bytes: MacOsSocketLayout:SIZE_TIMEVAL);
		if { tv == 0 } then { return; }
		local Int is ms: if({ timeoutMs > 0 }, { timeoutMs }, { 0 });
		Mem:set(dst: tv, byteVal: 0, bytes: MacOsSocketLayout:SIZE_TIMEVAL);
		Mem:storeI64(ptr: tv, byteOffset: MacOsSocketLayout:OFF_TIMEVAL_TV_SEC, val: ms / 1000);
		Mem:storeI32(ptr: tv, byteOffset: MacOsSocketLayout:OFF_TIMEVAL_TV_USEC, val: (ms % 1000) * 1000);
		DynLib:callI32(fnSetsockopt, fd, MacOsSocketLayout:SOL_SOCKET, MacOsSocketLayout:SO_RCVTIMEO, tv as RawPtr, MacOsSocketLayout:SIZE_TIMEVAL);
		DynLib:callI32(fnSetsockopt, fd, MacOsSocketLayout:SOL_SOCKET, MacOsSocketLayout:SO_SNDTIMEO, tv as RawPtr, MacOsSocketLayout:SIZE_TIMEVAL);
		Mem:free(ptr: tv);
	}

	local Function of Int is readBigEndianU16(Int is ptr, Int is byteOffset){
		local Int is hi: Mem:loadByte(ptr: ptr, byteOffset: byteOffset);
		local Int is lo: Mem:loadByte(ptr: ptr, byteOffset: byteOffset + 1);
		return (hi << 8) | lo;
	}

	local Function of Int is resolveAddr(Int is hostCstr, Int is port, Int is socktype, Int is flags){
		local String is portStr: port:toString();
		local Int is hints: Mem:alloc(bytes: MacOsSocketLayout:SIZE_ADDRINFO);
		local Int is resPtr: Mem:alloc(bytes: 8);
		if { hints == 0 || resPtr == 0 } then {
			if { hints != 0 } then { Mem:free(ptr: hints); }
			if { resPtr != 0 } then { Mem:free(ptr: resPtr); }
			return 0;
		}
		Mem:set(dst: hints, byteVal: 0, bytes: MacOsSocketLayout:SIZE_ADDRINFO);
		Mem:storeI32(ptr: hints, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_FLAGS, val: flags);
		Mem:storeI32(ptr: hints, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_FAMILY, val: MacOsSocketLayout:AF_UNSPEC);
		Mem:storeI32(ptr: hints, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_SOCKTYPE, val: socktype);
		Mem:storeI64(ptr: resPtr, byteOffset: 0, val: 0);
		local Int is h: if({ hostCstr != 0 && Mem:loadByte(ptr: hostCstr, byteOffset: 0) != 0 }, { hostCstr }, { 0 });
		setErrno(val: 0);
		local Int is rc: DynLib:callI32(fnGetaddrinfo, h as RawPtr, MacOsLibSystem:shared:cstrOf(s: portStr) as RawPtr, hints as RawPtr, resPtr as RawPtr);
		local Int is res: Mem:loadI64(ptr: resPtr, byteOffset: 0);
		Mem:free(ptr: hints);
		Mem:free(ptr: resPtr);
		if { rc != 0 || res == 0 } then {
			MacOsLibSystem:shared:setErrno(val: 0);
			local Int is gaiMsg: if({ rc != 0 && fnGaiStrerror != 0 }, { DynLib:callPtr(fnGaiStrerror, rc) as Int }, { 0 });
			Mem:tlsSetI64(slot: 17, val: gaiMsg);
			return 0;
		}
		return res;
	}

	replace Function of Int is lastErrorCstr(){
		ensureLoaded();
		local Int is gaiMsg: Mem:tlsGetI64(slot: 17);
		if { gaiMsg != 0 } then { return gaiMsg; }
		return MacOsLibSystem:shared:lastErrnoCstr();
	}

	replace Function of Int is tcpConnect(Int is hostCstr, Int is port, Int is timeoutMs){
		ensureLoaded();
		if { hostCstr == 0 || Mem:loadByte(ptr: hostCstr, byteOffset: 0) == 0 || port <= 0 || port > 65535 } then {
			setErrno(val: 22);
			return -1;
		}
		if { fnGetaddrinfo == 0 || fnFreeaddrinfo == 0 || fnSocket == 0 || fnConnect == 0 || fnClose == 0 } then {
			setErrno(val: 0);
			return -1;
		}
		local Int is res: resolveAddr(hostCstr: hostCstr, port: port, socktype: MacOsSocketLayout:SOCK_STREAM, flags: 0);
		if { res == 0 } then { return -1; }
		local Int is sockFd: -1;
		local Int is lastErr: 0;
		local Int is rp: res;
		while { rp != 0 && sockFd < 0 } {
			local Int is fam: Mem:loadS32(ptr: rp, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_FAMILY);
			local Int is stype: Mem:loadS32(ptr: rp, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_SOCKTYPE);
			local Int is proto: Mem:loadS32(ptr: rp, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_PROTOCOL);
			local Int is s: DynLib:callI32(fnSocket, fam, stype, proto);
			if { s < 0 } then {
				lastErr: currentErrno();
			} else {
				setNoSigPipe(fd: s);
				if { timeoutMs > 0 } then { applyTimeouts(fd: s, timeoutMs: timeoutMs); }
				local Int is addr: Mem:loadI64(ptr: rp, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_ADDR);
				local Int is addrLen: Mem:loadU32(ptr: rp, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_ADDRLEN);
				if { DynLib:callI32(fnConnect, s, addr as RawPtr, addrLen) == 0 } then {
					sockFd: s;
				} else {
					lastErr: currentErrno();
					DynLib:callI32(fnClose, s);
				}
			}
			rp: Mem:loadI64(ptr: rp, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_NEXT);
		}
		DynLib:callVoid(fnFreeaddrinfo, res as RawPtr);
		if { sockFd < 0 && lastErr != 0 } then { setErrno(val: lastErr); }
		return sockFd;
	}

	replace Function of Int is tcpListen(Int is hostCstr, Int is port, Int is backlog){
		ensureLoaded();
		if { port < 0 || port > 65535 } then { setErrno(val: 22); return -1; }
		if { fnGetaddrinfo == 0 || fnFreeaddrinfo == 0 || fnSocket == 0 || fnBind == 0 || fnListen == 0 || fnClose == 0 } then { setErrno(val: 0); return -1; }
		local Int is res: resolveAddr(
			hostCstr: hostCstr,
			port: port,
			socktype: MacOsSocketLayout:SOCK_STREAM,
			flags: MacOsSocketLayout:AI_PASSIVE
		);
		if { res == 0 } then { return -1; }
		local Int is fam: Mem:loadS32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_FAMILY);
		local Int is stype: Mem:loadS32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_SOCKTYPE);
		local Int is proto: Mem:loadS32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_PROTOCOL);
		local Int is s: DynLib:callI32(fnSocket, fam, stype, proto);
		if { s < 0 } then {
			local Int is err: currentErrno();
			DynLib:callVoid(fnFreeaddrinfo, res as RawPtr);
			setErrno(val: err);
			return -1;
		}
		if { fnSetsockopt != 0 } then {
			local Int is optBuf: Mem:alloc(bytes: 4);
			if { optBuf != 0 } then {
				Mem:storeI32(ptr: optBuf, byteOffset: 0, val: 1);
				DynLib:callI32(fnSetsockopt, s, MacOsSocketLayout:SOL_SOCKET, MacOsSocketLayout:SO_REUSEADDR, optBuf as RawPtr, 4);
				Mem:free(ptr: optBuf);
			}
		}
		setNoSigPipe(fd: s);
		local Int is addr: Mem:loadI64(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_ADDR);
		local Int is addrLen: Mem:loadU32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_ADDRLEN);
		local Int is bl: if({ backlog > 0 }, { backlog }, { 128 });
		local Int is bindRc: DynLib:callI32(fnBind, s, addr as RawPtr, addrLen);
		local Int is listenRc: if({ bindRc == 0 }, { DynLib:callI32(fnListen, s, bl) }, { -1 });
		if { bindRc != 0 || listenRc != 0 } then {
			local Int is err: currentErrno();
			DynLib:callI32(fnClose, s);
			DynLib:callVoid(fnFreeaddrinfo, res as RawPtr);
			setErrno(val: err);
			return -1;
		}
		DynLib:callVoid(fnFreeaddrinfo, res as RawPtr);
		return s;
	}

	replace Function of Int is accept(Int is fd){
		ensureLoaded();
		Mem:tlsSetI64(slot: 17, val: 0);
		if { fd < 0 } then { setErrno(val: 9); return -1; }
		if { fnAccept == 0 } then { setErrno(val: 0); return -1; }
		local Int is s: -1;
		local Boolean is retry: true;
		while { retry } {
			s: DynLib:callI32(fnAccept, fd, 0 as RawPtr, 0 as RawPtr);
			retry: s < 0 && currentErrno() == MacOsSocketLayout:EINTR;
		}
		if { s >= 0 } then { setNoSigPipe(fd: s); }
		return s;
	}

	replace Function of Int is send(Int is fd, Int is dataAddr, Int is len){
		ensureLoaded();
		Mem:tlsSetI64(slot: 17, val: 0);
		if { fd < 0 } then { setErrno(val: 9); return -1; }
		if { fnSend == 0 } then { setErrno(val: 0); return -1; }
		if { dataAddr == 0 || len <= 0 } then { return 0; }
		local Int is n: -1;
		local Boolean is retry: true;
		while { retry } {
			n: DynLib:callI64(fnSend, fd, dataAddr as RawPtr, len, 0);
			retry: n < 0 && currentErrno() == MacOsSocketLayout:EINTR;
		}
		return n;
	}

	replace Function of Int is recv(Int is fd, Int is dstAddr, Int is maxBytes){
		ensureLoaded();
		Mem:tlsSetI64(slot: 17, val: 0);
		if { fd < 0 } then { setErrno(val: 9); return -1; }
		if { fnRecv == 0 } then { setErrno(val: 0); return -1; }
		if { dstAddr == 0 || maxBytes <= 0 } then { return 0; }
		local Int is n: -1;
		local Boolean is retry: true;
		while { retry } {
			n: DynLib:callI64(fnRecv, fd, dstAddr as RawPtr, maxBytes, 0);
			retry: n < 0 && currentErrno() == MacOsSocketLayout:EINTR;
		}
		return n;
	}

	replace Function of Int is close(Int is fd){
		ensureLoaded();
		if { fd < 0 || fnClose == 0 } then { return 0; }
		DynLib:callI32(fnClose, fd);
		return 0;
	}

	replace Function of Int is poll(Int is fd, Int is mode, Int is timeoutMs){
		ensureLoaded();
		Mem:tlsSetI64(slot: 17, val: 0);
		if { fd < 0 || fnPoll == 0 } then { return -1; }
		local Int is pfd: Mem:alloc(bytes: MacOsSocketLayout:SIZE_POLLFD);
		if { pfd == 0 } then { return -1; }
		local Int is ev: 0;
		if { (mode & 1) != 0 } then { ev: ev | MacOsSocketLayout:POLLIN; }
		if { (mode & 2) != 0 } then { ev: ev | MacOsSocketLayout:POLLOUT; }
		Mem:storeI32(ptr: pfd, byteOffset: MacOsSocketLayout:OFF_POLLFD_FD, val: fd);
		Mem:storeByte(ptr: pfd, byteOffset: MacOsSocketLayout:OFF_POLLFD_EVENTS, val: ev & 255);
		Mem:storeByte(ptr: pfd, byteOffset: MacOsSocketLayout:OFF_POLLFD_EVENTS + 1, val: (ev >> 8) & 255);
		Mem:storeByte(ptr: pfd, byteOffset: MacOsSocketLayout:OFF_POLLFD_REVENTS, val: 0);
		Mem:storeByte(ptr: pfd, byteOffset: MacOsSocketLayout:OFF_POLLFD_REVENTS + 1, val: 0);
		local Int is ret: DynLib:callI32(fnPoll, pfd as RawPtr, 1, timeoutMs);
		local Int is revLo: Mem:loadByte(ptr: pfd, byteOffset: MacOsSocketLayout:OFF_POLLFD_REVENTS);
		local Int is revHi: Mem:loadByte(ptr: pfd, byteOffset: MacOsSocketLayout:OFF_POLLFD_REVENTS + 1);
		local Int is rev: revLo | (revHi << 8);
		Mem:free(ptr: pfd);
		if { ret > 0 } then {
			return if({ (rev & (MacOsSocketLayout:POLLIN | MacOsSocketLayout:POLLOUT)) != 0 }, { 1 }, { 0 });
		}
		if { ret < 0 && currentErrno() == MacOsSocketLayout:EINTR } then { return 0; }
		return if({ ret == 0 }, { 0 }, { -1 });
	}

	replace Function of Int is setTimeout(Int is fd, Int is timeoutMs){
		ensureLoaded();
		if { fd < 0 } then { return -1; }
		applyTimeouts(fd: fd, timeoutMs: timeoutMs);
		return 0;
	}

	replace Function of Int is localPort(Int is fd){
		ensureLoaded();
		Mem:tlsSetI64(slot: 17, val: 0);
		if { fd < 0 || fnGetsockname == 0 } then { return -1; }
		local Int is ss: Mem:alloc(bytes: MacOsSocketLayout:SIZE_SOCKADDR_STORAGE);
		local Int is slenBuf: Mem:alloc(bytes: 4);
		if { ss == 0 || slenBuf == 0 } then {
			if { ss != 0 } then { Mem:free(ptr: ss); }
			if { slenBuf != 0 } then { Mem:free(ptr: slenBuf); }
			return -1;
		}
		Mem:set(dst: ss, byteVal: 0, bytes: MacOsSocketLayout:SIZE_SOCKADDR_STORAGE);
		Mem:storeI32(ptr: slenBuf, byteOffset: 0, val: MacOsSocketLayout:SIZE_SOCKADDR_STORAGE);
		local Int is rc: DynLib:callI32(fnGetsockname, fd, ss as RawPtr, slenBuf as RawPtr);
		local Int is port: -1;
		if { rc == 0 } then {
			local Int is fam: Mem:loadByte(ptr: ss, byteOffset: MacOsSocketLayout:OFF_SOCKADDR_STORAGE_SS_FAMILY);
			if { fam == MacOsSocketLayout:AF_INET } then {
				port: readBigEndianU16(ptr: ss, byteOffset: MacOsSocketLayout:OFF_SOCKADDR_IN_SIN_PORT);
			} else if { fam == MacOsSocketLayout:AF_INET6 } then {
				port: readBigEndianU16(ptr: ss, byteOffset: MacOsSocketLayout:OFF_SOCKADDR_IN6_SIN6_PORT);
			}
		}
		Mem:free(ptr: ss);
		Mem:free(ptr: slenBuf);
		return port;
	}

	replace Function of Int is udpBind(Int is hostCstr, Int is port){
		ensureLoaded();
		if { port < 0 || port > 65535 } then { setErrno(val: 22); return -1; }
		if { fnGetaddrinfo == 0 || fnFreeaddrinfo == 0 || fnSocket == 0 || fnBind == 0 || fnClose == 0 } then { setErrno(val: 0); return -1; }
		local Int is res: resolveAddr(
			hostCstr: hostCstr,
			port: port,
			socktype: MacOsSocketLayout:SOCK_DGRAM,
			flags: MacOsSocketLayout:AI_PASSIVE
		);
		if { res == 0 } then { return -1; }
		local Int is fam: Mem:loadS32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_FAMILY);
		local Int is stype: Mem:loadS32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_SOCKTYPE);
		local Int is proto: Mem:loadS32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_PROTOCOL);
		local Int is s: DynLib:callI32(fnSocket, fam, stype, proto);
		if { s < 0 } then {
			local Int is err: currentErrno();
			DynLib:callVoid(fnFreeaddrinfo, res as RawPtr);
			setErrno(val: err);
			return -1;
		}
		if { fnSetsockopt != 0 } then {
			local Int is optBuf: Mem:alloc(bytes: 4);
			if { optBuf != 0 } then {
				Mem:storeI32(ptr: optBuf, byteOffset: 0, val: 1);
				DynLib:callI32(fnSetsockopt, s, MacOsSocketLayout:SOL_SOCKET, MacOsSocketLayout:SO_REUSEADDR, optBuf as RawPtr, 4);
				Mem:free(ptr: optBuf);
			}
		}
		local Int is addr: Mem:loadI64(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_ADDR);
		local Int is addrLen: Mem:loadU32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_ADDRLEN);
		if { DynLib:callI32(fnBind, s, addr as RawPtr, addrLen) != 0 } then {
			local Int is err: currentErrno();
			DynLib:callI32(fnClose, s);
			DynLib:callVoid(fnFreeaddrinfo, res as RawPtr);
			setErrno(val: err);
			return -1;
		}
		DynLib:callVoid(fnFreeaddrinfo, res as RawPtr);
		return s;
	}

	replace Function of Int is udpSendTo(Int is fd, Int is hostCstr, Int is port, Int is dataAddr, Int is len){
		ensureLoaded();
		if { fd < 0 || hostCstr == 0 || port <= 0 || port > 65535 } then { setErrno(val: 22); return -1; }
		if { dataAddr == 0 || len <= 0 } then { return 0; }
		if { fnGetaddrinfo == 0 || fnFreeaddrinfo == 0 || fnSendto == 0 } then { setErrno(val: 0); return -1; }
		local Int is res: resolveAddr(hostCstr: hostCstr, port: port, socktype: MacOsSocketLayout:SOCK_DGRAM, flags: 0);
		if { res == 0 } then { return -1; }
		local Int is addr: Mem:loadI64(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_ADDR);
		local Int is addrLen: Mem:loadU32(ptr: res, byteOffset: MacOsSocketLayout:OFF_ADDRINFO_AI_ADDRLEN);
		local Int is n: -1;
		local Boolean is retry: true;
		while { retry } {
			n: DynLib:callI64(fnSendto, fd, dataAddr as RawPtr, len, 0, addr as RawPtr, addrLen);
			retry: n < 0 && currentErrno() == MacOsSocketLayout:EINTR;
		}
		local Int is err: currentErrno();
		DynLib:callVoid(fnFreeaddrinfo, res as RawPtr);
		if { n < 0 } then { setErrno(val: err); }
		return n;
	}

	replace Function of Int is udpRecvFrom(Int is fd, Int is dstAddr, Int is maxBytes, Int is hostBuf, Int is hostBufLen, Int is portOutAddr){
		ensureLoaded();
		Mem:tlsSetI64(slot: 17, val: 0);
		if { fd < 0 || dstAddr == 0 || maxBytes <= 0 || fnRecvfrom == 0 } then { setErrno(val: 22); return -1; }
		local Int is ss: Mem:alloc(bytes: MacOsSocketLayout:SIZE_SOCKADDR_STORAGE);
		local Int is slenBuf: Mem:alloc(bytes: 4);
		if { ss == 0 || slenBuf == 0 } then {
			if { ss != 0 } then { Mem:free(ptr: ss); }
			if { slenBuf != 0 } then { Mem:free(ptr: slenBuf); }
			return -1;
		}
		Mem:set(dst: ss, byteVal: 0, bytes: MacOsSocketLayout:SIZE_SOCKADDR_STORAGE);
		Mem:storeI32(ptr: slenBuf, byteOffset: 0, val: MacOsSocketLayout:SIZE_SOCKADDR_STORAGE);
		local Int is n: -1;
		local Boolean is retry: true;
		while { retry } {
			n: DynLib:callI64(fnRecvfrom, fd, dstAddr as RawPtr, maxBytes, 0, ss as RawPtr, slenBuf as RawPtr);
			retry: n < 0 && currentErrno() == MacOsSocketLayout:EINTR;
		}
		if { n < 0 } then {
			local Int is err: currentErrno();
			Mem:free(ptr: ss);
			Mem:free(ptr: slenBuf);
			setErrno(val: err);
			return -1;
		}
		local Int is peerPort: 0;
		local Int is fam: Mem:loadByte(ptr: ss, byteOffset: MacOsSocketLayout:OFF_SOCKADDR_STORAGE_SS_FAMILY);
		if { fam == MacOsSocketLayout:AF_INET } then {
			peerPort: readBigEndianU16(ptr: ss, byteOffset: MacOsSocketLayout:OFF_SOCKADDR_IN_SIN_PORT);
			if { hostBuf != 0 && hostBufLen > 0 } then {
				Mem:storeByte(ptr: hostBuf, byteOffset: 0, val: 0);
				if { fnInetNtop != 0 } then {
					DynLib:callPtr(fnInetNtop, MacOsSocketLayout:AF_INET, (ss + MacOsSocketLayout:OFF_SOCKADDR_IN_SIN_ADDR) as RawPtr, hostBuf as RawPtr, hostBufLen);
				}
			}
		} else if { fam == MacOsSocketLayout:AF_INET6 } then {
			peerPort: readBigEndianU16(ptr: ss, byteOffset: MacOsSocketLayout:OFF_SOCKADDR_IN6_SIN6_PORT);
			if { hostBuf != 0 && hostBufLen > 0 } then {
				Mem:storeByte(ptr: hostBuf, byteOffset: 0, val: 0);
				if { fnInetNtop != 0 } then {
					DynLib:callPtr(fnInetNtop, MacOsSocketLayout:AF_INET6, (ss + MacOsSocketLayout:OFF_SOCKADDR_IN6_SIN6_ADDR) as RawPtr, hostBuf as RawPtr, hostBufLen);
				}
			}
		} else if { hostBuf != 0 && hostBufLen > 0 } then {
			Mem:storeByte(ptr: hostBuf, byteOffset: 0, val: 0);
		}
		if { portOutAddr != 0 } then { Mem:storeI64(ptr: portOutAddr, byteOffset: 0, val: peerPort); }
		Mem:free(ptr: ss);
		Mem:free(ptr: slenBuf);
		return n;
	}
}
