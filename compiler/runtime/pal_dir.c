/* macOS uses pure-Spec MacOsDirAbi for directory/stat/exe queries; only Linux and Windows compile the C implementations.
 * On macOS, abort() stubs satisfy dead else-branches in the shared bootstrap/spec.ll. */
#if defined(__APPLE__)
#include <stdlib.h>
static void spec_pal_dir_dead_macos(void) { abort(); }
long long spec_pal_dir_open_cstr(long long path_cstr) { (void)path_cstr; spec_pal_dir_dead_macos(); return 0; }
long long spec_pal_dir_next(long long handle) { (void)handle; spec_pal_dir_dead_macos(); return 0; }
void spec_pal_dir_close(long long handle) { (void)handle; spec_pal_dir_dead_macos(); }
long long spec_pal_last_error_cstr(void) { spec_pal_dir_dead_macos(); return 0; }
long long spec_pal_exe_dir(long long buf_addr, long long buf_size) { (void)buf_addr; (void)buf_size; spec_pal_dir_dead_macos(); return 0; }
long long spec_pal_exe_path(long long buf_addr, long long buf_size) { (void)buf_addr; (void)buf_size; spec_pal_dir_dead_macos(); return 0; }
long long spec_pal_file_size_cstr(long long path_cstr) { (void)path_cstr; spec_pal_dir_dead_macos(); return -1; }
bool spec_pal_dir_mkdir(long long path_cstr) { (void)path_cstr; spec_pal_dir_dead_macos(); return false; }
bool spec_pal_dir_rmdir(long long path_cstr) { (void)path_cstr; spec_pal_dir_dead_macos(); return false; }
bool spec_pal_file_stat_cstr(long long path_cstr, long long out_buf_addr) { (void)path_cstr; (void)out_buf_addr; spec_pal_dir_dead_macos(); return false; }
long long spec_pal_uid_name(long long uid, long long out_buf_addr, long long cap) { (void)uid; (void)out_buf_addr; (void)cap; spec_pal_dir_dead_macos(); return 0; }
long long spec_pal_gid_name(long long gid, long long out_buf_addr, long long cap) { (void)gid; (void)out_buf_addr; (void)cap; spec_pal_dir_dead_macos(); return 0; }
#else /* !defined(__APPLE__) */
long long spec_pal_dir_open_cstr(long long path_cstr) {
    const char* p = (const char*)(intptr_t)path_cstr;
    if (!p || !*p) return 0;
    DIR* d = opendir(p);
    return (long long)(intptr_t)d;
}

long long spec_pal_dir_next(long long handle) {
    if (!handle) return 0;
    DIR* d = (DIR*)(intptr_t)handle;
    struct dirent* ent;
    while ((ent = readdir(d)) != NULL) {
        if (strcmp(ent->d_name, ".") == 0 || strcmp(ent->d_name, "..") == 0) continue;
        return (long long)(intptr_t)ent->d_name;
    }
    return 0;
}

void spec_pal_dir_close(long long handle) {
    if (!handle) return;
    closedir((DIR*)(intptr_t)handle);
}

long long spec_pal_last_error_cstr(void) {
    const char* m = strerror(errno);
    return (long long)(intptr_t)(m ? m : "Unknown error");
}

long long spec_pal_exe_dir(long long buf_addr, long long buf_size) {
    char* buf = (char*)(intptr_t)buf_addr;
    if (!buf || buf_size <= 1) return 0;
    if (!spec_pal_get_exe_path(buf, (size_t)buf_size)) {
        buf[0] = '.';
        buf[1] = '\0';
        return 1;
    }
    char* slash = strrchr(buf, '/');
#if defined(_WIN32)
    char* bslash = strrchr(buf, '\\');
    if (bslash > slash) slash = bslash;
#endif
    if (!slash) {
        buf[0] = '.';
        buf[1] = '\0';
        return 1;
    }
    return (long long)(slash - buf);
}

long long spec_pal_exe_path(long long buf_addr, long long buf_size) {
    char* buf = (char*)(intptr_t)buf_addr;
    if (!buf || buf_size <= 1) return 0;
    if (!spec_pal_get_exe_path(buf, (size_t)buf_size)) return 0;
    return (long long)strlen(buf);
}

long long spec_pal_file_size_cstr(long long path_cstr) {
    const char* p = (const char*)(intptr_t)path_cstr;
    if (!p || !*p) return -1;
#ifdef _WIN32
    wchar_t* wp = spec_win_utf8_to_wide(p);
    if (!wp) return -1;
    struct _stat64 st;
    int r = _wstat64(wp, &st);
    free(wp);
    if (r != 0) return -1;
    return (long long)st.st_size;
#else
    struct stat st;
    if (stat(p, &st) != 0) return -1;
    return (long long)st.st_size;
#endif
}

bool spec_pal_dir_mkdir(long long path_cstr) {
    const char* p = (const char*)(intptr_t)path_cstr;
    if (!p || !*p) return false;
#ifdef _WIN32
    wchar_t* wp = spec_win_utf8_to_wide(p);
    if (!wp) return false;
    int r = _wmkdir(wp);
    free(wp);
    return r == 0;
#else
    return mkdir(p, 0755) == 0;
#endif
}

bool spec_pal_dir_rmdir(long long path_cstr) {
    const char* p = (const char*)(intptr_t)path_cstr;
    if (!p || !*p) return false;
#ifdef _WIN32
    wchar_t* wp = spec_win_utf8_to_wide(p);
    if (!wp) return false;
    int r = _wrmdir(wp);
    free(wp);
    return r == 0;
#else
    return rmdir(p) == 0;
#endif
}

bool spec_pal_file_stat_cstr(long long path_cstr, long long out_buf_addr) {
    long long* out = (long long*)(intptr_t)out_buf_addr;
    if (!out) return false;
    for (int i = 0; i < 8; i++) out[i] = 0;
    const char* p = (const char*)(intptr_t)path_cstr;
    if (!p || !*p) return false;
#ifdef _WIN32
    wchar_t* wp = spec_win_utf8_to_wide(p);
    if (!wp) return false;
    WIN32_FILE_ATTRIBUTE_DATA fad;
    BOOL ok = GetFileAttributesExW(wp, GetFileExInfoStandard, &fad);
    free(wp);
    if (!ok) return false;
    out[0] = 1;
    out[1] = (fad.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) ? 1 : 0;
    out[2] = ((long long)fad.nFileSizeHigh << 32) | (long long)fad.nFileSizeLow;
    ULARGE_INTEGER wt, ct;
    wt.LowPart = fad.ftLastWriteTime.dwLowDateTime;
    wt.HighPart = fad.ftLastWriteTime.dwHighDateTime;
    ct.LowPart = fad.ftCreationTime.dwLowDateTime;
    ct.HighPart = fad.ftCreationTime.dwHighDateTime;
    const unsigned long long EPOCH_DIFF = 116444736000000000ULL;
    out[3] = (wt.QuadPart > EPOCH_DIFF) ? (long long)((wt.QuadPart - EPOCH_DIFF) * 100ULL) : 0;
    out[4] = (ct.QuadPart > EPOCH_DIFF) ? (long long)((ct.QuadPart - EPOCH_DIFF) * 100ULL) : 0;
    out[5] = 0;
    out[6] = 0;
    out[7] = (long long)fad.dwFileAttributes;
    return true;
#else
    struct stat st;
    if (stat(p, &st) != 0) return false;
    out[0] = 1;
    out[1] = S_ISDIR(st.st_mode) ? 1 : 0;
    out[2] = (long long)st.st_size;
#if defined(__APPLE__)
    out[3] = (long long)st.st_mtimespec.tv_sec * 1000000000LL + (long long)st.st_mtimespec.tv_nsec;
    out[4] = (long long)st.st_birthtimespec.tv_sec * 1000000000LL + (long long)st.st_birthtimespec.tv_nsec;
#elif defined(__linux__)
    out[3] = (long long)st.st_mtim.tv_sec * 1000000000LL + (long long)st.st_mtim.tv_nsec;
    out[4] = (long long)st.st_ctim.tv_sec * 1000000000LL + (long long)st.st_ctim.tv_nsec;
#ifdef STATX_BTIME
    struct statx sx;
    if (statx(AT_FDCWD, p, AT_STATX_SYNC_AS_STAT, STATX_BTIME, &sx) == 0 && (sx.stx_mask & STATX_BTIME)) {
        out[4] = (long long)sx.stx_btime.tv_sec * 1000000000LL + (long long)sx.stx_btime.tv_nsec;
    }
#endif
#else
    out[3] = (long long)st.st_mtime * 1000000000LL;
    out[4] = (long long)st.st_ctime * 1000000000LL;
#endif
    out[5] = (long long)st.st_uid;
    out[6] = (long long)st.st_gid;
    out[7] = (long long)st.st_mode;
    return true;
#endif
}

long long spec_pal_uid_name(long long uid, long long out_buf_addr, long long cap) {
    char* out = (char*)(intptr_t)out_buf_addr;
    if (!out || cap <= 0) return 0;
    out[0] = '\0';
#ifdef _WIN32
    (void)uid;
    DWORD sz = (DWORD)cap;
    if (GetUserNameA(out, &sz) && sz > 1) {
        return (long long)(sz - 1);
    }
    const char* fb = "User";
    size_t n = strlen(fb);
    if (n >= (size_t)cap) n = (size_t)cap - 1;
    memcpy(out, fb, n);
    out[n] = '\0';
    return (long long)n;
#else
    struct passwd pwd;
    struct passwd* res = NULL;
    char buf[1024];
    if (getpwuid_r((uid_t)uid, &pwd, buf, sizeof(buf), &res) == 0 && res && res->pw_name) {
        size_t n = strlen(res->pw_name);
        if (n >= (size_t)cap) n = (size_t)cap - 1;
        memcpy(out, res->pw_name, n);
        out[n] = '\0';
        return (long long)n;
    }
    return 0;
#endif
}

long long spec_pal_gid_name(long long gid, long long out_buf_addr, long long cap) {
    char* out = (char*)(intptr_t)out_buf_addr;
    if (!out || cap <= 0) return 0;
    out[0] = '\0';
#ifdef _WIN32
    (void)gid;
    const char* fb = "Users";
    size_t n = strlen(fb);
    if (n >= (size_t)cap) n = (size_t)cap - 1;
    memcpy(out, fb, n);
    out[n] = '\0';
    return (long long)n;
#else
    struct group grp;
    struct group* res = NULL;
    char buf[1024];
    if (getgrgid_r((gid_t)gid, &grp, buf, sizeof(buf), &res) == 0 && res && res->gr_name) {
        size_t n = strlen(res->gr_name);
        if (n >= (size_t)cap) n = (size_t)cap - 1;
        memcpy(out, res->gr_name, n);
        out[n] = '\0';
        return (long long)n;
    }
    return 0;
#endif
}
#endif /* !defined(__APPLE__) */

/* ---------- OS File Watcher PAL ---------- */

#if defined(__APPLE__)
// macOS uses pure-Spec MacOsFileWatcherAbi (base:sysabi:macos) via libSystem.B.dylib kqueue.
// These stubs satisfy linker references from non-macOS branches in base:sys:FileWatcher
// until Linux and Windows port off the C PAL.
long long spec_pal_watch_open(long long out_backend_addr) { (void)out_backend_addr; abort(); }
bool spec_pal_watch_add_dir(long long watch_handle, long long dir_cstr) { (void)watch_handle; (void)dir_cstr; abort(); }
long long spec_pal_watch_poll(long long watch_handle, long long timeout_ms, long long out_kind_addr, long long out_path_buf, long long path_cap) {
    (void)watch_handle; (void)timeout_ms; (void)out_kind_addr; (void)out_path_buf; (void)path_cap; abort();
}
void spec_pal_watch_close(long long watch_handle) { (void)watch_handle; abort(); }
#else
typedef struct {
    int kind; /* 0=CREATED, 1=MODIFIED, 2=DELETED, 3=RENAMED */
    char* path;
} SpecPalWatchEvt;

typedef struct {
    int fd_or_kq;
    int backend; /* 0=LINUX, 1=OSX, 2=WINDOWS, 3=FALLBACK */
#if defined(__linux__)
    int* wds;
    char** wd_paths;
    int wd_len;
    int wd_cap;
#elif defined(__APPLE__)
    int* fds;
    char** fd_paths;
    int* fd_is_dir;
    int fd_len;
    int fd_cap;
#elif defined(_WIN32)
    HANDLE dir_handle;
    char* root_path;
    OVERLAPPED ov;
    char* win_buf;
    DWORD win_buf_size;
    bool pending;
#endif
    SpecPalWatchEvt* q;
    int q_head;
    int q_len;
    int q_cap;
} SpecPalWatchCtx;

static void spec_pal_watch_push_evt(SpecPalWatchCtx* ctx, int kind, const char* path) {
    if (!ctx || !path) return;
    if (ctx->q_len >= ctx->q_cap) {
        int next_cap = ctx->q_cap == 0 ? 32 : ctx->q_cap * 2;
        SpecPalWatchEvt* nq = (SpecPalWatchEvt*)malloc((size_t)next_cap * sizeof(SpecPalWatchEvt));
        if (!nq) return;
        for (int i = 0; i < ctx->q_len; i++) {
            nq[i] = ctx->q[(ctx->q_head + i) % ctx->q_cap];
        }
        free(ctx->q);
        ctx->q = nq;
        ctx->q_head = 0;
        ctx->q_cap = next_cap;
    }
    int tail = (ctx->q_head + ctx->q_len) % ctx->q_cap;
    ctx->q[tail].kind = kind;
    ctx->q[tail].path = strdup(path);
    ctx->q_len++;
}

static bool spec_pal_watch_pop_evt(SpecPalWatchCtx* ctx, long long* out_kind, char* out_path, long long cap) {
    if (!ctx || ctx->q_len <= 0) return false;
    SpecPalWatchEvt ev = ctx->q[ctx->q_head];
    ctx->q_head = (ctx->q_head + 1) % ctx->q_cap;
    ctx->q_len--;
    if (out_kind) *out_kind = (long long)ev.kind;
    if (out_path && cap > 0 && ev.path) {
        size_t n = strlen(ev.path);
        if (n >= (size_t)cap) n = (size_t)cap - 1;
        memcpy(out_path, ev.path, n);
        out_path[n] = '\0';
    }
    free(ev.path);
    return true;
}

#if defined(_WIN32)
static bool _spec_win_arm_watch(SpecPalWatchCtx* ctx) {
    if (!ctx || ctx->dir_handle == INVALID_HANDLE_VALUE) return false;
    if (ctx->pending) return true;
    ResetEvent(ctx->ov.hEvent);
    DWORD filter = FILE_NOTIFY_CHANGE_FILE_NAME | FILE_NOTIFY_CHANGE_DIR_NAME | FILE_NOTIFY_CHANGE_SIZE | FILE_NOTIFY_CHANGE_LAST_WRITE;
    if (!ReadDirectoryChangesW(ctx->dir_handle, ctx->win_buf, ctx->win_buf_size, TRUE, filter, NULL, &ctx->ov, NULL)) {
        if (GetLastError() != ERROR_IO_PENDING) return false;
    }
    ctx->pending = true;
    return true;
}
#endif

long long spec_pal_watch_open(long long out_backend_addr) {
    long long* out_backend = (long long*)(intptr_t)out_backend_addr;
#if defined(__linux__)
    int infd = inotify_init1(IN_NONBLOCK | IN_CLOEXEC);
    if (infd < 0) {
        if (out_backend) *out_backend = 3;
        return 0;
    }
    SpecPalWatchCtx* ctx = (SpecPalWatchCtx*)calloc(1, sizeof(SpecPalWatchCtx));
    if (!ctx) { close(infd); if (out_backend) *out_backend = 3; return 0; }
    ctx->fd_or_kq = infd;
    ctx->backend = 0;
    if (out_backend) *out_backend = 0;
    return (long long)(intptr_t)ctx;
#elif defined(__APPLE__)
    int kq = kqueue();
    if (kq < 0) {
        if (out_backend) *out_backend = 3;
        return 0;
    }
    SpecPalWatchCtx* ctx = (SpecPalWatchCtx*)calloc(1, sizeof(SpecPalWatchCtx));
    if (!ctx) { close(kq); if (out_backend) *out_backend = 3; return 0; }
    ctx->fd_or_kq = kq;
    ctx->backend = 1;
    if (out_backend) *out_backend = 1;
    return (long long)(intptr_t)ctx;
#elif defined(_WIN32)
    SpecPalWatchCtx* ctx = (SpecPalWatchCtx*)calloc(1, sizeof(SpecPalWatchCtx));
    if (!ctx) { if (out_backend) *out_backend = 3; return 0; }
    ctx->dir_handle = INVALID_HANDLE_VALUE;
    ctx->win_buf_size = 65536;
    ctx->win_buf = (char*)malloc(ctx->win_buf_size);
    ctx->ov.hEvent = CreateEventW(NULL, TRUE, FALSE, NULL);
    ctx->backend = 2;
    if (out_backend) *out_backend = 2;
    return (long long)(intptr_t)ctx;
#else
    if (out_backend) *out_backend = 3;
    return 0;
#endif
}

#if defined(__APPLE__)
static int spec_pal_watch_find_apple(SpecPalWatchCtx* ctx, const char* path) {
    for (int i = 0; i < ctx->fd_len; i++) {
        if (strcmp(ctx->fd_paths[i], path) == 0) return i;
    }
    return -1;
}

static void spec_pal_watch_remove_apple(SpecPalWatchCtx* ctx, int idx) {
    if (idx < 0 || idx >= ctx->fd_len) return;
    close(ctx->fds[idx]);
    free(ctx->fd_paths[idx]);
    int last = ctx->fd_len - 1;
    if (idx != last) {
        ctx->fds[idx] = ctx->fds[last];
        ctx->fd_paths[idx] = ctx->fd_paths[last];
        ctx->fd_is_dir[idx] = ctx->fd_is_dir[last];
    }
    ctx->fd_len--;
}

static bool spec_pal_watch_add_apple(SpecPalWatchCtx* ctx, const char* path, int is_dir) {
    if (spec_pal_watch_find_apple(ctx, path) >= 0) return true;
    int fd = open(path, O_EVTONLY);
    if (fd < 0) return false;
    struct kevent kev;
    EV_SET(&kev, fd, EVFILT_VNODE, EV_ADD | EV_CLEAR, NOTE_WRITE | NOTE_DELETE | NOTE_RENAME | NOTE_ATTRIB | NOTE_EXTEND, 0, NULL);
    if (kevent(ctx->fd_or_kq, &kev, 1, NULL, 0, NULL) < 0) { close(fd); return false; }
    if (ctx->fd_len >= ctx->fd_cap) {
        int nc = ctx->fd_cap == 0 ? 64 : ctx->fd_cap * 2;
        int* nf = (int*)realloc(ctx->fds, (size_t)nc * sizeof(int));
        char** np = (char**)realloc(ctx->fd_paths, (size_t)nc * sizeof(char*));
        int* nd = (int*)realloc(ctx->fd_is_dir, (size_t)nc * sizeof(int));
        if (!nf || !np || !nd) { close(fd); return false; }
        ctx->fds = nf;
        ctx->fd_paths = np;
        ctx->fd_is_dir = nd;
        ctx->fd_cap = nc;
    }
    ctx->fds[ctx->fd_len] = fd;
    ctx->fd_paths[ctx->fd_len] = strdup(path);
    ctx->fd_is_dir[ctx->fd_len] = is_dir;
    ctx->fd_len++;
    if (is_dir) {
        DIR* dp = opendir(path);
        if (dp) {
            struct dirent* ent;
            size_t dlen = strlen(path);
            bool need_sep = dlen > 0 && path[dlen - 1] != '/';
            while ((ent = readdir(dp)) != NULL) {
                if (strcmp(ent->d_name, ".") == 0 || strcmp(ent->d_name, "..") == 0) continue;
                char full[4096];
                snprintf(full, sizeof(full), need_sep ? "%s/%s" : "%s%s", path, ent->d_name);
                struct stat st;
                if (lstat(full, &st) == 0 && !S_ISDIR(st.st_mode)) {
                    spec_pal_watch_add_apple(ctx, full, 0);
                }
            }
            closedir(dp);
        }
    }
    return true;
}
#endif

bool spec_pal_watch_add_dir(long long watch_handle, long long dir_cstr) {
    SpecPalWatchCtx* ctx = (SpecPalWatchCtx*)(intptr_t)watch_handle;
    const char* dir = (const char*)(intptr_t)dir_cstr;
    if (!ctx || !dir || !*dir) return false;
#if defined(__linux__)
    uint32_t mask = IN_CREATE | IN_DELETE | IN_MODIFY | IN_MOVED_FROM | IN_MOVED_TO | IN_CLOSE_WRITE | IN_ATTRIB | IN_DELETE_SELF;
    int wd = inotify_add_watch(ctx->fd_or_kq, dir, mask);
    if (wd < 0) return false;
    for (int i = 0; i < ctx->wd_len; i++) {
        if (ctx->wds[i] == wd) {
            free(ctx->wd_paths[i]);
            ctx->wd_paths[i] = strdup(dir);
            return true;
        }
    }
    if (ctx->wd_len >= ctx->wd_cap) {
        int nc = ctx->wd_cap == 0 ? 64 : ctx->wd_cap * 2;
        int* nw = (int*)realloc(ctx->wds, (size_t)nc * sizeof(int));
        char** np = (char**)realloc(ctx->wd_paths, (size_t)nc * sizeof(char*));
        if (!nw || !np) return false;
        ctx->wds = nw;
        ctx->wd_paths = np;
        ctx->wd_cap = nc;
    }
    ctx->wds[ctx->wd_len] = wd;
    ctx->wd_paths[ctx->wd_len] = strdup(dir);
    ctx->wd_len++;
    return true;
#elif defined(__APPLE__)
    return spec_pal_watch_add_apple(ctx, dir, 1);
#elif defined(_WIN32)
    if (ctx->dir_handle != INVALID_HANDLE_VALUE) return true;
    wchar_t* wp = spec_win_utf8_to_wide(dir);
    if (!wp) return false;
    HANDLE h = CreateFileW(wp, FILE_LIST_DIRECTORY, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
        NULL, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OVERLAPPED, NULL);
    free(wp);
    if (h == INVALID_HANDLE_VALUE) return false;
    ctx->dir_handle = h;
    ctx->root_path = strdup(dir);
    _spec_win_arm_watch(ctx);
    return true;
#else
    return false;
#endif
}

long long spec_pal_watch_poll(long long watch_handle, long long timeout_ms, long long out_kind_addr, long long out_path_buf, long long path_cap) {
    SpecPalWatchCtx* ctx = (SpecPalWatchCtx*)(intptr_t)watch_handle;
    long long* out_kind = (long long*)(intptr_t)out_kind_addr;
    char* out_path = (char*)(intptr_t)out_path_buf;
    if (!ctx) return -1;
    if (spec_pal_watch_pop_evt(ctx, out_kind, out_path, path_cap)) return 1;
#if defined(__linux__)
    struct pollfd pfd;
    pfd.fd = ctx->fd_or_kq;
    pfd.events = POLLIN;
    pfd.revents = 0;
    int pr = poll(&pfd, 1, (int)(timeout_ms < 0 ? 0 : timeout_ms));
    if (pr <= 0) return pr == 0 ? 0 : -1;
    char buf[16384];
    ssize_t n = read(ctx->fd_or_kq, buf, sizeof(buf));
    if (n <= 0) return 0;
    ssize_t off = 0;
    while (off < n) {
        const struct inotify_event* ev = (const struct inotify_event*)(buf + off);
        const char* base = NULL;
        for (int i = 0; i < ctx->wd_len; i++) {
            if (ctx->wds[i] == ev->wd) { base = ctx->wd_paths[i]; break; }
        }
        if (base) {
            char full[4096];
            if (ev->len > 0 && ev->name[0] != '\0') {
                size_t bl = strlen(base);
                if (bl > 0 && base[bl - 1] == '/') {
                    snprintf(full, sizeof(full), "%s%s", base, ev->name);
                } else {
                    snprintf(full, sizeof(full), "%s/%s", base, ev->name);
                }
            } else {
                snprintf(full, sizeof(full), "%s", base);
            }
            int kind = 1; /* MODIFIED */
            if (ev->mask & IN_CREATE) kind = 0;
            else if (ev->mask & (IN_DELETE | IN_DELETE_SELF)) kind = 2;
            else if (ev->mask & (IN_MOVED_FROM | IN_MOVED_TO)) kind = 3;
            spec_pal_watch_push_evt(ctx, kind, full);
            if ((ev->mask & IN_CREATE) && (ev->mask & IN_ISDIR)) {
                spec_pal_watch_add_dir(watch_handle, (long long)(intptr_t)full);
            }
        }
        off += (ssize_t)sizeof(struct inotify_event) + (ssize_t)ev->len;
    }
    return spec_pal_watch_pop_evt(ctx, out_kind, out_path, path_cap) ? 1 : 0;
#elif defined(__APPLE__)
    if (spec_pal_watch_pop_evt(ctx, out_kind, out_path, path_cap)) return 1;
    long long ms = timeout_ms < 0 ? 0 : timeout_ms;
    struct kevent kevs[16];
    struct timespec ts;
    ts.tv_sec = ms / 1000;
    ts.tv_nsec = (ms % 1000) * 1000000L;
    int kr = kevent(ctx->fd_or_kq, NULL, 0, kevs, 16, &ts);
    if (kr <= 0) return kr == 0 ? 0 : -1;
    for (int k = 0; k < kr; k++) {
        int idx = -1;
        for (int i = 0; i < ctx->fd_len; i++) {
            if (ctx->fds[i] == (int)kevs[k].ident) { idx = i; break; }
        }
        if (idx < 0) continue;
        unsigned int ff = kevs[k].fflags;
        if (!ctx->fd_is_dir[idx]) {
            int kind = (ff & NOTE_DELETE) ? 2 : ((ff & NOTE_RENAME) ? 3 : 1);
            spec_pal_watch_push_evt(ctx, kind, ctx->fd_paths[idx]);
            if (ff & (NOTE_DELETE | NOTE_RENAME)) {
                spec_pal_watch_remove_apple(ctx, idx);
            }
        } else {
            if (ff & (NOTE_DELETE | NOTE_RENAME)) {
                int kind = (ff & NOTE_DELETE) ? 2 : 3;
                spec_pal_watch_push_evt(ctx, kind, ctx->fd_paths[idx]);
                spec_pal_watch_remove_apple(ctx, idx);
            } else if (ff & NOTE_WRITE) {
                char* dir_copy = strdup(ctx->fd_paths[idx]);
                if (dir_copy) {
                    DIR* dp = opendir(dir_copy);
                    if (dp) {
                        struct dirent* ent;
                        size_t dlen = strlen(dir_copy);
                        bool need_sep = dlen > 0 && dir_copy[dlen - 1] != '/';
                        while ((ent = readdir(dp)) != NULL) {
                            if (strcmp(ent->d_name, ".") == 0 || strcmp(ent->d_name, "..") == 0) continue;
                            char full[4096];
                            snprintf(full, sizeof(full), need_sep ? "%s/%s" : "%s%s", dir_copy, ent->d_name);
                            if (spec_pal_watch_find_apple(ctx, full) < 0) {
                                struct stat st;
                                int is_sub = (lstat(full, &st) == 0 && S_ISDIR(st.st_mode)) ? 1 : 0;
                                spec_pal_watch_push_evt(ctx, 0, full);
                                spec_pal_watch_add_apple(ctx, full, is_sub);
                            }
                        }
                        closedir(dp);
                    }
                    free(dir_copy);
                }
            }
        }
    }
    return spec_pal_watch_pop_evt(ctx, out_kind, out_path, path_cap) ? 1 : 0;
#elif defined(_WIN32)
    for (int attempt = 0; attempt < 8; attempt++) {
        if (!_spec_win_arm_watch(ctx)) return -1;
        DWORD wait_ms = (attempt == 0) ? (DWORD)(timeout_ms < 0 ? 0 : timeout_ms) : 10;
        DWORD wr = WaitForSingleObject(ctx->ov.hEvent, wait_ms);
        if (wr == WAIT_TIMEOUT) return 0;
        if (wr != WAIT_OBJECT_0) return -1;
        DWORD bytes = 0;
        if (!GetOverlappedResult(ctx->dir_handle, &ctx->ov, &bytes, FALSE)) { ctx->pending = false; return -1; }
        ctx->pending = false;
        DWORD off = 0;
        while (off < bytes) {
            FILE_NOTIFY_INFORMATION* fni = (FILE_NOTIFY_INFORMATION*)(ctx->win_buf + off);
            wchar_t wname[1024];
            size_t wn = fni->FileNameLength / sizeof(wchar_t);
            if (wn >= 1024) wn = 1023;
            memcpy(wname, fni->FileName, wn * sizeof(wchar_t));
            wname[wn] = L'\0';
            char rel[2048];
            if (spec_win_wide_to_utf8_buf(wname, rel, sizeof(rel))) {
                for (size_t i = 0; rel[i]; i++) if (rel[i] == '\\') rel[i] = '/';
                char full[4096];
                snprintf(full, sizeof(full), "%s/%s", ctx->root_path ? ctx->root_path : ".", rel);
                int kind = 1;
                if (fni->Action == FILE_ACTION_ADDED || fni->Action == FILE_ACTION_RENAMED_NEW_NAME) kind = 0;
                else if (fni->Action == FILE_ACTION_REMOVED || fni->Action == FILE_ACTION_RENAMED_OLD_NAME) kind = 2;
                bool skip_dir_mod = false;
                if (kind == 1) {
                    wchar_t* wfull = spec_win_utf8_to_wide(full);
                    if (wfull) {
                        DWORD attr = GetFileAttributesW(wfull);
                        if (attr != INVALID_FILE_ATTRIBUTES && (attr & FILE_ATTRIBUTE_DIRECTORY)) {
                            skip_dir_mod = true;
                        }
                        free(wfull);
                    }
                }
                if (!skip_dir_mod) {
                    spec_pal_watch_push_evt(ctx, kind, full);
                }
            }
            if (fni->NextEntryOffset == 0) break;
            off += fni->NextEntryOffset;
        }
        _spec_win_arm_watch(ctx);
        if (spec_pal_watch_pop_evt(ctx, out_kind, out_path, path_cap)) return 1;
        if (timeout_ms <= 0) return 0;
    }
    return 0;
#else
    (void)timeout_ms;
    return -1;
#endif
}

void spec_pal_watch_close(long long watch_handle) {
    SpecPalWatchCtx* ctx = (SpecPalWatchCtx*)(intptr_t)watch_handle;
    if (!ctx) return;
#if defined(__linux__)
    for (int i = 0; i < ctx->wd_len; i++) free(ctx->wd_paths[i]);
    free(ctx->wds);
    free(ctx->wd_paths);
    if (ctx->fd_or_kq >= 0) close(ctx->fd_or_kq);
#elif defined(__APPLE__)
    for (int i = 0; i < ctx->fd_len; i++) { close(ctx->fds[i]); free(ctx->fd_paths[i]); }
    free(ctx->fds);
    free(ctx->fd_paths);
    free(ctx->fd_is_dir);
    if (ctx->fd_or_kq >= 0) close(ctx->fd_or_kq);
#elif defined(_WIN32)
    if (ctx->dir_handle != INVALID_HANDLE_VALUE) { CancelIo(ctx->dir_handle); CloseHandle(ctx->dir_handle); }
    if (ctx->ov.hEvent) CloseHandle(ctx->ov.hEvent);
    free(ctx->win_buf);
    free(ctx->root_path);
#endif
    while (ctx->q_len > 0) {
        free(ctx->q[ctx->q_head].path);
        ctx->q_head = (ctx->q_head + 1) % ctx->q_cap;
        ctx->q_len--;
    }
    free(ctx->q);
    free(ctx);
}
#endif /* !defined(__APPLE__) */
