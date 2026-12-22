#! Package base:net
#! Network socket interface for TCP client and server communication.

Class of ITransport is Socket{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'net', [ITransport, NetError]],
		['base', 'struct', List],
		['base', 'sys', [as Mem(), OsError, Process]],
		['base', 'sysabi', 'macos', MacOsSocketAbi],
		['base', 'sysabi', 'windows', WindowsSocketAbi],
		['base', 'sysinternal', Socket]
	];

	held MacOsSocketAbi is macAbi: ();
	held WindowsSocketAbi is winAbi: ();

	local Int is descriptor: -1;
	local Boolean is isClosed: true;

	local Function of Int is cstrAddr(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		return if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 0) }, { 0 });
	}

	local Function of SpecError of NetError is lastError(NetError is kind){
		if { Process:isMacOs } then {
			local Int is ec: Socket:macAbi:lastErrorCstr();
			if { ec != 0 } then {
				local Int is elen: Mem:cstrLen(cstrAddr: ec);
				if { elen > 0 } then {
					return SpecError(kind: kind, description: Mem:strFromBytes(srcAddr: ec, len: elen));
				}
			}
			return SpecError(kind: kind, description: 'Socket error');
		}
		if { Process:isWindows } then {
			return SpecError(kind: kind, description: 'Socket error');
		}
		return SpecError(kind: kind, description: OsError:lastMessage(default: 'Socket error'));
	}

	## Connects to a remote TCP server at [host]:[port], returning `Result[Socket, NetError]`.
	Function of Result[Socket, NetError] is connectResult(
		String is host,
		Int is port,
		Int is timeoutMs: 5000
	){
		local Socket is s: ();
		local Int is hc: s:cstrAddr(s: host);
		local Int is fd: if({ Process:isMacOs }, {
			Socket:macAbi:tcpConnect(hostCstr: hc, port: port, timeoutMs: timeoutMs)
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:tcpConnect(hostCstr: hc, port: port, timeoutMs: timeoutMs)
			}, {
				base:sysinternal:Socket:pal_tcp_connect(host_cstr: hc, port: port, timeout_ms: timeoutMs)
			})
		});
		if { fd >= 0 } then {
			s:descriptor: fd;
			s:isClosed: false;
			return Result:Ok(value: s);
		}
		return Result:Err(error: s:lastError(kind: NetError:CONNECT_FAILED));
	}

	## Connects to a remote TCP server at [host]:[port], returning a closed Socket on failure.
	Function of Socket is connect(
		String is host,
		Int is port,
		Int is timeoutMs: 5000
	){
		return connectResult(host: host, port: port, timeoutMs: timeoutMs):unwrapOr(default: Socket());
	}

	## Binds and listens for incoming TCP connections on [port], returning `Result[Socket, NetError]`.
	Function of Result[Socket, NetError] is listenResult(
		String is host: '',
		Int is port,
		Int is backlog: 128
	){
		local Socket is s: ();
		local Int is hc: s:cstrAddr(s: host);
		local Int is fd: if({ Process:isMacOs }, {
			Socket:macAbi:tcpListen(hostCstr: hc, port: port, backlog: backlog)
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:tcpListen(hostCstr: hc, port: port, backlog: backlog)
			}, {
				base:sysinternal:Socket:pal_tcp_listen(host_cstr: hc, port: port, backlog: backlog)
			})
		});
		if { fd >= 0 } then {
			s:descriptor: fd;
			s:isClosed: false;
			return Result:Ok(value: s);
		}
		return Result:Err(error: s:lastError(kind: NetError:LISTEN_FAILED));
	}

	## Binds and listens for incoming TCP connections on [port], returning a closed Socket on failure.
	Function of Socket is listen(
		String is host: '',
		Int is port,
		Int is backlog: 128
	){
		return listenResult(host: host, port: port, backlog: backlog):unwrapOr(default: Socket());
	}

	## Accepts an incoming connection on this listening socket, returning `Result[Socket, NetError]`.
	Function of Result[Socket, NetError] is acceptResult(){
		local Socket is client: ();
		local Int is clientFd: if({ Process:isMacOs }, {
			Socket:macAbi:accept(fd: descriptor)
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:accept(fd: descriptor)
			}, {
				base:sysinternal:Socket:pal_socket_accept(fd: descriptor)
			})
		});
		if { clientFd >= 0 } then {
			client:descriptor: clientFd;
			client:isClosed: false;
			return Result:Ok(value: client);
		}
		return Result:Err(error: lastError(kind: NetError:IO_ERROR));
	}

	## Accepts an incoming connection on this listening socket, returning a closed Socket on failure.
	Function of Socket is accept(){
		return acceptResult():unwrapOr(default: Socket());
	}

	## Sends binary data from [data] over this socket, returning `Result[Int, NetError]`.
	Function of Result[Int, NetError] is sendResult(List of Byte is data){
		local Int is ptr: data:rawDataAddr();
		local Int is len: data:length();
		local Int is n: if({ Process:isMacOs }, {
			Socket:macAbi:send(fd: descriptor, dataAddr: ptr, len: len)
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:send(fd: descriptor, dataAddr: ptr, len: len)
			}, {
				base:sysinternal:Socket:pal_socket_send(fd: descriptor, data_addr: ptr, len: len)
			})
		});
		if { n < 0 } then {
			return Result:Err(error: lastError(kind: NetError:IO_ERROR));
		}
		return Result:Ok(value: n);
	}

	## Sends binary data from [data] over this socket, returning bytes sent or -1 on error.
	Function of Int is send(List of Byte is data){
		return sendResult(data: data):unwrapOr(default: -1);
	}

	## Sends string text [text] over this socket, returning `Result[Int, NetError]`.
	Function of Result[Int, NetError] is sendStringResult(String is text){
		local Int is sAddr: Mem:objToAddr(obj: text);
		local Int is ptr: if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 0) }, { 0 });
		local Int is len: if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 8) }, { 0 });
		local Int is n: if({ Process:isMacOs }, {
			Socket:macAbi:send(fd: descriptor, dataAddr: ptr, len: len)
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:send(fd: descriptor, dataAddr: ptr, len: len)
			}, {
				base:sysinternal:Socket:pal_socket_send(fd: descriptor, data_addr: ptr, len: len)
			})
		});
		if { n < 0 } then {
			return Result:Err(error: lastError(kind: NetError:IO_ERROR));
		}
		return Result:Ok(value: n);
	}

	## Sends string text [text] over this socket, returning bytes sent or -1 on error.
	Function of Int is sendString(String is text){
		return sendStringResult(text: text):unwrapOr(default: -1);
	}

	## Receives up to [maxBytes] into a new ByteBuffer, returning `Result[List of Byte, NetError]`.
	Function of Result[List of Byte, NetError] is receiveResult(Int is maxBytes: 4096){
		if { isClosed } then {
			if { !Process:isMacOs && !Process:isWindows } then {
				base:sysinternal:Socket:pal_socket_recv(fd: -1, dst_addr: 0, max_bytes: 0);
			}
			return Result:Err(error: SpecError(kind: NetError:IO_ERROR, description: 'Socket error: Socket is closed or invalid'));
		}
		local Int is cap: maxBytes;
		if { cap <= 0 } then { cap: 4096; }
		if { cap > 1048576 } then { cap: 1048576; }
		local [Byte] is b;
		local Int is dataPtr: Mem:alloc(bytes: cap);
		local Int is n: if({ Process:isMacOs }, {
			Socket:macAbi:recv(fd: descriptor, dstAddr: dataPtr, maxBytes: cap)
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:recv(fd: descriptor, dstAddr: dataPtr, maxBytes: cap)
			}, {
				base:sysinternal:Socket:pal_socket_recv(fd: descriptor, dst_addr: dataPtr, max_bytes: cap)
			})
		});
		if { n < 0 } then {
			Mem:free(ptr: dataPtr);
			return Result:Err(error: lastError(kind: NetError:IO_ERROR));
		}
		b:adoptRawBuffer(dataPtr: dataPtr, length: n, capacity: cap);
		return Result:Ok(value: b);
	}

	## Receives up to [maxBytes] into a new ByteBuffer, returning empty on error.
	Function of List of Byte is receive(Int is maxBytes: 4096){
		local [Byte] is empty;
		return receiveResult(maxBytes: maxBytes):unwrapOr(default: empty);
	}

	## Receives up to [maxBytes] as a String, returning `Result[String, NetError]`.
	Function of Result[String, NetError] is receiveStringResult(Int is maxBytes: 4096){
		local List of Byte is b: receiveResult(maxBytes: maxBytes):try();
		return Result:Ok(value: b:toString());
	}

	## Receives up to [maxBytes] as a String, returning `''` on error.
	Function of String is receiveString(Int is maxBytes: 4096){
		return receiveStringResult(maxBytes: maxBytes):unwrapOr(default: '');
	}

	## Polls the socket for I/O readiness.
	## Mode: 1=read, 2=write, 3=both.
	##
	## @param mode: Event mask to poll.
	## @param timeoutMs: Wait timeout in milliseconds (0 for non-blocking).
	## @return: true if ready for I/O.
	Function of Boolean is poll(Int is mode: 1, Int is timeoutMs: 0){
		if { isClosed } then {
			return false;
		}
		return if({ Process:isMacOs }, {
			Socket:macAbi:poll(fd: descriptor, mode: mode, timeoutMs: timeoutMs) == 1
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:poll(fd: descriptor, mode: mode, timeoutMs: timeoutMs) == 1
			}, {
				base:sysinternal:Socket:socket_poll(fd: descriptor, mode: mode, timeout_ms: timeoutMs) == 1
			})
		});
	}

	## Sets socket send and receive timeout.
	##
	## @param timeoutMs: Timeout in milliseconds.
	## @return: true if successfully configured.
	Function of Boolean is setTimeout(Int is timeoutMs){
		if { isClosed } then {
			return false;
		}
		return if({ Process:isMacOs }, {
			Socket:macAbi:setTimeout(fd: descriptor, timeoutMs: timeoutMs) == 0
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:setTimeout(fd: descriptor, timeoutMs: timeoutMs) == 0
			}, {
				base:sysinternal:Socket:socket_set_timeout(fd: descriptor, timeout_ms: timeoutMs) == 0
			})
		});
	}

	## Closes the socket connection.
	replace Function is close(){
		if { !isClosed } then {
			if { Process:isMacOs } then {
				Socket:macAbi:close(fd: descriptor);
			} else if { Process:isWindows } then {
				Socket:winAbi:close(fd: descriptor);
			} else {
				base:sysinternal:Socket:socket_close(fd: descriptor);
			}
			isClosed: true;
			descriptor: -1;
		}
	}

	## Returns the local bound port (useful after `listen(port: 0)`), or -1 if closed/error.
	Function of Int is localPort(){
		if { isClosed } then { return -1; }
		return if({ Process:isMacOs }, {
			Socket:macAbi:localPort(fd: descriptor)
		}, {
			if({ Process:isWindows }, {
				Socket:winAbi:localPort(fd: descriptor)
			}, {
				base:sysinternal:Socket:pal_socket_local_port(fd: descriptor)
			})
		});
	}

	## Returns true if the socket is open and connected.
	replace Function of Boolean is isOpen(){
		return !isClosed;
	}

	## Sends raw bytes over this socket (`ITransport`), returning bytes written or `-1` on error.
	replace Function of Int is sendBytes(List of Byte is data){
		return send(data: data);
	}

	## Sends UTF-8 [text] over this socket (`ITransport`), returning bytes written or `-1` on error.
	replace Function of Int is sendText(String is text){
		return sendString(text: text);
	}

	## Receives up to [maxBytes] over this socket (`ITransport`).
	replace Function of List of Byte is recvBytes(Int is maxBytes){
		return receive(maxBytes: maxBytes);
	}

	## Polls this socket for read readiness within [timeoutMs] (`ITransport`).
	replace Function of Boolean is pollRead(Int is timeoutMs){
		return poll(mode: 1, timeoutMs: timeoutMs);
	}

	## Sets the socket I/O timeout in milliseconds (`ITransport`).
	replace Function of Boolean is setReadTimeout(Int is timeoutMs){
		return setTimeout(timeoutMs: timeoutMs);
	}

	## Computes/returns raw last error (`Int`).
	held Function of Int is rawLastError(){
		if { Process:isMacOs } then { return Socket:macAbi:lastErrorCstr(); }
		if { Process:isWindows } then { return Socket:winAbi:lastErrorCstr(); }
		return OsError:lastMessageCstr();
	}

	## Computes/returns raw local port (`Int`) from [fd].
	held Function of Int is rawLocalPort(Int is fd){
		if { Process:isMacOs } then { return Socket:macAbi:localPort(fd: fd); }
		if { Process:isWindows } then { return Socket:winAbi:localPort(fd: fd); }
		return base:sysinternal:Socket:pal_socket_local_port(fd: fd);
	}

	## Computes/returns raw udp bind (`Int`) from [hostCstr], [port].
	held Function of Int is rawUdpBind(Int is hostCstr, Int is port){
		if { Process:isMacOs } then { return Socket:macAbi:udpBind(hostCstr: hostCstr, port: port); }
		if { Process:isWindows } then { return Socket:winAbi:udpBind(hostCstr: hostCstr, port: port); }
		return base:sysinternal:Socket:pal_udp_bind(host_cstr: hostCstr, port: port);
	}

	## Computes/returns raw udp send to (`Int`) from [fd], [hostCstr], [port], [dataAddr], ....
	held Function of Int is rawUdpSendTo(Int is fd, Int is hostCstr, Int is port, Int is dataAddr, Int is len){
		if { Process:isMacOs } then {
			return Socket:macAbi:udpSendTo(fd: fd, hostCstr: hostCstr, port: port, dataAddr: dataAddr, len: len);
		}
		if { Process:isWindows } then {
			return Socket:winAbi:udpSendTo(fd: fd, hostCstr: hostCstr, port: port, dataAddr: dataAddr, len: len);
		}
		return base:sysinternal:Socket:pal_udp_sendto(fd: fd, host_cstr: hostCstr, port: port, data_addr: dataAddr, len: len);
	}

	## Computes/returns raw udp recv from (`Int`) from [fd], [dstAddr], [maxBytes], [hostBuf], ....
	held Function of Int is rawUdpRecvFrom(Int is fd, Int is dstAddr, Int is maxBytes, Int is hostBuf, Int is hostBufLen, Int is portOutAddr){
		if { Process:isMacOs } then {
			return Socket:macAbi:udpRecvFrom(
				fd: fd,
				dstAddr: dstAddr,
				maxBytes: maxBytes,
				hostBuf: hostBuf,
				hostBufLen: hostBufLen,
				portOutAddr: portOutAddr
			);
		}
		if { Process:isWindows } then {
			return Socket:winAbi:udpRecvFrom(
				fd: fd,
				dstAddr: dstAddr,
				maxBytes: maxBytes,
				hostBuf: hostBuf,
				hostBufLen: hostBufLen,
				portOutAddr: portOutAddr
			);
		}
		return base:sysinternal:Socket:pal_udp_recvfrom(
			fd: fd,
			dst_addr: dstAddr,
			max_bytes: maxBytes,
			host_buf: hostBuf,
			host_buf_len: hostBufLen,
			port_out_addr: portOutAddr
		);
	}

	## Computes/returns raw poll (`Int`) from [fd], [mode], [timeoutMs].
	held Function of Int is rawPoll(Int is fd, Int is mode, Int is timeoutMs){
		if { Process:isMacOs } then { return Socket:macAbi:poll(fd: fd, mode: mode, timeoutMs: timeoutMs); }
		if { Process:isWindows } then { return Socket:winAbi:poll(fd: fd, mode: mode, timeoutMs: timeoutMs); }
		return base:sysinternal:Socket:socket_poll(fd: fd, mode: mode, timeout_ms: timeoutMs);
	}

	## Computes/returns raw set timeout (`Int`) from [fd], [timeoutMs].
	held Function of Int is rawSetTimeout(Int is fd, Int is timeoutMs){
		if { Process:isMacOs } then { return Socket:macAbi:setTimeout(fd: fd, timeoutMs: timeoutMs); }
		if { Process:isWindows } then { return Socket:winAbi:setTimeout(fd: fd, timeoutMs: timeoutMs); }
		return base:sysinternal:Socket:socket_set_timeout(fd: fd, timeout_ms: timeoutMs);
	}

	## Computes/returns raw close (`Int`) from [fd].
	held Function of Int is rawClose(Int is fd){
		if { Process:isMacOs } then { return Socket:macAbi:close(fd: fd); }
		if { Process:isWindows } then { return Socket:winAbi:close(fd: fd); }
		return base:sysinternal:Socket:socket_close(fd: fd);
	}
}
