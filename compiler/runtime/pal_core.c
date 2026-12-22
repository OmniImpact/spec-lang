/* Runtime Implementation */
#if defined(__GLIBC__) || defined(__APPLE__)
#include <execinfo.h>
#endif

static void spec_format_backtrace_frame(const char* raw, char* out, size_t cap) {
    if (!raw || !out || cap == 0) return;
    const char* lp = strchr(raw, '(');
    const char* rp = lp ? strchr(lp + 1, ')') : NULL;
    if (!lp || !rp || rp <= lp + 1) {
        snprintf(out, cap, "%s", raw);
        return;
    }
    char sym[256];
    size_t slen = (size_t)(rp - (lp + 1));
    if (slen >= sizeof(sym)) slen = sizeof(sym) - 1;
    memcpy(sym, lp + 1, slen);
    sym[slen] = '\0';

    char* plus = strchr(sym, '+');
    char off[64];
    off[0] = '\0';
    if (plus) {
        snprintf(off, sizeof(off), " %s", plus);
        *plus = '\0';
    }
    if (sym[0] == '\0') {
        snprintf(out, cap, "%s", raw);
        return;
    }
    if (strncmp(sym, "__anon_", 7) == 0) {
        snprintf(out, cap, "`<closure #%s>()`%s", sym + 7, off);
        return;
    }
    if (strcmp(sym, "main") == 0) {
        snprintf(out, cap, "`main()`%s", off);
        return;
    }
    char* us = strchr(sym, '_');
    if (us && us > sym && us[1] != '\0' && us[1] != '_') {
        *us = ':';
        snprintf(out, cap, "`%s()`%s", sym, off);
        return;
    }
    snprintf(out, cap, "`%s()`%s", sym, off);
}

static void spec_print_backtrace(void) {
    const char* no_bt = getenv("SPEC_NO_BACKTRACE");
    if (no_bt && no_bt[0] != '\0' && no_bt[0] != '0') return;
#if defined(__GLIBC__) || defined(__APPLE__)
    void* frames[24];
    int n = backtrace(frames, 24);
    if (n <= 1) return;
    char** syms = backtrace_symbols(frames, n);
    if (!syms) return;
    fprintf(stderr, "  Trace:\n");
    for (int i = 1; i < n; i++) {
        char fmt[320];
        spec_format_backtrace_frame(syms[i], fmt, sizeof(fmt));
        const char* spine = (i + 1 < n) ? "  ╠ " : "  ╚ ";
        fprintf(stderr, "  %s%d: %s\n", spine, i - 1, fmt);
    }
    fprintf(stderr, "  Note: Compile with --debug or run via specdbg for source locations and locals.\n");
    free(syms);
#endif
}

long long spec_pal_capture_backtrace(long long out_buf_addr, long long out_cap, long long skip_frames) {
    char* out = (char*)(intptr_t)out_buf_addr;
    if (!out || out_cap <= 1) return 0;
    out[0] = '\0';
#if defined(__GLIBC__) || defined(__APPLE__)
    void* frames[28];
    int n = backtrace(frames, 28);
    int start = (skip_frames > 0) ? (int)skip_frames : 1;
    if (start >= n) return 0;
    char** syms = backtrace_symbols(frames, n);
    if (!syms) return 0;
    size_t pos = 0;
    size_t cap = (size_t)out_cap;
    int max_end = n;
    if (max_end - start > 14) max_end = start + 14;
    for (int i = start; i < max_end; i++) {
        char fmt[320];
        spec_format_backtrace_frame(syms[i], fmt, sizeof(fmt));
        const char* spine = (i + 1 < max_end) ? "╠" : "╚";
        int wrote = snprintf(out + pos, cap - pos, "  %s %d: %s\n", spine, i - start, fmt);
        if (wrote < 0 || (size_t)wrote >= cap - pos) break;
        pos += (size_t)wrote;
        if (strstr(fmt, "SpecUnitRunner") != NULL && strstr(fmt, "runClass") != NULL) break;
    }
    free(syms);
    return (long long)pos;
#else
    (void)skip_frames;
    return 0;
#endif
}

void spec_panic(const char* msg) {
    fprintf(stderr, "[Panic P001] %s\n", msg ? msg : "fatal error");
    spec_print_backtrace();
    exit(1);
}

void spec_panic_bounds(const char* coll, long long idx, size_t len) {
    fprintf(stderr, "[Panic P002] %s index out of bounds: index %lld for length %zu\n", coll ? coll : "Collection", idx, len);
    spec_print_backtrace();
    exit(1);
}

void spec_panic_cast(const char* actual, const char* target) {
    fprintf(stderr, "[Panic P003] Invalid downcast: instance of '%s' cannot be cast to '%s'\n", actual ? actual : "Unknown", target ? target : "Unknown");
    spec_print_backtrace();
    exit(1);
}

bool spec_rt_is_subclass_of(const char* actual, const char* target, const char* const* pairs, long long pair_count) {
    if (!actual || !target) return false;
    if (actual == target || strcmp(actual, target) == 0) return true;
    if (strcmp(target, "Any") == 0 || strcmp(target, "Stringable") == 0) return true;
    const char* gen_sep = strstr(actual, "__");
    size_t gen_base_len = gen_sep ? (size_t)(gen_sep - actual) : 0;
    if (gen_base_len > 0 && strlen(target) == gen_base_len && memcmp(actual, target, gen_base_len) == 0) {
        return true;
    }
    for (long long i = 0; i < pair_count; i++) {
        const char* a = pairs[i * 2];
        bool match_actual = (a == actual || strcmp(a, actual) == 0);
        if (!match_actual && gen_base_len > 0 && strlen(a) == gen_base_len && memcmp(a, actual, gen_base_len) == 0) {
            match_actual = true;
        }
        if (match_actual) {
            const char* t = pairs[i * 2 + 1];
            if (t == target || strcmp(t, target) == 0) return true;
        }
    }
    return false;
}

void spec_panic_byte_range(long long v) {
    fprintf(stderr, "[Panic P004] Byte cast out of range: %lld (must be 0..255)\n", v);
    spec_print_backtrace();
    exit(1);
}

void spec_pal_format_float(double v, long long buf_addr) {
    char* buf = (char*)(intptr_t)buf_addr;
    if (buf) snprintf(buf, 64, "%.17g", v);
}

#ifdef _WIN32
extern unsigned char __stdcall SystemFunction036(void* buf, unsigned long len);
#endif

long long spec_pal_random_bytes(long long dst_addr, long long len) {
    if (dst_addr == 0 || len <= 0) return -1;
    unsigned char* dst = (unsigned char*)(intptr_t)dst_addr;
#ifdef _WIN32
    return SystemFunction036(dst, (unsigned long)len) ? 0 : -1;
#elif defined(__APPLE__) || defined(__FreeBSD__) || defined(__OpenBSD__) || defined(__NetBSD__)
    arc4random_buf(dst, (size_t)len);
    return 0;
#else
    FILE* f = fopen("/dev/urandom", "rb");
    if (!f) return -1;
    size_t got = fread(dst, 1, (size_t)len, f);
    fclose(f);
    return (got == (size_t)len) ? 0 : -1;
#endif
}

_Atomic int g_spec_active_threads = 0;

static inline void spec_thread_enter(void) {
    atomic_fetch_add_explicit(&g_spec_active_threads, 1, memory_order_release);
}

static inline void spec_thread_leave(void) {
    atomic_fetch_sub_explicit(&g_spec_active_threads, 1, memory_order_release);
}

static inline bool spec_is_multithreaded(void) {
    return atomic_load_explicit(&g_spec_active_threads, memory_order_acquire) > 0;
}

static _Atomic long long g_spec_rt_thread_seq = 0;

static void spec_thread_enter_hook(void) {
    spec_thread_enter();
}

static void spec_thread_leave_hook(void) {
    spec_thread_leave();
}

static long long spec_thread_next_seq_hook(void) {
    return atomic_fetch_add_explicit(&g_spec_rt_thread_seq, 1, memory_order_relaxed) + 1;
}

void spec_thread_rt_hooks(long long out_addr) {
    if (!out_addr) return;
    long long* out = (long long*)(intptr_t)out_addr;
    out[0] = (long long)(intptr_t)&spec_fast_random_seed;
    out[1] = (long long)(intptr_t)&Arc_retain;
    out[2] = (long long)(intptr_t)&Arc_release;
    out[3] = (long long)(intptr_t)&spec_pool_thread_cleanup;
    out[4] = (long long)(intptr_t)&spec_thread_enter_hook;
    out[5] = (long long)(intptr_t)&spec_thread_leave_hook;
    out[6] = (long long)(intptr_t)&spec_thread_next_seq_hook;
}

#if defined(__APPLE__) && defined(__MACH__)
/* macOS no longer compiles pal_process.c; only OS identity & CPU feature probes remain in the runtime floor. */
long long spec_pal_os_name(void) {
    return (long long)(intptr_t)"macos";
}

long long spec_pal_cpu_has_simd(void) {
    return 1;
}

long long spec_pal_cpu_has_avx2(void) {
#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
    return __builtin_cpu_supports("avx2") ? 1 : 0;
#else
    return 0;
#endif
}
#endif

void spec_async_task_started(void) {
    spec_thread_enter();
    pthread_mutex_lock(&spec_task_mutex);
    spec_in_flight_tasks++;
    pthread_mutex_unlock(&spec_task_mutex);
}

void spec_async_task_finished(void) {
    pthread_mutex_lock(&spec_task_mutex);
    spec_in_flight_tasks--;
    if (spec_in_flight_tasks <= 0) {
        spec_in_flight_tasks = 0;
        pthread_cond_broadcast(&spec_task_cond);
    }
    pthread_mutex_unlock(&spec_task_mutex);
    spec_thread_leave();
}

void spec_drain_async_tasks(void) {
    pthread_mutex_lock(&spec_task_mutex);
    while (spec_in_flight_tasks > 0) {
        pthread_cond_wait(&spec_task_cond, &spec_task_mutex);
    }
    pthread_mutex_unlock(&spec_task_mutex);
}

typedef struct {
    void* destroy_fn;
    void* visit_fn;
} SpecVisitEntry;

static SpecVisitEntry* g_spec_visit_entries = NULL;
static int32_t g_spec_visit_count = 0;
static int32_t g_spec_visit_cap = 0;

void spec_register_visit_entries(const SpecVisitEntry* entries, int32_t count) {
    if (!entries || count <= 0) return;
    if (g_spec_visit_count + count > g_spec_visit_cap) {
        int32_t new_cap = g_spec_visit_cap ? g_spec_visit_cap * 2 : 64;
        while (new_cap < g_spec_visit_count + count) new_cap *= 2;
        SpecVisitEntry* nb = (SpecVisitEntry*)realloc(g_spec_visit_entries, (size_t)new_cap * sizeof(SpecVisitEntry));
        if (!nb) return;
        g_spec_visit_entries = nb;
        g_spec_visit_cap = new_cap;
    }
    memcpy(g_spec_visit_entries + g_spec_visit_count, entries, (size_t)count * sizeof(SpecVisitEntry));
    g_spec_visit_count += count;
}

void* spec_visit_registry_data(void) {
    return (void*)g_spec_visit_entries;
}

int32_t spec_visit_registry_len(void) {
    return g_spec_visit_count;
}

/* Unified thread-local OS error capture */
#if defined(_MSC_VER)
static __declspec(thread) long long _spec_os_last_errno = 0;
static __declspec(thread) char _spec_os_last_err[512] = {0};
#else
static _Thread_local long long _spec_os_last_errno = 0;
static _Thread_local char _spec_os_last_err[512] = {0};
#endif

void spec_os_set_error(long long code, const char* msg) {
    _spec_os_last_errno = code;
    if (msg) {
        snprintf(_spec_os_last_err, sizeof(_spec_os_last_err), "%s", msg);
    } else {
        _spec_os_last_err[0] = '\0';
    }
}

void spec_os_set_errno(void) {
#if defined(_WIN32)
    DWORD err = GetLastError();
    _spec_os_last_errno = (long long)err;
    if (err == 0) {
        _spec_os_last_err[0] = '\0';
        return;
    }
    FormatMessageA(
        FORMAT_MESSAGE_FROM_SYSTEM | FORMAT_MESSAGE_IGNORE_INSERTS,
        NULL, err, 0, _spec_os_last_err, (DWORD)sizeof(_spec_os_last_err), NULL
    );
#else
    int err = errno;
    _spec_os_last_errno = (long long)err;
    if (err == 0) {
        _spec_os_last_err[0] = '\0';
        return;
    }
    snprintf(_spec_os_last_err, sizeof(_spec_os_last_err), "%s", strerror(err));
#endif
}

long long spec_pal_os_last_errno(void) {
    return _spec_os_last_errno;
}

long long spec_pal_os_last_error_cstr(void) {
    return (long long)(intptr_t)_spec_os_last_err;
}

/* Dynamic library loader floor (base:sysinternal:DynLib) */
#if !defined(_WIN32)
#include <dlfcn.h>
#endif

long long spec_pal_dynlib_open(long long path_cstr) {
    const char* p = (const char*)(intptr_t)path_cstr;
    if (!p || !*p) return 0;
#if defined(_WIN32)
    int is_abs = ((p[0] >= 'A' && p[0] <= 'Z') || (p[0] >= 'a' && p[0] <= 'z')) && p[1] == ':' && (p[2] == '\\' || p[2] == '/');
    if (!is_abs && (p[0] == '\\' || p[0] == '/')) is_abs = 1;
    HMODULE h = NULL;
    if (is_abs) {
        char win_path[4096];
        size_t i = 0;
        while (p[i] && i + 1 < sizeof(win_path)) {
            win_path[i] = (p[i] == '/') ? '\\' : p[i];
            i++;
        }
        win_path[i] = '\0';
        h = LoadLibraryExA(win_path, NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
    } else {
        h = LoadLibraryA(p);
    }
    if (!h) spec_os_set_errno();
    return (long long)(intptr_t)h;
#else
    void* h = dlopen(p, RTLD_LAZY | RTLD_LOCAL);
    if (!h) {
        const char* e = dlerror();
        spec_os_set_error(-1, e ? e : "dlopen failed");
    }
    return (long long)(intptr_t)h;
#endif
}

long long spec_pal_dynlib_sym(long long handle, long long name_cstr) {
    const char* nm = (const char*)(intptr_t)name_cstr;
    if (!handle || !nm || !*nm) return 0;
#if defined(_WIN32)
    FARPROC p = GetProcAddress((HMODULE)(intptr_t)handle, nm);
    if (!p) spec_os_set_errno();
    return (long long)(intptr_t)p;
#else
    void* p = dlsym((void*)(intptr_t)handle, nm);
    if (!p) {
        const char* e = dlerror();
        spec_os_set_error(-1, e ? e : "dlsym failed");
    }
    return (long long)(intptr_t)p;
#endif
}

void spec_pal_dynlib_close(long long handle) {
    if (!handle) return;
#if defined(_WIN32)
    FreeLibrary((HMODULE)(intptr_t)handle);
#else
    dlclose((void*)(intptr_t)handle);
#endif
}

