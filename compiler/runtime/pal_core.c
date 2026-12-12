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
    for (long long i = 0; i < pair_count; i++) {
        const char* a = pairs[i * 2];
        if (a == actual || strcmp(a, actual) == 0) {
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

