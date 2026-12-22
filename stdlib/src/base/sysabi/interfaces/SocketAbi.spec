#! Package base:sysabi:interfaces
#! Platform-neutral OS ABI contract for TCP/UDP sockets (`base:net:Socket`).

Interface is SocketAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Connects to [hostCstr]:[port] via TCP with optional [timeoutMs]. Returns socket descriptor or `-1`.
	Function of Int is tcpConnect(Int is hostCstr, Int is port, Int is timeoutMs);

	## Binds and listens for TCP connections on [hostCstr]:[port] with [backlog]. Returns socket descriptor or `-1`.
	Function of Int is tcpListen(Int is hostCstr, Int is port, Int is backlog);

	## Accepts an incoming connection on listening socket [fd]. Returns client descriptor or `-1`.
	Function of Int is accept(Int is fd);

	## Sends up to [len] bytes at [dataAddr] over [fd]. Returns bytes sent or `-1`.
	Function of Int is send(Int is fd, Int is dataAddr, Int is len);

	## Receives up to [maxBytes] into [dstAddr] from [fd]. Returns bytes received, `0` on EOF, or `-1`.
	Function of Int is recv(Int is fd, Int is dstAddr, Int is maxBytes);

	## Closes socket descriptor [fd]. Returns `0`.
	Function of Int is close(Int is fd);

	## Polls [fd] for readiness ([mode]: 1=read, 2=write, 3=both) within [timeoutMs]. Returns `1`, `0`, or `-1`.
	Function of Int is poll(Int is fd, Int is mode, Int is timeoutMs);

	## Configures send and receive timeouts on [fd] in milliseconds. Returns `0` or `-1`.
	Function of Int is setTimeout(Int is fd, Int is timeoutMs);

	## Returns the local bound port of [fd], or `-1` on error.
	Function of Int is localPort(Int is fd);

	## Binds a UDP socket on [hostCstr]:[port] (`0` for ephemeral). Returns socket descriptor or `-1`.
	Function of Int is udpBind(Int is hostCstr, Int is port);

	## Sends a UDP datagram of [len] bytes at [dataAddr] to [hostCstr]:[port]. Returns bytes sent or `-1`.
	Function of Int is udpSendTo(Int is fd, Int is hostCstr, Int is port, Int is dataAddr, Int is len);

	## Receives a UDP datagram into [dstAddr], writing peer host into [hostBuf] and port into [portOutAddr].
	Function of Int is udpRecvFrom(Int is fd, Int is dstAddr, Int is maxBytes, Int is hostBuf, Int is hostBufLen, Int is portOutAddr);

	## Returns a C-string pointer describing the current thread's last socket error, or `0`.
	Function of Int is lastErrorCstr();
}
