#if defined(__APPLE__)
// macOS uses pure-Spec MacOsSocketAbi (base:sysabi:macos) via libSystem.B.dylib.
// These stubs satisfy linker references from non-macOS branches in base:net:Socket
// until Linux and Windows port off the C PAL.
long long spec_pal_tcp_connect(long long h, long long p, long long t) { (void)h; (void)p; (void)t; abort(); }
long long spec_pal_tcp_listen(long long h, long long p, long long b) { (void)h; (void)p; (void)b; abort(); }
long long spec_pal_socket_accept(long long fd) { (void)fd; abort(); }
long long spec_pal_socket_send(long long fd, long long d, long long l) { (void)fd; (void)d; (void)l; abort(); }
long long spec_pal_socket_recv(long long fd, long long d, long long m) { (void)fd; (void)d; (void)m; abort(); }
long long spec_socket_close(long long fd) { (void)fd; abort(); }
long long spec_socket_poll(long long fd, long long m, long long t) { (void)fd; (void)m; (void)t; abort(); }
long long spec_socket_set_timeout(long long fd, long long t) { (void)fd; (void)t; abort(); }
long long spec_pal_socket_local_port(long long fd) { (void)fd; abort(); }
long long spec_pal_udp_bind(long long h, long long p) { (void)h; (void)p; abort(); }
long long spec_pal_udp_sendto(long long fd, long long h, long long p, long long d, long long l) { (void)fd; (void)h; (void)p; (void)d; (void)l; abort(); }
long long spec_pal_udp_recvfrom(long long fd, long long d, long long m, long long hb, long long hbl, long long po) { (void)fd; (void)d; (void)m; (void)hb; (void)hbl; (void)po; abort(); }
#else
static inline void _spec_set_sock_error(const char* msg) {
    spec_os_set_error(-1, msg ? msg : "Socket error");
}

#if defined(_WIN32)
static void _spec_ensure_winsock(void) {
    static bool init = false;
    if (!init) {
        WSADATA wsa;
        WSAStartup(MAKEWORD(2, 2), &wsa);
        init = true;
    }
}

static inline void _spec_set_last_os_sock_error(const char* fallback) {
    int err = WSAGetLastError();
    if (err != 0) {
        char _ebuf[128];
        snprintf(_ebuf, sizeof(_ebuf), "Socket error: WSA error %d", err);
        spec_os_set_error(err, _ebuf);
        return;
    }
    _spec_set_sock_error(fallback ? fallback : "Socket error");
}

long long spec_pal_tcp_connect(long long host_cstr, long long port, long long timeout_ms) {
    const char* h = (const char*)(intptr_t)host_cstr;
    if (!h || !*h || port <= 0 || port > 65535) {
        _spec_set_sock_error("Socket error: Invalid host or port");
        return -1;
    }
    _spec_ensure_winsock();
    char port_str[16];
    snprintf(port_str, sizeof(port_str), "%lld", port);

    struct addrinfo hints, *res = NULL, *rp = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;

    int gai_rc = getaddrinfo(h, port_str, &hints, &res);
    if (gai_rc != 0 || !res) {
        char _ebuf[128];
        snprintf(_ebuf, sizeof(_ebuf), "Socket error: getaddrinfo failed (%d)", gai_rc);
        spec_os_set_error(gai_rc, _ebuf);
        return -1;
    }

    long long sock_fd = -1;
    int last_err = 0;
    for (rp = res; rp != NULL; rp = rp->ai_next) {
        SOCKET s = socket(rp->ai_family, rp->ai_socktype, rp->ai_protocol);
        if (s == INVALID_SOCKET) { last_err = WSAGetLastError(); continue; }
        if (timeout_ms > 0) {
            DWORD tv = (DWORD)timeout_ms;
            setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&tv, sizeof(tv));
            setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, (const char*)&tv, sizeof(tv));
        }
        if (connect(s, rp->ai_addr, (int)rp->ai_addrlen) == 0) {
            sock_fd = (long long)s;
            break;
        }
        last_err = WSAGetLastError();
        closesocket(s);
    }
    freeaddrinfo(res);
    if (sock_fd < 0) {
        char _ebuf[128];
        snprintf(_ebuf, sizeof(_ebuf), "Socket error: WSA error %d", last_err);
        spec_os_set_error(last_err, _ebuf);
    }
    return sock_fd;
}

long long spec_pal_tcp_listen(long long host_cstr, long long port, long long backlog) {
    if (port < 0 || port > 65535) {
        _spec_set_sock_error("Socket error: Invalid port");
        return -1;
    }
    _spec_ensure_winsock();
    char port_str[16];
    snprintf(port_str, sizeof(port_str), "%lld", port);
    const char* h = (const char*)(intptr_t)host_cstr;
    if (h && !*h) h = NULL;

    struct addrinfo hints, *res = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    hints.ai_flags = AI_PASSIVE;

    int gai_rc = getaddrinfo(h, port_str, &hints, &res);
    if (gai_rc != 0 || !res) {
        char _ebuf[128];
        snprintf(_ebuf, sizeof(_ebuf), "Socket error: getaddrinfo failed (%d)", gai_rc);
        spec_os_set_error(gai_rc, _ebuf);
        return -1;
    }

    SOCKET s = socket(res->ai_family, res->ai_socktype, res->ai_protocol);
    if (s == INVALID_SOCKET) { _spec_set_last_os_sock_error("Socket error: socket() failed"); freeaddrinfo(res); return -1; }
    BOOL opt = TRUE;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, (const char*)&opt, sizeof(opt));
    if (bind(s, res->ai_addr, (int)res->ai_addrlen) != 0 || listen(s, backlog > 0 ? (int)backlog : 128) != 0) {
        _spec_set_last_os_sock_error("Socket error: bind/listen failed");
        closesocket(s);
        freeaddrinfo(res);
        return -1;
    }
    freeaddrinfo(res);
    return (long long)s;
}

long long spec_pal_socket_accept(long long fd) {
    if (fd < 0) {
        _spec_set_sock_error("Socket error: Socket is closed or invalid");
        return -1;
    }
    SOCKET s = accept((SOCKET)fd, NULL, NULL);
    if (s == INVALID_SOCKET) {
        _spec_set_last_os_sock_error("Socket error: accept() failed");
        return -1;
    }
    return (long long)s;
}

long long spec_pal_socket_send(long long fd, long long data_addr, long long len) {
    if (fd < 0) {
        _spec_set_sock_error("Socket error: Socket is closed or invalid");
        return -1;
    }
    if (!data_addr || len <= 0) return 0;
    const void* ptr = (const void*)(intptr_t)data_addr;
    int n = send((SOCKET)fd, (const char*)ptr, (int)len, 0);
    if (n == SOCKET_ERROR) {
        _spec_set_last_os_sock_error("Socket error: send() failed");
        return -1;
    }
    return (long long)n;
}

long long spec_pal_socket_recv(long long fd, long long dst_addr, long long max_bytes) {
    if (fd < 0) {
        _spec_set_sock_error("Socket error: Socket is closed or invalid");
        return -1;
    }
    if (!dst_addr || max_bytes <= 0) return 0;
    void* ptr = (void*)(intptr_t)dst_addr;
    int n = recv((SOCKET)fd, (char*)ptr, (int)max_bytes, 0);
    if (n < 0) {
        _spec_set_last_os_sock_error("Socket error: recv() failed");
        return -1;
    }
    return (long long)n;
}

long long spec_socket_close(long long fd) {
    if (fd < 0) return 0;
    closesocket((SOCKET)fd);
    return 0;
}

long long spec_socket_poll(long long fd, long long mode, long long timeout_ms) {
    if (fd < 0) return -1;
    WSAPOLLFD pfd;
    pfd.fd = (SOCKET)fd;
    pfd.events = 0;
    if (mode & 1) pfd.events |= POLLIN;
    if (mode & 2) pfd.events |= POLLOUT;
    pfd.revents = 0;
    int ret = WSAPoll(&pfd, 1, (INT)timeout_ms);
    if (ret > 0) return (pfd.revents & (POLLIN | POLLOUT)) ? 1 : 0;
    return (ret == 0) ? 0 : -1;
}

long long spec_socket_set_timeout(long long fd, long long timeout_ms) {
    if (fd < 0) return -1;
    DWORD tv = (timeout_ms > 0) ? (DWORD)timeout_ms : 0;
    setsockopt((SOCKET)fd, SOL_SOCKET, SO_RCVTIMEO, (const char*)&tv, sizeof(tv));
    setsockopt((SOCKET)fd, SOL_SOCKET, SO_SNDTIMEO, (const char*)&tv, sizeof(tv));
    return 0;
}

long long spec_pal_socket_local_port(long long fd) {
    if (fd < 0) return -1;
    struct sockaddr_storage ss;
    int slen = (int)sizeof(ss);
    if (getsockname((SOCKET)fd, (struct sockaddr*)&ss, &slen) != 0) {
        _spec_set_last_os_sock_error("Socket error: getsockname() failed");
        return -1;
    }
    if (ss.ss_family == AF_INET) return (long long)ntohs(((struct sockaddr_in*)&ss)->sin_port);
    if (ss.ss_family == AF_INET6) return (long long)ntohs(((struct sockaddr_in6*)&ss)->sin6_port);
    return -1;
}

long long spec_pal_udp_bind(long long host_cstr, long long port) {
    if (port < 0 || port > 65535) {
        _spec_set_sock_error("Socket error: Invalid port");
        return -1;
    }
    _spec_ensure_winsock();
    char port_str[16];
    snprintf(port_str, sizeof(port_str), "%lld", port);
    const char* h = (const char*)(intptr_t)host_cstr;
    if (h && !*h) h = NULL;
    struct addrinfo hints, *res = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_DGRAM;
    hints.ai_flags = AI_PASSIVE;
    int gai_rc = getaddrinfo(h, port_str, &hints, &res);
    if (gai_rc != 0 || !res) {
        char _ebuf[128];
        snprintf(_ebuf, sizeof(_ebuf), "Socket error: getaddrinfo failed (%d)", gai_rc);
        spec_os_set_error(gai_rc, _ebuf);
        return -1;
    }
    SOCKET s = socket(res->ai_family, res->ai_socktype, res->ai_protocol);
    if (s == INVALID_SOCKET) { _spec_set_last_os_sock_error("Socket error: socket() failed"); freeaddrinfo(res); return -1; }
    BOOL opt = TRUE;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, (const char*)&opt, sizeof(opt));
    if (bind(s, res->ai_addr, (int)res->ai_addrlen) != 0) {
        _spec_set_last_os_sock_error("Socket error: bind() failed");
        closesocket(s);
        freeaddrinfo(res);
        return -1;
    }
    freeaddrinfo(res);
    return (long long)s;
}

long long spec_pal_udp_sendto(long long fd, long long host_cstr, long long port, long long data_addr, long long len) {
    if (fd < 0 || !host_cstr || port <= 0 || port > 65535) {
        _spec_set_sock_error("Socket error: Invalid UDP sendto arguments");
        return -1;
    }
    if (!data_addr || len <= 0) return 0;
    char port_str[16];
    snprintf(port_str, sizeof(port_str), "%lld", port);
    struct addrinfo hints, *res = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_DGRAM;
    int gai_rc = getaddrinfo((const char*)(intptr_t)host_cstr, port_str, &hints, &res);
    if (gai_rc != 0 || !res) {
        char _ebuf[128];
        snprintf(_ebuf, sizeof(_ebuf), "Socket error: getaddrinfo failed (%d)", gai_rc);
        spec_os_set_error(gai_rc, _ebuf);
        return -1;
    }
    int n = sendto((SOCKET)fd, (const char*)(intptr_t)data_addr, (int)len, 0, res->ai_addr, (int)res->ai_addrlen);
    freeaddrinfo(res);
    if (n == SOCKET_ERROR) {
        _spec_set_last_os_sock_error("Socket error: sendto() failed");
        return -1;
    }
    return (long long)n;
}

long long spec_pal_udp_recvfrom(long long fd, long long dst_addr, long long max_bytes, long long host_buf, long long host_buf_len, long long port_out_addr) {
    if (fd < 0 || !dst_addr || max_bytes <= 0) return -1;
    struct sockaddr_storage ss;
    int slen = (int)sizeof(ss);
    int n = recvfrom((SOCKET)fd, (char*)(intptr_t)dst_addr, (int)max_bytes, 0, (struct sockaddr*)&ss, &slen);
    if (n < 0) {
        _spec_set_last_os_sock_error("Socket error: recvfrom() failed");
        return -1;
    }
    long long peer_port = 0;
    if (host_buf && host_buf_len > 0) {
        char* hb = (char*)(intptr_t)host_buf;
        hb[0] = '\0';
        if (ss.ss_family == AF_INET) {
            struct sockaddr_in* sin = (struct sockaddr_in*)&ss;
            inet_ntop(AF_INET, &sin->sin_addr, hb, (size_t)host_buf_len);
            peer_port = (long long)ntohs(sin->sin_port);
        } else if (ss.ss_family == AF_INET6) {
            struct sockaddr_in6* sin6 = (struct sockaddr_in6*)&ss;
            inet_ntop(AF_INET6, &sin6->sin6_addr, hb, (size_t)host_buf_len);
            peer_port = (long long)ntohs(sin6->sin6_port);
        }
    }
    if (port_out_addr) *(long long*)(intptr_t)port_out_addr = peer_port;
    return (long long)n;
}
#else
static inline void _spec_set_last_os_sock_error(const char* fallback) {
    if (errno != 0) {
        _spec_set_sock_error(strerror(errno));
        return;
    }
    _spec_set_sock_error(fallback ? fallback : "Socket error");
}

long long spec_pal_tcp_connect(long long host_cstr, long long port, long long timeout_ms) {
    const char* h = (const char*)(intptr_t)host_cstr;
    if (!h || !*h || port <= 0 || port > 65535) {
        _spec_set_sock_error("Socket error: Invalid host or port");
        return -1;
    }
    char port_str[16];
    snprintf(port_str, sizeof(port_str), "%lld", port);

    struct addrinfo hints, *res = NULL, *rp = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;

    int gai_rc = getaddrinfo(h, port_str, &hints, &res);
    if (gai_rc != 0 || !res) {
        _spec_set_sock_error(gai_strerror(gai_rc));
        return -1;
    }

    long long sock_fd = -1;
    int last_err = 0;
    for (rp = res; rp != NULL; rp = rp->ai_next) {
        int s = socket(rp->ai_family, rp->ai_socktype, rp->ai_protocol);
        if (s < 0) { last_err = errno; continue; }
        if (timeout_ms > 0) {
            struct timeval tv;
            tv.tv_sec = timeout_ms / 1000;
            tv.tv_usec = (timeout_ms % 1000) * 1000;
            setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, (const void*)&tv, sizeof(tv));
            setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, (const void*)&tv, sizeof(tv));
        }
        if (connect(s, rp->ai_addr, rp->ai_addrlen) == 0) {
            sock_fd = (long long)s;
            break;
        }
        last_err = errno;
        close(s);
    }
    freeaddrinfo(res);
    if (sock_fd < 0) {
        _spec_set_sock_error(last_err != 0 ? strerror(last_err) : "Socket error: Connection failed");
    }
    return sock_fd;
}

long long spec_pal_tcp_listen(long long host_cstr, long long port, long long backlog) {
    if (port < 0 || port > 65535) {
        _spec_set_sock_error("Socket error: Invalid port");
        return -1;
    }
    char port_str[16];
    snprintf(port_str, sizeof(port_str), "%lld", port);
    const char* h = (const char*)(intptr_t)host_cstr;
    if (h && !*h) h = NULL;

    struct addrinfo hints, *res = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    hints.ai_flags = AI_PASSIVE;

    int gai_rc = getaddrinfo(h, port_str, &hints, &res);
    if (gai_rc != 0 || !res) {
        _spec_set_sock_error(gai_strerror(gai_rc));
        return -1;
    }

    int s = socket(res->ai_family, res->ai_socktype, res->ai_protocol);
    if (s < 0) { _spec_set_last_os_sock_error("Socket error: socket() failed"); freeaddrinfo(res); return -1; }
    int opt = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));
    if (bind(s, res->ai_addr, res->ai_addrlen) != 0 || listen(s, backlog > 0 ? (int)backlog : 128) != 0) {
        _spec_set_last_os_sock_error("Socket error: bind/listen failed");
        close(s);
        freeaddrinfo(res);
        return -1;
    }
    freeaddrinfo(res);
    return (long long)s;
}

long long spec_pal_socket_accept(long long fd) {
    if (fd < 0) {
        _spec_set_sock_error("Socket error: Socket is closed or invalid");
        return -1;
    }
    int s;
    do {
        s = accept((int)fd, NULL, NULL);
    } while (s < 0 && errno == EINTR);
    if (s < 0) {
        _spec_set_last_os_sock_error("Socket error: accept() failed");
    }
    return (long long)s;
}

long long spec_pal_socket_send(long long fd, long long data_addr, long long len) {
    if (fd < 0) {
        _spec_set_sock_error("Socket error: Socket is closed or invalid");
        return -1;
    }
    if (!data_addr || len <= 0) return 0;
    const void* ptr = (const void*)(intptr_t)data_addr;
#ifdef MSG_NOSIGNAL
    int flags = MSG_NOSIGNAL;
#else
    int flags = 0;
#endif
    ssize_t n;
    do {
        n = send((int)fd, ptr, (size_t)len, flags);
    } while (n < 0 && errno == EINTR);
    if (n < 0) {
        _spec_set_last_os_sock_error("Socket error: send() failed");
        return -1;
    }
    return (long long)n;
}

long long spec_pal_socket_recv(long long fd, long long dst_addr, long long max_bytes) {
    if (fd < 0) {
        _spec_set_sock_error("Socket error: Socket is closed or invalid");
        return -1;
    }
    if (!dst_addr || max_bytes <= 0) return 0;
    void* ptr = (void*)(intptr_t)dst_addr;
    ssize_t n;
    do {
        n = recv((int)fd, ptr, (size_t)max_bytes, 0);
    } while (n < 0 && errno == EINTR);
    if (n < 0) {
        _spec_set_last_os_sock_error("Socket error: recv() failed");
        return -1;
    }
    return (long long)n;
}

long long spec_socket_close(long long fd) {
    if (fd < 0) return 0;
    close((int)fd);
    return 0;
}

long long spec_socket_poll(long long fd, long long mode, long long timeout_ms) {
    if (fd < 0) return -1;
    struct pollfd pfd;
    pfd.fd = (int)fd;
    pfd.events = 0;
    if (mode & 1) pfd.events |= POLLIN;
    if (mode & 2) pfd.events |= POLLOUT;
    pfd.revents = 0;
    int ret = poll(&pfd, 1, (int)timeout_ms);
    if (ret > 0) return (pfd.revents & (POLLIN | POLLOUT)) ? 1 : 0;
    if (ret < 0 && errno == EINTR) return 0;
    return (ret == 0) ? 0 : -1;
}

long long spec_socket_set_timeout(long long fd, long long timeout_ms) {
    if (fd < 0) return -1;
    struct timeval tv;
    tv.tv_sec = timeout_ms / 1000;
    tv.tv_usec = (timeout_ms % 1000) * 1000;
    setsockopt((int)fd, SOL_SOCKET, SO_RCVTIMEO, (const void*)&tv, sizeof(tv));
    setsockopt((int)fd, SOL_SOCKET, SO_SNDTIMEO, (const void*)&tv, sizeof(tv));
    return 0;
}

long long spec_pal_socket_local_port(long long fd) {
    if (fd < 0) return -1;
    struct sockaddr_storage ss;
    socklen_t slen = sizeof(ss);
    if (getsockname((int)fd, (struct sockaddr*)&ss, &slen) != 0) {
        _spec_set_last_os_sock_error("Socket error: getsockname() failed");
        return -1;
    }
    if (ss.ss_family == AF_INET) return (long long)ntohs(((struct sockaddr_in*)&ss)->sin_port);
    if (ss.ss_family == AF_INET6) return (long long)ntohs(((struct sockaddr_in6*)&ss)->sin6_port);
    return -1;
}

long long spec_pal_udp_bind(long long host_cstr, long long port) {
    if (port < 0 || port > 65535) {
        _spec_set_sock_error("Socket error: Invalid port");
        return -1;
    }
    char port_str[16];
    snprintf(port_str, sizeof(port_str), "%lld", port);
    const char* h = (const char*)(intptr_t)host_cstr;
    if (h && !*h) h = NULL;
    struct addrinfo hints, *res = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_DGRAM;
    hints.ai_flags = AI_PASSIVE;
    int gai_rc = getaddrinfo(h, port_str, &hints, &res);
    if (gai_rc != 0 || !res) {
        _spec_set_sock_error(gai_strerror(gai_rc));
        return -1;
    }
    int s = socket(res->ai_family, res->ai_socktype, res->ai_protocol);
    if (s < 0) { _spec_set_last_os_sock_error("Socket error: socket() failed"); freeaddrinfo(res); return -1; }
    int opt = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));
    if (bind(s, res->ai_addr, res->ai_addrlen) != 0) {
        _spec_set_last_os_sock_error("Socket error: bind() failed");
        close(s);
        freeaddrinfo(res);
        return -1;
    }
    freeaddrinfo(res);
    return (long long)s;
}

long long spec_pal_udp_sendto(long long fd, long long host_cstr, long long port, long long data_addr, long long len) {
    if (fd < 0 || !host_cstr || port <= 0 || port > 65535) {
        _spec_set_sock_error("Socket error: Invalid UDP sendto arguments");
        return -1;
    }
    if (!data_addr || len <= 0) return 0;
    char port_str[16];
    snprintf(port_str, sizeof(port_str), "%lld", port);
    struct addrinfo hints, *res = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_DGRAM;
    int gai_rc = getaddrinfo((const char*)(intptr_t)host_cstr, port_str, &hints, &res);
    if (gai_rc != 0 || !res) {
        _spec_set_sock_error(gai_strerror(gai_rc));
        return -1;
    }
    ssize_t n;
    do {
        n = sendto((int)fd, (const void*)(intptr_t)data_addr, (size_t)len, 0, res->ai_addr, res->ai_addrlen);
    } while (n < 0 && errno == EINTR);
    freeaddrinfo(res);
    if (n < 0) {
        _spec_set_last_os_sock_error("Socket error: sendto() failed");
        return -1;
    }
    return (long long)n;
}

long long spec_pal_udp_recvfrom(long long fd, long long dst_addr, long long max_bytes, long long host_buf, long long host_buf_len, long long port_out_addr) {
    if (fd < 0 || !dst_addr || max_bytes <= 0) return -1;
    struct sockaddr_storage ss;
    socklen_t slen = sizeof(ss);
    ssize_t n;
    do {
        n = recvfrom((int)fd, (void*)(intptr_t)dst_addr, (size_t)max_bytes, 0, (struct sockaddr*)&ss, &slen);
    } while (n < 0 && errno == EINTR);
    if (n < 0) {
        _spec_set_last_os_sock_error("Socket error: recvfrom() failed");
        return -1;
    }
    long long peer_port = 0;
    if (host_buf && host_buf_len > 0) {
        char* hb = (char*)(intptr_t)host_buf;
        hb[0] = '\0';
        if (ss.ss_family == AF_INET) {
            struct sockaddr_in* sin = (struct sockaddr_in*)&ss;
            inet_ntop(AF_INET, &sin->sin_addr, hb, (size_t)host_buf_len);
            peer_port = (long long)ntohs(sin->sin_port);
        } else if (ss.ss_family == AF_INET6) {
            struct sockaddr_in6* sin6 = (struct sockaddr_in6*)&ss;
            inet_ntop(AF_INET6, &sin6->sin6_addr, hb, (size_t)host_buf_len);
            peer_port = (long long)ntohs(sin6->sin6_port);
        }
    }
    if (port_out_addr) *(long long*)(intptr_t)port_out_addr = peer_port;
    return (long long)n;
}
#endif
#endif
