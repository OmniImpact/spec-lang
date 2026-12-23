#! Package base:sysabi:linux
#! Template-filled from Linux glibc socket/netdb/poll headers by `bin/specbind` (do not hand-edit offsets).

Class is LinuxSocketLayout{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	# --- Enum & macro constants ---
	held Int is AF_UNSPEC: 0;
	held Int is AF_INET: 2;
	held Int is AF_INET6: 10;
	held Int is SOCK_STREAM: 1;
	held Int is SOCK_DGRAM: 2;
	held Int is AI_PASSIVE: 1;
	held Int is SOL_SOCKET: 1;
	held Int is SO_REUSEADDR: 2;
	held Int is SO_RCVTIMEO: 20;
	held Int is SO_SNDTIMEO: 21;
	held Int is MSG_NOSIGNAL: 16384;
	held Int is POLLIN: 1;
	held Int is POLLOUT: 4;
	held Int is EINTR: 4;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_ADDRINFO: 48;
	held Int is SIZE_POLLFD: 8;
	held Int is SIZE_TIMEVAL: 16;
	held Int is SIZE_SOCKADDR_STORAGE: 128;
	held Int is SIZE_SOCKADDR_IN: 16;
	held Int is SIZE_SOCKADDR_IN6: 28;
	held Int is OFF_ADDRINFO_AI_FLAGS: 0;
	held Int is OFF_ADDRINFO_AI_FAMILY: 4;
	held Int is OFF_ADDRINFO_AI_SOCKTYPE: 8;
	held Int is OFF_ADDRINFO_AI_PROTOCOL: 12;
	held Int is OFF_ADDRINFO_AI_ADDRLEN: 16;
	held Int is OFF_ADDRINFO_AI_ADDR: 24;
	held Int is OFF_ADDRINFO_AI_NEXT: 40;
	held Int is OFF_POLLFD_FD: 0;
	held Int is OFF_POLLFD_EVENTS: 4;
	held Int is OFF_POLLFD_REVENTS: 6;
	held Int is OFF_SOCKADDR_IN_SIN_PORT: 2;
	held Int is OFF_SOCKADDR_IN_SIN_ADDR: 4;
	held Int is OFF_SOCKADDR_IN6_SIN6_PORT: 2;
	held Int is OFF_SOCKADDR_IN6_SIN6_ADDR: 8;
	held Int is OFF_SOCKADDR_STORAGE_SS_FAMILY: 0;
	held Int is OFF_TIMEVAL_TV_SEC: 0;
	held Int is OFF_TIMEVAL_TV_USEC: 8;

	# --- Dynamic symbol names ---
	held String is SYM_GETADDRINFO: 'getaddrinfo';
	held String is SYM_FREEADDRINFO: 'freeaddrinfo';
	held String is SYM_GAI_STRERROR: 'gai_strerror';
	held String is SYM_SOCKET: 'socket';
	held String is SYM_SETSOCKOPT: 'setsockopt';
	held String is SYM_CONNECT: 'connect';
	held String is SYM_BIND: 'bind';
	held String is SYM_LISTEN: 'listen';
	held String is SYM_ACCEPT: 'accept';
	held String is SYM_SEND: 'send';
	held String is SYM_RECV: 'recv';
	held String is SYM_SENDTO: 'sendto';
	held String is SYM_RECVFROM: 'recvfrom';
	held String is SYM_POLL: 'poll';
	held String is SYM_GETSOCKNAME: 'getsockname';
	held String is SYM_INET_NTOP: 'inet_ntop';
	held String is SYM_CLOSE: 'close';
	held String is SYM_STRERROR: 'strerror';
}
