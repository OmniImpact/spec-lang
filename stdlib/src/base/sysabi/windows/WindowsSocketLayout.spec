#! Package base:sysabi:windows
#! Template-filled from Windows Winsock2 headers by `bin/specbind` (do not hand-edit offsets).

Class is WindowsSocketLayout{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	# --- Enum & macro constants ---
	held Int is AF_INET: 2;
	held Int is AF_INET6: 23;
	held Int is AF_UNSPEC: 0;
	held Int is SOCK_STREAM: 1;
	held Int is SOCK_DGRAM: 2;
	held Int is IPPROTO_TCP: 6;
	held Int is IPPROTO_UDP: 17;
	held Int is SOL_SOCKET: 65535;
	held Int is SO_REUSEADDR: 4;
	held Int is SO_RCVTIMEO: 4102;
	held Int is SO_SNDTIMEO: 4101;
	held Int is SO_ERROR: 4103;
	held Int is FIONBIO: 2147772030;
	held Int is POLLIN: 768;
	held Int is POLLOUT: 16;
	held Int is POLLERR: 1;
	held Int is POLLHUP: 2;
	held Int is WSAEWOULDBLOCK: 10035;
	held Int is WSAEINPROGRESS: 10036;
	held Int is WSAETIMEDOUT: 10060;
	held Int is AI_PASSIVE: 1;
	held Int is INVALID_SOCKET: -1;
	held Int is SOCKET_ERROR: -1;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_WSADATA: 408;
	held Int is SIZE_SOCKADDR_IN: 16;
	held Int is SIZE_SOCKADDR_IN6: 28;
	held Int is SIZE_SOCKADDR_STORAGE: 128;
	held Int is SIZE_ADDRINFO: 48;
	held Int is SIZE_WSAPOLLFD: 16;
	held Int is OFF_WSAPOLLFD_FD: 0;
	held Int is OFF_WSAPOLLFD_EVENTS: 8;
	held Int is OFF_WSAPOLLFD_REVENTS: 10;
	held Int is OFF_ADDRINFO_AI_FLAGS: 0;
	held Int is OFF_ADDRINFO_AI_FAMILY: 4;
	held Int is OFF_ADDRINFO_AI_SOCKTYPE: 8;
	held Int is OFF_ADDRINFO_AI_PROTOCOL: 12;
	held Int is OFF_ADDRINFO_AI_ADDRLEN: 16;
	held Int is OFF_ADDRINFO_AI_ADDR: 32;
	held Int is OFF_ADDRINFO_AI_NEXT: 40;
	held Int is OFF_SOCKADDR_IN_SIN_FAMILY: 0;
	held Int is OFF_SOCKADDR_IN_SIN_PORT: 2;
	held Int is OFF_SOCKADDR_IN_SIN_ADDR: 4;
	held Int is OFF_SOCKADDR_IN6_SIN6_FAMILY: 0;
	held Int is OFF_SOCKADDR_IN6_SIN6_PORT: 2;
	held Int is OFF_SOCKADDR_IN6_SIN6_ADDR: 8;

	# --- Dynamic symbol names ---
	held String is SYM_WSASTARTUP: 'WSAStartup';
	held String is SYM_WSAGETLASTERROR: 'WSAGetLastError';
	held String is SYM_SOCKET: 'socket';
	held String is SYM_BIND: 'bind';
	held String is SYM_LISTEN: 'listen';
	held String is SYM_ACCEPT: 'accept';
	held String is SYM_CONNECT: 'connect';
	held String is SYM_SEND: 'send';
	held String is SYM_RECV: 'recv';
	held String is SYM_SENDTO: 'sendto';
	held String is SYM_RECVFROM: 'recvfrom';
	held String is SYM_SETSOCKOPT: 'setsockopt';
	held String is SYM_GETSOCKOPT: 'getsockopt';
	held String is SYM_GETSOCKNAME: 'getsockname';
	held String is SYM_GETADDRINFO: 'getaddrinfo';
	held String is SYM_FREEADDRINFO: 'freeaddrinfo';
	held String is SYM_GETNAMEINFO: 'getnameinfo';
	held String is SYM_WSAPOLL: 'WSAPoll';
	held String is SYM_CLOSESOCKET: 'closesocket';
	held String is SYM_IOCTLSOCKET: 'ioctlsocket';
	held String is SYM_HTONS: 'htons';
	held String is SYM_NTOHS: 'ntohs';
}
