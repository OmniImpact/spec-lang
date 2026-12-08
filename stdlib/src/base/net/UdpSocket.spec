#! Package base:net
#! UDP datagram socket over `base:net:Socket` floor wrappers.

Class is UdpSocket{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'net', [NetError, Socket, UdpPacket]],
		['base', 'struct', List],
		['base', 'sys', as Mem()]
	];

	local Int is descriptor: -1;
	local Boolean is isClosed: true;

	local Function of Int is cstrAddr(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		if { sAddr == 0 || Mem:loadI64(ptr: sAddr, byteOffset: 8) == 0 } then {
			return 0;
		}
		return Mem:loadI64(ptr: sAddr, byteOffset: 0);
	}

	local Function of SpecError of NetError is lastError(NetError is kind){
		local Int is errPtr: Socket:rawLastError();
		local String is msg: 'UDP socket error';
		if { errPtr != 0 } then {
			local Int is n: 0;
			while { Mem:loadByte(ptr: errPtr, byteOffset: n) != 0 } { n: n + 1; }
			if { n > 0 } then { msg: Mem:strFromBytes(srcAddr: errPtr, len: n); }
		}
		return SpecError(kind: kind, description: msg);
	}

	## Binds a UDP socket to [host]:[port] (`port: 0` requests an ephemeral OS port),
	## returning `Result[UdpSocket, NetError]`.
	Function of Result[UdpSocket, NetError] is bindResult(
		String is host: '0.0.0.0',
		Int is port: 0
	){
		local UdpSocket is s: ();
		local Int is fd: Socket:rawUdpBind(hostCstr: s:cstrAddr(s: host), port: port);
		if { fd < 0 } then {
			return Result:Err(error: s:lastError(kind: NetError:LISTEN_FAILED));
		}
		s:descriptor: fd;
		s:isClosed: false;
		return Result:Ok(value: s);
	}

	## Binds a UDP socket to [host]:[port], returning a closed socket on failure.
	Function of UdpSocket is bind(
		String is host: '0.0.0.0',
		Int is port: 0
	){
		return bindResult(host: host, port: port):unwrapOr(default: UdpSocket());
	}

	## Returns the local bound port (useful after `bind(port: 0)`), or -1 if closed.
	Function of Int is localPort(){
		if { isClosed } then { return -1; }
		return Socket:rawLocalPort(fd: descriptor);
	}

	## Sends raw bytes [data] to [host]:[port], returning `Result[Int, NetError]`.
	Function of Result[Int, NetError] is sendToResult(
		String is host,
		Int is port,
		List of Byte is data
	){
		if { isClosed } then {
			return Result:Err(error: SpecError(kind: NetError:IO_ERROR, description: 'UDP socket is closed'));
		}
		local Int is len: data:length();
		if { len <= 0 } then { return Result:Ok(value: 0); }
		local Int is sent: Socket:rawUdpSendTo(fd: descriptor, hostCstr: cstrAddr(s: host), port: port, dataAddr: data:rawDataAddr(), len: len);
		if { sent < 0 } then {
			return Result:Err(error: lastError(kind: NetError:IO_ERROR));
		}
		return Result:Ok(value: sent);
	}

	## Sends raw bytes [data] to [host]:[port], returning bytes sent or -1 on error.
	Function of Int is sendTo(
		String is host,
		Int is port,
		List of Byte is data
	){
		return sendToResult(host: host, port: port, data: data):unwrapOr(default: -1);
	}

	## Sends UTF-8 [text] to [host]:[port], returning `Result[Int, NetError]`.
	Function of Result[Int, NetError] is sendStringToResult(
		String is host,
		Int is port,
		String is text
	){
		if { isClosed } then {
			return Result:Err(error: SpecError(kind: NetError:IO_ERROR, description: 'UDP socket is closed'));
		}
		local Int is sAddr: Mem:objToAddr(obj: text);
		if { sAddr == 0 } then { return Result:Ok(value: 0); }
		local Int is dataPtr: Mem:loadI64(ptr: sAddr, byteOffset: 0);
		local Int is len: Mem:loadI64(ptr: sAddr, byteOffset: 8);
		if { len <= 0 } then { return Result:Ok(value: 0); }
		local Int is sent: Socket:rawUdpSendTo(fd: descriptor, hostCstr: cstrAddr(s: host), port: port, dataAddr: dataPtr, len: len);
		if { sent < 0 } then {
			return Result:Err(error: lastError(kind: NetError:IO_ERROR));
		}
		return Result:Ok(value: sent);
	}

	## Sends UTF-8 [text] to [host]:[port], returning bytes sent or -1 on error.
	Function of Int is sendStringTo(
		String is host,
		Int is port,
		String is text
	){
		return sendStringToResult(host: host, port: port, text: text):unwrapOr(default: -1);
	}

	## Receives up to [maxBytes] into a [UdpPacket] with peer `host` and `port`,
	## returning `Result[UdpPacket, NetError]`.
	Function of Result[UdpPacket, NetError] is receiveFromResult(Int is maxBytes: 4096){
		if { isClosed } then {
			return Result:Err(error: SpecError(kind: NetError:IO_ERROR, description: 'UDP socket is closed'));
		}
		local Int is cap: if({ maxBytes > 0 }, { maxBytes }, { 4096 });
		local Int is dataPtr: Mem:alloc(bytes: cap);
		local Int is hostBuf: Mem:alloc(bytes: 64);
		local Int is portBox: Mem:alloc(bytes: 8);
		Mem:storeI64(ptr: portBox, byteOffset: 0, val: 0);
		local Int is n: Socket:rawUdpRecvFrom(fd: descriptor, dstAddr: dataPtr, maxBytes: cap, hostBuf: hostBuf, hostBufLen: 64, portOutAddr: portBox);
		local Int is peerPort: Mem:loadI64(ptr: portBox, byteOffset: 0);
		local String is peerHost: '';
		if { n >= 0 } then {
			local Int is hLen: 0;
			while { hLen < 63 && Mem:loadByte(ptr: hostBuf, byteOffset: hLen) != 0 } { hLen: hLen + 1; }
			if { hLen > 0 } then { peerHost: Mem:strFromBytes(srcAddr: hostBuf, len: hLen); }
		}
		Mem:free(ptr: hostBuf);
		Mem:free(ptr: portBox);
		if { n < 0 } then {
			Mem:free(ptr: dataPtr);
			return Result:Err(error: lastError(kind: NetError:IO_ERROR));
		}
		local List of Byte is payload;
		payload:adoptRawBuffer(dataPtr: dataPtr, length: n, capacity: cap);
		return Result:Ok(value: UdpPacket(data: payload, host: peerHost, port: peerPort, length: n));
	}

	## Receives up to [maxBytes] into a [UdpPacket] with peer `host` and `port`,
	## returning an empty packet (`length == -1`) on error.
	Function of UdpPacket is receiveFrom(Int is maxBytes: 4096){
		local List of Byte is empty;
		return receiveFromResult(maxBytes: maxBytes):unwrapOr(default: UdpPacket(data: empty, host: '', port: 0, length: -1));
	}

	## Performs poll ([mode], [timeoutMs]), returning `true` on success.
	Function of Boolean is poll(Int is mode: 1, Int is timeoutMs: 0){
		if { isClosed } then { return false; }
		return Socket:rawPoll(fd: descriptor, mode: mode, timeoutMs: timeoutMs) == 1;
	}

	## Sets timeout using [timeoutMs].
	Function of Boolean is setTimeout(Int is timeoutMs){
		if { isClosed } then { return false; }
		return Socket:rawSetTimeout(fd: descriptor, timeoutMs: timeoutMs) == 0;
	}

	## Executes close.
	Function is close(){
		if { !isClosed } then {
			Socket:rawClose(fd: descriptor);
			isClosed: true;
			descriptor: -1;
		}
	}

	## Returns `true` when is open.
	Function of Boolean is isOpen(){
		return !isClosed;
	}
}
