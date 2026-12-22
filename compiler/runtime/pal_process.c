/* macOS is fully off pal_process.c; only Linux and Windows compile the real implementations.
 * On macOS, the shared bootstrap/spec.ll still contains dead else-branch references to these
 * symbols until Linux and Windows port ProcessAbi/ThreadAbi; abort() stubs satisfy the linker
 * and guarantee macOS never executes any C code from this file. */
#if defined(__APPLE__)
#include <stdlib.h>
static void spec_pal_dead_macos(void) { abort(); }
long long spec_process_get_pid(void) { spec_pal_dead_macos(); return 0; }
long long spec_cpu_time_us(void) { spec_pal_dead_macos(); return 0; }
long long spec_mem_current_kb(void) { spec_pal_dead_macos(); return 0; }
long long spec_mem_peak_kb(void) { spec_pal_dead_macos(); return 0; }
long long spec_thread_count(void) { spec_pal_dead_macos(); return 0; }
void spec_process_exit(long long status) { (void)status; spec_pal_dead_macos(); }
long long spec_thread_spawn(void* task_closure) { (void)task_closure; spec_pal_dead_macos(); return 0; }
void spec_thread_join(long long handle) { (void)handle; spec_pal_dead_macos(); }
long long spec_thread_current_id(void) { spec_pal_dead_macos(); return 0; }
void spec_thread_set_priority(long long level) { (void)level; spec_pal_dead_macos(); }
void spec_thread_yield(void) { spec_pal_dead_macos(); }
long long spec_mutex_create(void) { spec_pal_dead_macos(); return 0; }
void spec_mutex_destroy(long long handle) { (void)handle; spec_pal_dead_macos(); }
void spec_mutex_lock(long long handle) { (void)handle; spec_pal_dead_macos(); }
void spec_mutex_unlock(long long handle) { (void)handle; spec_pal_dead_macos(); }
long long spec_cond_create(void) { spec_pal_dead_macos(); return 0; }
void spec_cond_destroy(long long handle) { (void)handle; spec_pal_dead_macos(); }
void spec_cond_wait(long long cond, long long mutex) { (void)cond; (void)mutex; spec_pal_dead_macos(); }
void spec_cond_signal(long long cond) { (void)cond; spec_pal_dead_macos(); }
void spec_cond_broadcast(long long cond) { (void)cond; spec_pal_dead_macos(); }
#else /* !defined(__APPLE__) */
/* Linux/macOS/Windows use pure-Spec `ProcessAbi` (`base:sysabi:{linux,macos,windows}`). */
long long spec_process_get_pid(void) {
#if defined(_WIN32)
    return (long long)GetCurrentProcessId();
#else
    return (long long)getpid();
#endif
}

long long spec_pal_os_name(void) {
#if defined(_WIN32)
    return (long long)(intptr_t)"windows";
#elif defined(__APPLE__) && defined(__MACH__)
    return (long long)(intptr_t)"macos";
#else
    return (long long)(intptr_t)"linux";
#endif
}

long long spec_pal_getenv(long long key_cstr) {
#if defined(__linux__) || defined(_WIN32)
    (void)key_cstr;
    return 0;
#else
    const char* k = (const char*)(intptr_t)key_cstr;
    if (!k || !*k) return 0;
    const char* val = getenv(k);
    return (long long)(intptr_t)val;
#endif
}

long long spec_cpu_time_us(void) {
    return spec_pal_get_cpu_time_us();
}

long long spec_mem_current_kb(void) {
    return spec_pal_get_current_rss_kb(spec_pal_get_page_size());
}

long long spec_mem_peak_kb(void) {
    return spec_pal_get_peak_rss_kb();
}

long long spec_thread_count(void) {
    return spec_pal_get_cpu_count();
}

void spec_process_exit(long long status) {
    exit((int)status);
}

/* OS Thread, Mutex, and Condition Variable Primitives (base:sysinternal:Thread) */
static _Atomic long long _spec_thread_seq = 0;

#ifdef _WIN32
typedef struct {
    HANDLE hThread;
} SpecWinThread;

static DWORD WINAPI _spec_win_thread_trampoline(LPVOID arg) {
    void** cls = (void**)arg;
    spec_fast_random_seed(atomic_fetch_add_explicit(&_spec_thread_seq, 1, memory_order_relaxed) + 1);
    if (cls && cls[0]) {
        ((void (*)(void*))cls[0])(cls[1]);
    }
    if (arg) Arc_release(NULL, (long long)(intptr_t)arg);
    spec_pool_thread_cleanup();
    spec_thread_leave();
    return 0;
}

long long spec_thread_spawn(void* task_closure) {
    if (!task_closure) return 0;
    Arc_retain(NULL, (long long)(intptr_t)task_closure);
    spec_thread_enter();
    HANDLE h = CreateThread(NULL, 0, _spec_win_thread_trampoline, task_closure, 0, NULL);
    if (!h) {
        _spec_win_thread_trampoline(task_closure);
        return 0;
    }
    SpecWinThread* th = (SpecWinThread*)spec_xmalloc(sizeof(SpecWinThread));
    th->hThread = h;
    return (long long)(intptr_t)th;
}

void spec_thread_join(long long handle) {
    if (!handle) return;
    SpecWinThread* th = (SpecWinThread*)(intptr_t)handle;
    if (th->hThread) {
        WaitForSingleObject(th->hThread, INFINITE);
        CloseHandle(th->hThread);
    }
    free(th);
}

long long spec_thread_current_id(void) {
    return (long long)GetCurrentThreadId();
}

void spec_thread_set_priority(long long level) {
    int p = THREAD_PRIORITY_NORMAL;
    if (level < 0) p = THREAD_PRIORITY_BELOW_NORMAL;
    else if (level > 0) p = THREAD_PRIORITY_ABOVE_NORMAL;
    SetThreadPriority(GetCurrentThread(), p);
}

void spec_thread_yield(void) {
    SwitchToThread();
}

long long spec_mutex_create(void) {
    SRWLOCK* lk = (SRWLOCK*)spec_xmalloc(sizeof(SRWLOCK));
    InitializeSRWLock(lk);
    return (long long)(intptr_t)lk;
}

void spec_mutex_destroy(long long handle) {
    if (handle) free((void*)(intptr_t)handle);
}

void spec_mutex_lock(long long handle) {
    if (handle) AcquireSRWLockExclusive((SRWLOCK*)(intptr_t)handle);
}

void spec_mutex_unlock(long long handle) {
    if (handle) ReleaseSRWLockExclusive((SRWLOCK*)(intptr_t)handle);
}

long long spec_cond_create(void) {
    CONDITION_VARIABLE* cv = (CONDITION_VARIABLE*)spec_xmalloc(sizeof(CONDITION_VARIABLE));
    InitializeConditionVariable(cv);
    return (long long)(intptr_t)cv;
}

void spec_cond_destroy(long long handle) {
    if (handle) free((void*)(intptr_t)handle);
}

void spec_cond_wait(long long cond, long long mutex) {
    if (cond && mutex) {
        SleepConditionVariableSRW((CONDITION_VARIABLE*)(intptr_t)cond, (SRWLOCK*)(intptr_t)mutex, INFINITE, 0);
    }
}

void spec_cond_signal(long long cond) {
    if (cond) WakeConditionVariable((CONDITION_VARIABLE*)(intptr_t)cond);
}

void spec_cond_broadcast(long long cond) {
    if (cond) WakeAllConditionVariable((CONDITION_VARIABLE*)(intptr_t)cond);
}
#else
typedef struct {
    pthread_t tid;
} SpecPosixThread;

static void* _spec_posix_thread_trampoline(void* arg) {
    void** cls = (void**)arg;
    spec_fast_random_seed(atomic_fetch_add_explicit(&_spec_thread_seq, 1, memory_order_relaxed) + 1);
    if (cls && cls[0]) {
        ((void (*)(void*))cls[0])(cls[1]);
    }
    if (arg) Arc_release(NULL, (long long)(intptr_t)arg);
    spec_pool_thread_cleanup();
    spec_thread_leave();
    return NULL;
}

static size_t _spec_posix_worker_stack_size(size_t current_default) {
    size_t stack_sz = (size_t)(8 * 1024 * 1024);
    struct rlimit rl;
    if (getrlimit(RLIMIT_STACK, &rl) == 0 && rl.rlim_cur != RLIM_INFINITY && rl.rlim_cur > 0) {
        size_t rlim_sz = (size_t)rl.rlim_cur;
        if (rlim_sz > (size_t)(64 * 1024 * 1024)) rlim_sz = (size_t)(64 * 1024 * 1024);
        if (rlim_sz >= (size_t)(2 * 1024 * 1024)) stack_sz = rlim_sz;
    }
    const char* env_kb = getenv("SPEC_THREAD_STACK_KB");
    if (env_kb && *env_kb) {
        long kb = strtol(env_kb, NULL, 10);
        if (kb > 0) {
            size_t esz = (size_t)kb * 1024;
            if (esz > (size_t)(64 * 1024 * 1024)) esz = (size_t)(64 * 1024 * 1024);
            stack_sz = esz;
        }
    }
#ifdef PTHREAD_STACK_MIN
    if (stack_sz < (size_t)PTHREAD_STACK_MIN) stack_sz = (size_t)PTHREAD_STACK_MIN;
#endif
    stack_sz = ((stack_sz + 4095) / 4096) * 4096;
    if (current_default > stack_sz && !(env_kb && *env_kb)) return current_default;
    return stack_sz;
}

long long spec_thread_spawn(void* task_closure) {
    if (!task_closure) return 0;
    Arc_retain(NULL, (long long)(intptr_t)task_closure);
    spec_thread_enter();
    SpecPosixThread* th = (SpecPosixThread*)spec_xmalloc(sizeof(SpecPosixThread));
    pthread_attr_t attr;
    int rc = -1;
    if (pthread_attr_init(&attr) == 0) {
        size_t def_sz = 0;
        pthread_attr_getstacksize(&attr, &def_sz);
        size_t target_sz = _spec_posix_worker_stack_size(def_sz);
        if (target_sz != def_sz) {
            pthread_attr_setstacksize(&attr, target_sz);
        }
        rc = pthread_create(&th->tid, &attr, _spec_posix_thread_trampoline, task_closure);
        pthread_attr_destroy(&attr);
    } else {
        rc = pthread_create(&th->tid, NULL, _spec_posix_thread_trampoline, task_closure);
    }
    if (rc != 0) {
        free(th);
        _spec_posix_thread_trampoline(task_closure);
        return 0;
    }
    return (long long)(intptr_t)th;
}

void spec_thread_join(long long handle) {
    if (!handle) return;
    SpecPosixThread* th = (SpecPosixThread*)(intptr_t)handle;
    pthread_join(th->tid, NULL);
    free(th);
}

long long spec_thread_current_id(void) {
    return (long long)(uintptr_t)pthread_self();
}

void spec_thread_set_priority(long long level) {
    int policy = 0;
    struct sched_param sp;
    if (pthread_getschedparam(pthread_self(), &policy, &sp) == 0) {
        int lo = sched_get_priority_min(policy);
        int hi = sched_get_priority_max(policy);
        if (hi > lo) {
            int mid = lo + (hi - lo) / 2;
            sp.sched_priority = (level < 0) ? lo : ((level > 0) ? hi : mid);
            (void)pthread_setschedparam(pthread_self(), policy, &sp);
        }
    }
}

void spec_thread_yield(void) {
    sched_yield();
}

long long spec_mutex_create(void) {
    pthread_mutex_t* m = (pthread_mutex_t*)spec_xmalloc(sizeof(pthread_mutex_t));
    pthread_mutex_init(m, NULL);
    return (long long)(intptr_t)m;
}

void spec_mutex_destroy(long long handle) {
    if (!handle) return;
    pthread_mutex_t* m = (pthread_mutex_t*)(intptr_t)handle;
    pthread_mutex_destroy(m);
    free(m);
}

void spec_mutex_lock(long long handle) {
    if (handle) pthread_mutex_lock((pthread_mutex_t*)(intptr_t)handle);
}

void spec_mutex_unlock(long long handle) {
    if (handle) pthread_mutex_unlock((pthread_mutex_t*)(intptr_t)handle);
}

long long spec_cond_create(void) {
    pthread_cond_t* c = (pthread_cond_t*)spec_xmalloc(sizeof(pthread_cond_t));
    pthread_cond_init(c, NULL);
    return (long long)(intptr_t)c;
}

void spec_cond_destroy(long long handle) {
    if (!handle) return;
    pthread_cond_t* c = (pthread_cond_t*)(intptr_t)handle;
    pthread_cond_destroy(c);
    free(c);
}

void spec_cond_wait(long long cond, long long mutex) {
    if (cond && mutex) {
        pthread_cond_wait((pthread_cond_t*)(intptr_t)cond, (pthread_mutex_t*)(intptr_t)mutex);
    }
}

void spec_cond_signal(long long cond) {
    if (cond) pthread_cond_signal((pthread_cond_t*)(intptr_t)cond);
}

void spec_cond_broadcast(long long cond) {
    if (cond) pthread_cond_broadcast((pthread_cond_t*)(intptr_t)cond);
}
#endif

long long spec_pal_cpu_has_simd(void) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__aarch64__) || defined(_M_ARM64)
    return 1;
#else
    return 0;
#endif
}

long long spec_pal_cpu_has_avx2(void) {
#if (defined(__x86_64__) || defined(__i386__)) && (defined(__GNUC__) || defined(__clang__))
    return __builtin_cpu_supports("avx2") ? 1 : 0;
#else
    return 0;
#endif
}

#endif /* !defined(__APPLE__) */
