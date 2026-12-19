#if defined(_WIN32)
long long spec_pal_process_execute_cstr(long long cmd_cstr, long long argv_addr, long long nargs_ll) {
    const char* cc = (const char*)(intptr_t)cmd_cstr;
    if (!cc || !*cc) return -1;
    const char** raw_args = (const char**)(intptr_t)argv_addr;
    size_t nargs = (nargs_ll > 0 && raw_args) ? (size_t)nargs_ll : 0;
    size_t total_len = strlen(cc) + 1;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        total_len += strlen(a) * 2 + 4;
    }
    char* cmd_line = (char*)spec_xmalloc(total_len + 1);
    char* w = cmd_line;
    size_t cmd_len = strlen(cc);
    memcpy(w, cc, cmd_len);
    w += cmd_len;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        *w++ = ' ';
        bool needs_quote = (*a == 0);
        for (size_t k = 0; a[k]; k++) {
            if (a[k] == ' ' || a[k] == '\t' || a[k] == '\n' || a[k] == '\v' || a[k] == '\"') {
                needs_quote = true;
                break;
            }
        }
        if (!needs_quote) {
            size_t alen = strlen(a);
            memcpy(w, a, alen);
            w += alen;
        } else {
            *w++ = '\"';
            size_t slashes = 0;
            for (size_t k = 0; a[k]; k++) {
                if (a[k] == '\\') {
                    slashes++;
                } else if (a[k] == '\"') {
                    for (size_t s = 0; s < slashes * 2 + 1; s++) *w++ = '\\';
                    *w++ = '\"';
                    slashes = 0;
                } else {
                    for (size_t s = 0; s < slashes; s++) *w++ = '\\';
                    *w++ = a[k];
                    slashes = 0;
                }
            }
            for (size_t s = 0; s < slashes * 2; s++) *w++ = '\\';
            *w++ = '\"';
        }
    }
    *w = 0;
    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    memset(&si, 0, sizeof(si));
    si.cb = sizeof(si);
    memset(&pi, 0, sizeof(pi));
    DWORD exit_code = 1;
    wchar_t* wcmd = spec_win_utf8_to_wide(cmd_line);
    if (wcmd && CreateProcessW(NULL, wcmd, NULL, NULL, TRUE, 0, NULL, NULL, &si, &pi)) {
        free(wcmd);
        WaitForSingleObject(pi.hProcess, INFINITE);
        GetExitCodeProcess(pi.hProcess, &exit_code);
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
        free(cmd_line);
        return (long long)exit_code;
    }
    free(wcmd);
    int status = system(cmd_line);
    free(cmd_line);
    return (long long)status;
}

void spec_pal_process_measure_cstr(long long cmd_cstr, long long argv_addr, long long nargs_ll, long long out_addr) {
    long long* out = (long long*)(intptr_t)out_addr;
    long long exit_code = -1;
    long long wall_us = 0;
    long long cpu_us = 0;
    long long rss_kb = 0;
    const char* cc = (const char*)(intptr_t)cmd_cstr;
    if (!cc || !*cc) {
        if (out) { out[0] = exit_code; out[1] = wall_us; out[2] = cpu_us; out[3] = rss_kb; }
        return;
    }
    const char** raw_args = (const char**)(intptr_t)argv_addr;
    size_t nargs = (nargs_ll > 0 && raw_args) ? (size_t)nargs_ll : 0;
    fflush(stdout);
    fflush(stderr);
    size_t total_len = strlen(cc) + 1;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        total_len += strlen(a) * 2 + 4;
    }
    char* cmd_line = (char*)spec_xmalloc(total_len + 1);
    char* w = cmd_line;
    size_t cmd_len = strlen(cc);
    memcpy(w, cc, cmd_len);
    w += cmd_len;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        *w++ = ' ';
        bool needs_quote = (*a == 0);
        for (size_t k = 0; a[k]; k++) {
            if (a[k] == ' ' || a[k] == '\t' || a[k] == '\n' || a[k] == '\v' || a[k] == '\"') {
                needs_quote = true;
                break;
            }
        }
        if (!needs_quote) {
            size_t alen = strlen(a);
            memcpy(w, a, alen);
            w += alen;
        } else {
            *w++ = '\"';
            size_t slashes = 0;
            for (size_t k = 0; a[k]; k++) {
                if (a[k] == '\\') {
                    slashes++;
                } else if (a[k] == '\"') {
                    for (size_t s = 0; s < slashes * 2 + 1; s++) *w++ = '\\';
                    *w++ = '\"';
                    slashes = 0;
                } else {
                    for (size_t s = 0; s < slashes; s++) *w++ = '\\';
                    *w++ = a[k];
                    slashes = 0;
                }
            }
            for (size_t s = 0; s < slashes * 2; s++) *w++ = '\\';
            *w++ = '\"';
        }
    }
    *w = 0;
    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    memset(&si, 0, sizeof(si));
    si.cb = sizeof(si);
    memset(&pi, 0, sizeof(pi));
    LARGE_INTEGER freq, q0, q1;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&q0);
    wchar_t* wcmd = spec_win_utf8_to_wide(cmd_line);
    if (wcmd && CreateProcessW(NULL, wcmd, NULL, NULL, TRUE, 0, NULL, NULL, &si, &pi)) {
        WaitForSingleObject(pi.hProcess, INFINITE);
        QueryPerformanceCounter(&q1);
        DWORD dw_exit = 1;
        if (GetExitCodeProcess(pi.hProcess, &dw_exit)) exit_code = (long long)dw_exit;
        FILETIME ft_create, ft_exit, ft_kernel, ft_user;
        if (GetProcessTimes(pi.hProcess, &ft_create, &ft_exit, &ft_kernel, &ft_user)) {
            ULARGE_INTEGER uk, uu;
            uk.LowPart = ft_kernel.dwLowDateTime;
            uk.HighPart = ft_kernel.dwHighDateTime;
            uu.LowPart = ft_user.dwLowDateTime;
            uu.HighPart = ft_user.dwHighDateTime;
            cpu_us = (long long)((uk.QuadPart + uu.QuadPart) / 10ULL);
        }
        PROCESS_MEMORY_COUNTERS pmc;
        memset(&pmc, 0, sizeof(pmc));
        pmc.cb = sizeof(pmc);
        if (GetProcessMemoryInfo(pi.hProcess, &pmc, sizeof(pmc))) {
            rss_kb = (long long)(pmc.PeakWorkingSetSize / 1024ULL);
        }
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
        if (freq.QuadPart > 0) {
            wall_us = (long long)(((q1.QuadPart - q0.QuadPart) * 1000000LL) / freq.QuadPart);
        }
    }
    free(wcmd);
    free(cmd_line);
    if (out) { out[0] = exit_code; out[1] = wall_us; out[2] = cpu_us; out[3] = rss_kb; }
}

long long spec_process_get_pid(void) {
    return (long long)GetCurrentProcessId();
}

long long spec_pal_os_name(void) {
    return (long long)(intptr_t)"windows";
}
#elif defined(__APPLE__) && defined(__MACH__)
long long spec_pal_process_execute_cstr(long long cmd_cstr, long long argv_addr, long long nargs_ll) {
    const char* cc = (const char*)(intptr_t)cmd_cstr;
    if (!cc || !*cc) return -1;
    const char** raw_args = (const char**)(intptr_t)argv_addr;
    size_t nargs = (nargs_ll > 0 && raw_args) ? (size_t)nargs_ll : 0;
    size_t total_len = strlen(cc) + 1;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        size_t quotes = 0;
        for (size_t k = 0; a[k]; k++) if (a[k] == 39) quotes++;
        total_len += strlen(a) + 3 * quotes + 3;
    }
    char* cmd_line = (char*)spec_xmalloc(total_len + 1);
    char* w = cmd_line;
    size_t cmd_len = strlen(cc);
    memcpy(w, cc, cmd_len);
    w += cmd_len;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        *w++ = ' ';
        *w++ = 39;
        for (size_t k = 0; a[k]; k++) {
            if (a[k] == 39) { *w++ = 39; *w++ = 92; *w++ = 39; *w++ = 39; }
            else *w++ = a[k];
        }
        *w++ = 39;
    }
    *w = 0;
    int status = system(cmd_line);
    free(cmd_line);
    if (status == -1) return -1;
    if (WIFSIGNALED(status)) return 128 + (long long)WTERMSIG(status);
    return (long long)WEXITSTATUS(status);
}

void spec_pal_process_measure_cstr(long long cmd_cstr, long long argv_addr, long long nargs_ll, long long out_addr) {
    long long* out = (long long*)(intptr_t)out_addr;
    long long exit_code = -1;
    long long wall_us = 0;
    long long cpu_us = 0;
    long long rss_kb = 0;
    const char* cc = (const char*)(intptr_t)cmd_cstr;
    if (!cc || !*cc) {
        if (out) { out[0] = exit_code; out[1] = wall_us; out[2] = cpu_us; out[3] = rss_kb; }
        return;
    }
    const char** raw_args = (const char**)(intptr_t)argv_addr;
    size_t nargs = (nargs_ll > 0 && raw_args) ? (size_t)nargs_ll : 0;
    fflush(stdout);
    fflush(stderr);
    char** argv_exec = (char**)spec_xmalloc((nargs + 2) * sizeof(char*));
    argv_exec[0] = (char*)cc;
    for (size_t i = 0; i < nargs; i++) {
        argv_exec[i + 1] = (char*)(raw_args[i] ? raw_args[i] : "");
    }
    argv_exec[nargs + 1] = NULL;
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    pid_t pid = fork();
    if (pid == 0) {
        execvp(cc, argv_exec);
        _exit(127);
    } else if (pid > 0) {
        int status = 0;
        struct rusage ru;
        memset(&ru, 0, sizeof(ru));
        pid_t wres;
        do {
            wres = wait4(pid, &status, 0, &ru);
        } while (wres == -1 && errno == EINTR);
        clock_gettime(CLOCK_MONOTONIC, &t1);
        fflush(stdout);
        fflush(stderr);
        wall_us = (long long)(t1.tv_sec - t0.tv_sec) * 1000000LL + (long long)(t1.tv_nsec - t0.tv_nsec) / 1000LL;
        if (wall_us < 0) wall_us = 0;
        if (wres > 0) {
            cpu_us = (long long)(ru.ru_utime.tv_sec + ru.ru_stime.tv_sec) * 1000000LL + (long long)(ru.ru_utime.tv_usec + ru.ru_stime.tv_usec);
            rss_kb = (long long)ru.ru_maxrss / 1024;
            if (WIFEXITED(status)) exit_code = (long long)WEXITSTATUS(status);
            else if (WIFSIGNALED(status)) exit_code = 128 + (long long)WTERMSIG(status);
        }
    }
    free(argv_exec);
    if (out) { out[0] = exit_code; out[1] = wall_us; out[2] = cpu_us; out[3] = rss_kb; }
}

long long spec_process_get_pid(void) {
    return (long long)getpid();
}

long long spec_pal_os_name(void) {
    return (long long)(intptr_t)"macos";
}
#elif defined(__linux__)
long long spec_pal_process_execute_cstr(long long cmd_cstr, long long argv_addr, long long nargs_ll) {
    const char* cc = (const char*)(intptr_t)cmd_cstr;
    if (!cc || !*cc) return -1;
    const char** raw_args = (const char**)(intptr_t)argv_addr;
    size_t nargs = (nargs_ll > 0 && raw_args) ? (size_t)nargs_ll : 0;
    size_t total_len = strlen(cc) + 1;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        size_t quotes = 0;
        for (size_t k = 0; a[k]; k++) if (a[k] == 39) quotes++;
        total_len += strlen(a) + 3 * quotes + 3;
    }
    char* cmd_line = (char*)spec_xmalloc(total_len + 1);
    char* w = cmd_line;
    size_t cmd_len = strlen(cc);
    memcpy(w, cc, cmd_len);
    w += cmd_len;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        *w++ = ' ';
        *w++ = 39;
        for (size_t k = 0; a[k]; k++) {
            if (a[k] == 39) { *w++ = 39; *w++ = 92; *w++ = 39; *w++ = 39; }
            else *w++ = a[k];
        }
        *w++ = 39;
    }
    *w = 0;
    int status = system(cmd_line);
    free(cmd_line);
    if (status == -1) return -1;
    if (WIFSIGNALED(status)) return 128 + (long long)WTERMSIG(status);
    return (long long)WEXITSTATUS(status);
}

void spec_pal_process_measure_cstr(long long cmd_cstr, long long argv_addr, long long nargs_ll, long long out_addr) {
    long long* out = (long long*)(intptr_t)out_addr;
    long long exit_code = -1;
    long long wall_us = 0;
    long long cpu_us = 0;
    long long rss_kb = 0;
    const char* cc = (const char*)(intptr_t)cmd_cstr;
    if (!cc || !*cc) {
        if (out) { out[0] = exit_code; out[1] = wall_us; out[2] = cpu_us; out[3] = rss_kb; }
        return;
    }
    const char** raw_args = (const char**)(intptr_t)argv_addr;
    size_t nargs = (nargs_ll > 0 && raw_args) ? (size_t)nargs_ll : 0;
    fflush(stdout);
    fflush(stderr);
    char** argv_exec = (char**)spec_xmalloc((nargs + 2) * sizeof(char*));
    argv_exec[0] = (char*)cc;
    for (size_t i = 0; i < nargs; i++) {
        argv_exec[i + 1] = (char*)(raw_args[i] ? raw_args[i] : "");
    }
    argv_exec[nargs + 1] = NULL;
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    pid_t pid = fork();
    if (pid == 0) {
        execvp(cc, argv_exec);
        _exit(127);
    } else if (pid > 0) {
        int status = 0;
        struct rusage ru;
        memset(&ru, 0, sizeof(ru));
        pid_t wres;
        do {
            wres = wait4(pid, &status, 0, &ru);
        } while (wres == -1 && errno == EINTR);
        clock_gettime(CLOCK_MONOTONIC, &t1);
        fflush(stdout);
        fflush(stderr);
        wall_us = (long long)(t1.tv_sec - t0.tv_sec) * 1000000LL + (long long)(t1.tv_nsec - t0.tv_nsec) / 1000LL;
        if (wall_us < 0) wall_us = 0;
        if (wres > 0) {
            cpu_us = (long long)(ru.ru_utime.tv_sec + ru.ru_stime.tv_sec) * 1000000LL + (long long)(ru.ru_utime.tv_usec + ru.ru_stime.tv_usec);
            rss_kb = (long long)ru.ru_maxrss;
            if (WIFEXITED(status)) exit_code = (long long)WEXITSTATUS(status);
            else if (WIFSIGNALED(status)) exit_code = 128 + (long long)WTERMSIG(status);
        }
    }
    free(argv_exec);
    if (out) { out[0] = exit_code; out[1] = wall_us; out[2] = cpu_us; out[3] = rss_kb; }
}

long long spec_process_get_pid(void) {
    return (long long)getpid();
}

long long spec_pal_os_name(void) {
    return (long long)(intptr_t)"linux";
}
#endif

void spec_process_sleep(long long ms) {
    if (ms > 0) spec_time_sleep_ns(ms * 1000000LL);
}

long long spec_pal_getenv(long long key_cstr) {
    const char* k = (const char*)(intptr_t)key_cstr;
    if (!k || !*k) return 0;
    const char* val = getenv(k);
    return (long long)(intptr_t)val;
}

long long spec_clock_ms(void) {
    return spec_time_monotonic_ns() / 1000000LL;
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

long long spec_pal_pid_rss_kb(long long pid_ll) {
    if (pid_ll <= 0) return 0;
#if defined(_WIN32)
    HANDLE hp = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, FALSE, (DWORD)pid_ll);
    if (!hp) return 0;
    PROCESS_MEMORY_COUNTERS pmc;
    memset(&pmc, 0, sizeof(pmc));
    long long kb = 0;
    if (GetProcessMemoryInfo(hp, &pmc, sizeof(pmc))) {
        kb = (long long)(pmc.WorkingSetSize / 1024);
    }
    CloseHandle(hp);
    return kb;
#elif defined(__APPLE__)
    struct proc_taskinfo ti;
    int r = proc_pidinfo((int)pid_ll, PROC_PIDTASKINFO, 0, &ti, (int)sizeof(ti));
    if (r <= 0) return 0;
    return (long long)(ti.pti_resident_size / 1024ULL);
#else
    char path[64];
    snprintf(path, sizeof(path), "/proc/%lld/statm", pid_ll);
    FILE* f = fopen(path, "r");
    if (!f) return 0;
    long long size_pg = 0, rss_pg = 0;
    int got = fscanf(f, "%lld %lld", &size_pg, &rss_pg);
    fclose(f);
    if (got < 2 || rss_pg <= 0) return 0;
    long long pg = spec_pal_get_page_size();
    return (rss_pg * pg) / 1024LL;
#endif
}

long long spec_pal_pid_cpu_us(long long pid_ll) {
    if (pid_ll <= 0) return 0;
#if defined(_WIN32)
    HANDLE hp = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, (DWORD)pid_ll);
    if (!hp) return 0;
    FILETIME ft_c, ft_e, ft_k, ft_u;
    long long us = 0;
    if (GetProcessTimes(hp, &ft_c, &ft_e, &ft_k, &ft_u)) {
        ULARGE_INTEGER k, u;
        k.LowPart = ft_k.dwLowDateTime; k.HighPart = ft_k.dwHighDateTime;
        u.LowPart = ft_u.dwLowDateTime; u.HighPart = ft_u.dwHighDateTime;
        us = (long long)((k.QuadPart + u.QuadPart) / 10ULL);
    }
    CloseHandle(hp);
    return us;
#elif defined(__APPLE__)
    struct proc_taskinfo ti;
    int r = proc_pidinfo((int)pid_ll, PROC_PIDTASKINFO, 0, &ti, (int)sizeof(ti));
    if (r <= 0) return 0;
    mach_timebase_info_data_t tb;
    mach_timebase_info(&tb);
    uint64_t ticks = ti.pti_total_user + ti.pti_total_system;
    if (tb.denom == 0) return (long long)(ticks / 1000ULL);
    return (long long)((ticks * tb.numer) / (tb.denom * 1000ULL));
#else
    char path[64];
    snprintf(path, sizeof(path), "/proc/%lld/stat", pid_ll);
    FILE* f = fopen(path, "r");
    if (!f) return 0;
    char buf[1024];
    size_t n = fread(buf, 1, sizeof(buf) - 1, f);
    fclose(f);
    if (n == 0) return 0;
    buf[n] = '\0';
    char* rp = strrchr(buf, ')');
    if (!rp || !rp[1]) return 0;
    const char* p = rp + 2;
    unsigned long long utime = 0, stime = 0;
    char state = 0;
    long long dummy = 0;
    int got = sscanf(
        p,
        "%c %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %llu %llu",
        &state, &dummy, &dummy, &dummy, &dummy, &dummy, &dummy, &dummy, &dummy, &dummy, &dummy,
        &utime, &stime
    );
    if (got < 13) return 0;
    long hz = sysconf(_SC_CLK_TCK);
    if (hz <= 0) hz = 100;
    return (long long)(((utime + stime) * 1000000ULL) / (unsigned long long)hz);
#endif
}

long long spec_pal_pid_threads(long long pid_ll) {
    if (pid_ll <= 0) return 0;
#if defined(_WIN32)
    return 0;
#elif defined(__APPLE__)
    struct proc_taskinfo ti;
    int r = proc_pidinfo((int)pid_ll, PROC_PIDTASKINFO, 0, &ti, (int)sizeof(ti));
    if (r <= 0) return 0;
    return (long long)ti.pti_threadnum;
#else
    char path[64];
    snprintf(path, sizeof(path), "/proc/%lld/stat", pid_ll);
    FILE* f = fopen(path, "r");
    if (!f) return 0;
    char buf[1024];
    size_t n = fread(buf, 1, sizeof(buf) - 1, f);
    fclose(f);
    if (n == 0) return 0;
    buf[n] = '\0';
    char* rp = strrchr(buf, ')');
    if (!rp || !rp[1]) return 0;
    const char* p = rp + 2;
    char state = 0;
    long long d = 0, threads = 0;
    int got = sscanf(
        p,
        "%c %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld",
        &state, &d, &d, &d, &d, &d, &d, &d, &d, &d, &d, &d, &d, &d, &d, &d, &d, &threads
    );
    if (got < 18 || threads < 0) return 0;
    return threads;
#endif
}

long long spec_monitor_avg_cpu_pct(void) {
    if (_spec_mon_total_wall_us <= 0) return 0;
    return (_spec_mon_total_cpu_us * 100) / _spec_mon_total_wall_us;
}

long long spec_monitor_peak_cpu_pct(void) {
    return _spec_mon_peak_cpu_pct;
}

long long spec_monitor_avg_mem_kb(void) {
    long long count = _spec_mon_sample_count;
    if (count <= 0) return _spec_mon_peak_mem_kb;
    return _spec_mon_mem_sum_kb / count;
}

long long spec_monitor_peak_mem_kb(void) {
    return _spec_mon_peak_mem_kb;
}

void spec_monitor_start(void) {
    int expected = 0;
    if (!atomic_compare_exchange_strong(&_spec_mon_state, &expected, 1)) {
        _spec_mon_state = 0;
        return;
    }
    _spec_mon_sample_count = 0;
    _spec_mon_mem_sum_kb = 0;
    _spec_mon_peak_mem_kb = 0;
    _spec_mon_peak_cpu_pct = 0;

    _spec_mon_start_wall_us = spec_time_monotonic_ns() / 1000LL;
    _spec_mon_start_cpu_us = spec_pal_get_cpu_time_us();

    long long page_size = spec_pal_get_page_size();
    long long last_wall_us = _spec_mon_start_wall_us;
    long long last_cpu_us = _spec_mon_start_cpu_us;

    while (atomic_load(&_spec_mon_state) == 1) {
        for (int s = 0; s < 4 && atomic_load(&_spec_mon_state) == 1; s++) {
            spec_time_sleep_ns(5000000LL);
        }
        if (atomic_load(&_spec_mon_state) != 1) break;

        long long cur_rss_kb = spec_pal_get_current_rss_kb(page_size);
        if (cur_rss_kb > 0) {
            _spec_mon_mem_sum_kb += cur_rss_kb;
            _spec_mon_sample_count++;
            if (cur_rss_kb > _spec_mon_peak_mem_kb) {
                _spec_mon_peak_mem_kb = cur_rss_kb;
            }
        }

        long long now_wall_us = spec_time_monotonic_ns() / 1000LL;
        long long now_cpu_us = spec_pal_get_cpu_time_us();

        long long d_wall = now_wall_us - last_wall_us;
        long long d_cpu = now_cpu_us - last_cpu_us;
        if (d_wall >= 15000) {
            long long cpu_pct = (d_cpu * 100) / d_wall;
            if (cpu_pct > _spec_mon_peak_cpu_pct) {
                _spec_mon_peak_cpu_pct = cpu_pct;
            }
            last_wall_us = now_wall_us;
            last_cpu_us = now_cpu_us;
        }
    }
    _spec_mon_state = 0;
}

void spec_monitor_stop(void) {
    atomic_store(&_spec_mon_state, 2);

    long long end_wall_us = spec_time_monotonic_ns() / 1000LL;
    long long end_cpu_us = spec_pal_get_cpu_time_us();

    _spec_mon_total_wall_us = end_wall_us - _spec_mon_start_wall_us;
    _spec_mon_total_cpu_us = end_cpu_us - _spec_mon_start_cpu_us;

    long long peak_ru = spec_pal_get_peak_rss_kb();
    if (peak_ru > _spec_mon_peak_mem_kb) {
        _spec_mon_peak_mem_kb = peak_ru;
    }
    long long avg_cpu = spec_monitor_avg_cpu_pct();
    if (avg_cpu > _spec_mon_peak_cpu_pct) {
        _spec_mon_peak_cpu_pct = avg_cpu;
    }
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

/* ============================================================================
 * Interactive PTY (Pseudo-Terminal) PAL
 * ============================================================================ */
#if !defined(_WIN32)
#include <fcntl.h>
#include <signal.h>
#include <termios.h>
#include <sys/ioctl.h>

typedef struct {
    int master_fd;
    pid_t child_pid;
    int alive;
    int exit_code;
} SpecPtyHandle;

long long spec_pal_pty_spawn(long long cmd_cstr, long long argv_addr, long long nargs_ll, long long cwd_cstr, long long cols_ll, long long rows_ll) {
    const char* cmd = (const char*)(intptr_t)cmd_cstr;
    if (!cmd || !*cmd) return 0;
    const char* cwd = (const char*)(intptr_t)cwd_cstr;
    int cols = (int)(cols_ll > 0 ? cols_ll : 80);
    int rows = (int)(rows_ll > 0 ? rows_ll : 24);

    int master_fd = posix_openpt(O_RDWR | O_NOCTTY);
    if (master_fd < 0) return 0;
    if (grantpt(master_fd) != 0 || unlockpt(master_fd) != 0) {
        close(master_fd);
        return 0;
    }
    const char* slave_name = ptsname(master_fd);
    if (!slave_name) {
        close(master_fd);
        return 0;
    }
    char slave_copy[256];
    strncpy(slave_copy, slave_name, sizeof(slave_copy) - 1);
    slave_copy[sizeof(slave_copy) - 1] = '\0';

    struct winsize ws;
    memset(&ws, 0, sizeof(ws));
    ws.ws_col = (unsigned short)cols;
    ws.ws_row = (unsigned short)rows;
    ioctl(master_fd, TIOCSWINSZ, &ws);

    long long nargs = nargs_ll > 0 ? nargs_ll : 0;
    char** argv_exec = (char**)malloc((size_t)(nargs + 2) * sizeof(char*));
    if (!argv_exec) {
        close(master_fd);
        return 0;
    }
    argv_exec[0] = (char*)cmd;
    if (argv_addr && nargs > 0) {
        long long* raw = (long long*)(intptr_t)argv_addr;
        for (long long i = 0; i < nargs; i++) {
            argv_exec[i + 1] = (char*)(intptr_t)raw[i];
        }
    }
    argv_exec[nargs + 1] = NULL;

    pid_t pid = fork();
    if (pid < 0) {
        free(argv_exec);
        close(master_fd);
        return 0;
    }
    if (pid == 0) {
        close(master_fd);
        setsid();
        int slave_fd = open(slave_copy, O_RDWR);
        if (slave_fd < 0) _exit(126);
        ioctl(slave_fd, TIOCSCTTY, 0);
        ioctl(slave_fd, TIOCSWINSZ, &ws);
        dup2(slave_fd, STDIN_FILENO);
        dup2(slave_fd, STDOUT_FILENO);
        dup2(slave_fd, STDERR_FILENO);
        if (slave_fd > STDERR_FILENO) close(slave_fd);
        if (cwd && *cwd) {
            if (chdir(cwd) != 0) { /* ignore */ }
        }
        setenv("TERM", "xterm-256color", 1);
        setenv("COLORTERM", "truecolor", 1);
        execvp(cmd, argv_exec);
        _exit(127);
    }

    free(argv_exec);
    int flags = fcntl(master_fd, F_GETFL, 0);
    if (flags >= 0) fcntl(master_fd, F_SETFL, flags | O_NONBLOCK);

    SpecPtyHandle* h = (SpecPtyHandle*)malloc(sizeof(SpecPtyHandle));
    if (!h) {
        close(master_fd);
        kill(pid, SIGHUP);
        return 0;
    }
    h->master_fd = master_fd;
    h->child_pid = pid;
    h->alive = 1;
    h->exit_code = -1;
    return (long long)(intptr_t)h;
}

long long spec_pal_pty_read(long long handle_ll, long long buf_addr, long long max_len) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || h->master_fd < 0 || !buf_addr || max_len <= 0) return -1;
    ssize_t n = read(h->master_fd, (void*)(intptr_t)buf_addr, (size_t)max_len);
    if (n > 0) return (long long)n;
    if (n == 0) {
        h->alive = 0;
        return -1;
    }
    if (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR) return 0;
    h->alive = 0;
    return -1;
}

long long spec_pal_pty_write(long long handle_ll, long long buf_addr, long long len) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || h->master_fd < 0 || !buf_addr || len <= 0) return -1;
    ssize_t n = write(h->master_fd, (const void*)(intptr_t)buf_addr, (size_t)len);
    if (n >= 0) return (long long)n;
    if (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR) return 0;
    return -1;
}

long long spec_pal_pty_resize(long long handle_ll, long long cols_ll, long long rows_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || h->master_fd < 0 || cols_ll <= 0 || rows_ll <= 0) return -1;
    struct winsize ws;
    memset(&ws, 0, sizeof(ws));
    ws.ws_col = (unsigned short)cols_ll;
    ws.ws_row = (unsigned short)rows_ll;
    if (ioctl(h->master_fd, TIOCSWINSZ, &ws) != 0) return -1;
    if (h->child_pid > 0 && h->alive) {
        kill(-h->child_pid, SIGWINCH);
    }
    return 0;
}

long long spec_pal_pty_is_alive(long long handle_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || !h->alive || h->child_pid <= 0) return 0;
    int status = 0;
    pid_t res = waitpid(h->child_pid, &status, WNOHANG);
    if (res == 0) return 1;
    if (res > 0) {
        if (WIFEXITED(status)) h->exit_code = WEXITSTATUS(status);
        else if (WIFSIGNALED(status)) h->exit_code = 128 + WTERMSIG(status);
    }
    h->alive = 0;
    return 0;
}

long long spec_pal_pty_pid(long long handle_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || h->child_pid <= 0) return 0;
    return (long long)h->child_pid;
}

long long spec_pal_pty_exit_code(long long handle_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    if (h->exit_code < 0 && h->child_pid > 0) {
        int status = 0;
        pid_t res = waitpid(h->child_pid, &status, WNOHANG);
        if (res > 0) {
            if (WIFEXITED(status)) h->exit_code = WEXITSTATUS(status);
            else if (WIFSIGNALED(status)) h->exit_code = 128 + WTERMSIG(status);
            h->alive = 0;
        }
    }
    return (long long)h->exit_code;
}

void spec_pal_pty_close(long long handle_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h) return;
    if (h->master_fd >= 0) {
        close(h->master_fd);
        h->master_fd = -1;
    }
    if (h->child_pid > 0 && h->alive) {
        kill(h->child_pid, SIGHUP);
        int status = 0;
        waitpid(h->child_pid, &status, WNOHANG);
        h->alive = 0;
    }
    free(h);
}
#else
#ifndef PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE
#define PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE 0x00020016
#endif
#ifndef EXTENDED_STARTUPINFO_PRESENT
#define EXTENDED_STARTUPINFO_PRESENT 0x00080000
#endif

typedef HRESULT (WINAPI *PFN_CreatePseudoConsole)(COORD, HANDLE, HANDLE, DWORD, HPCON*);
typedef HRESULT (WINAPI *PFN_ResizePseudoConsole)(HPCON, COORD);
typedef void (WINAPI *PFN_ClosePseudoConsole)(HPCON);
typedef BOOL (WINAPI *PFN_InitializeProcThreadAttributeList)(LPPROC_THREAD_ATTRIBUTE_LIST, DWORD, DWORD, PSIZE_T);
typedef BOOL (WINAPI *PFN_UpdateProcThreadAttribute)(LPPROC_THREAD_ATTRIBUTE_LIST, DWORD, DWORD_PTR, PVOID, SIZE_T, PVOID, PSIZE_T);
typedef void (WINAPI *PFN_DeleteProcThreadAttributeList)(LPPROC_THREAD_ATTRIBUTE_LIST);

typedef struct {
    HPCON hpc;
    HANDLE in_write;
    HANDLE out_read;
    HANDLE h_process;
    HANDLE h_thread;
    int alive;
    int exit_code;
} SpecPtyHandle;

static char* _spec_win_build_cmdline(const char* cmd, long long argv_addr, long long nargs_ll) {
    const char** raw_args = (const char**)(intptr_t)argv_addr;
    size_t nargs = (nargs_ll > 0 && raw_args) ? (size_t)nargs_ll : 0;
    size_t total_len = strlen(cmd) * 2 + 4;
    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        total_len += strlen(a) * 2 + 4;
    }
    char* cmd_line = (char*)malloc(total_len + 1);
    if (!cmd_line) return NULL;
    char* w = cmd_line;

    bool cmd_quote = false;
    for (size_t k = 0; cmd[k]; k++) {
        if (cmd[k] == ' ' || cmd[k] == '\t' || cmd[k] == '\"') { cmd_quote = true; break; }
    }
    if (cmd_quote) *w++ = '\"';
    size_t clen = strlen(cmd);
    memcpy(w, cmd, clen);
    w += clen;
    if (cmd_quote) *w++ = '\"';

    for (size_t i = 0; i < nargs; i++) {
        const char* a = raw_args[i] ? raw_args[i] : "";
        *w++ = ' ';
        bool needs_quote = (*a == 0);
        for (size_t k = 0; a[k]; k++) {
            if (a[k] == ' ' || a[k] == '\t' || a[k] == '\n' || a[k] == '\v' || a[k] == '\"') {
                needs_quote = true;
                break;
            }
        }
        if (!needs_quote) {
            size_t alen = strlen(a);
            memcpy(w, a, alen);
            w += alen;
        } else {
            *w++ = '\"';
            size_t slashes = 0;
            for (size_t k = 0; a[k]; k++) {
                if (a[k] == '\\') {
                    slashes++;
                } else if (a[k] == '\"') {
                    for (size_t s = 0; s < slashes * 2 + 1; s++) *w++ = '\\';
                    *w++ = '\"';
                    slashes = 0;
                } else {
                    for (size_t s = 0; s < slashes; s++) *w++ = '\\';
                    *w++ = a[k];
                    slashes = 0;
                }
            }
            for (size_t s = 0; s < slashes * 2; s++) *w++ = '\\';
            *w++ = '\"';
        }
    }
    *w = '\0';
    return cmd_line;
}

static long long _spec_win_pipe_read_nb(HANDLE pipe_h, HANDLE proc_h, long long buf_addr, long long max_len, int* alive_out) {
    if (pipe_h == INVALID_HANDLE_VALUE || !buf_addr || max_len <= 0) return -1;
    DWORD avail = 0;
    if (!PeekNamedPipe(pipe_h, NULL, 0, NULL, &avail, NULL)) {
        DWORD err = GetLastError();
        if (err == ERROR_BROKEN_PIPE || err == ERROR_INVALID_HANDLE) {
            if (alive_out) *alive_out = 0;
            return -1;
        }
        return 0;
    }
    if (avail == 0) {
        if (proc_h != INVALID_HANDLE_VALUE && WaitForSingleObject(proc_h, 0) == WAIT_OBJECT_0) {
            if (alive_out) *alive_out = 0;
        }
        return 0;
    }
    DWORD to_read = (DWORD)max_len;
    if (avail < to_read) to_read = avail;
    DWORD nread = 0;
    if (!ReadFile(pipe_h, (void*)(intptr_t)buf_addr, to_read, &nread, NULL)) {
        DWORD err = GetLastError();
        if (err == ERROR_BROKEN_PIPE) {
            if (alive_out) *alive_out = 0;
            return -1;
        }
        return -1;
    }
    if (nread == 0) {
        if (alive_out) *alive_out = 0;
        return -1;
    }
    return (long long)nread;
}

long long spec_pal_pty_spawn(long long cmd_cstr, long long argv_addr, long long nargs_ll, long long cwd_cstr, long long cols_ll, long long rows_ll) {
    const char* cmd = (const char*)(intptr_t)cmd_cstr;
    if (!cmd || !*cmd) return 0;
    const char* cwd = (const char*)(intptr_t)cwd_cstr;
    SHORT cols = (SHORT)(cols_ll > 0 ? cols_ll : 80);
    SHORT rows = (SHORT)(rows_ll > 0 ? rows_ll : 24);

    HMODULE k32 = GetModuleHandleA("kernel32.dll");
    if (!k32) return 0;
    PFN_CreatePseudoConsole pCreatePC = (PFN_CreatePseudoConsole)(void*)GetProcAddress(k32, "CreatePseudoConsole");
    PFN_InitializeProcThreadAttributeList pInitAttr = (PFN_InitializeProcThreadAttributeList)(void*)GetProcAddress(k32, "InitializeProcThreadAttributeList");
    PFN_UpdateProcThreadAttribute pUpdAttr = (PFN_UpdateProcThreadAttribute)(void*)GetProcAddress(k32, "UpdateProcThreadAttribute");
    PFN_DeleteProcThreadAttributeList pDelAttr = (PFN_DeleteProcThreadAttributeList)(void*)GetProcAddress(k32, "DeleteProcThreadAttributeList");
    PFN_ClosePseudoConsole pClosePC = (PFN_ClosePseudoConsole)(void*)GetProcAddress(k32, "ClosePseudoConsole");
    if (!pCreatePC || !pInitAttr || !pUpdAttr || !pDelAttr || !pClosePC) return 0;

    HANDLE in_read = INVALID_HANDLE_VALUE, in_write = INVALID_HANDLE_VALUE;
    HANDLE out_read = INVALID_HANDLE_VALUE, out_write = INVALID_HANDLE_VALUE;
    if (!CreatePipe(&in_read, &in_write, NULL, 0)) return 0;
    if (!CreatePipe(&out_read, &out_write, NULL, 0)) {
        CloseHandle(in_read); CloseHandle(in_write);
        return 0;
    }

    COORD size = { cols, rows };
    HPCON hpc = NULL;
    if (FAILED(pCreatePC(size, in_read, out_write, 0, &hpc))) {
        CloseHandle(in_read); CloseHandle(in_write);
        CloseHandle(out_read); CloseHandle(out_write);
        return 0;
    }
    CloseHandle(in_read);
    CloseHandle(out_write);

    SIZE_T attr_size = 0;
    pInitAttr(NULL, 1, 0, &attr_size);
    LPPROC_THREAD_ATTRIBUTE_LIST attr_list = (LPPROC_THREAD_ATTRIBUTE_LIST)malloc(attr_size);
    if (!attr_list || !pInitAttr(attr_list, 1, 0, &attr_size)) {
        free(attr_list);
        pClosePC(hpc);
        CloseHandle(in_write);
        CloseHandle(out_read);
        return 0;
    }
    if (!pUpdAttr(attr_list, 0, PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE, hpc, sizeof(hpc), NULL, NULL)) {
        pDelAttr(attr_list);
        free(attr_list);
        pClosePC(hpc);
        CloseHandle(in_write);
        CloseHandle(out_read);
        return 0;
    }

    char* cmd_line = _spec_win_build_cmdline(cmd, argv_addr, nargs_ll);
    wchar_t* wcmd = cmd_line ? spec_win_utf8_to_wide(cmd_line) : NULL;
    wchar_t* wcwd = (cwd && *cwd) ? spec_win_utf8_to_wide(cwd) : NULL;
    free(cmd_line);
    if (!wcmd) {
        free(wcwd);
        pDelAttr(attr_list);
        free(attr_list);
        pClosePC(hpc);
        CloseHandle(in_write);
        CloseHandle(out_read);
        return 0;
    }

    STARTUPINFOEXW siex;
    memset(&siex, 0, sizeof(siex));
    siex.StartupInfo.cb = sizeof(siex);
    siex.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
    siex.lpAttributeList = attr_list;
    PROCESS_INFORMATION pi;
    memset(&pi, 0, sizeof(pi));

    BOOL ok = CreateProcessW(NULL, wcmd, NULL, NULL, FALSE, EXTENDED_STARTUPINFO_PRESENT, NULL, wcwd, &siex.StartupInfo, &pi);
    free(wcmd);
    free(wcwd);
    pDelAttr(attr_list);
    free(attr_list);

    if (!ok) {
        pClosePC(hpc);
        CloseHandle(in_write);
        CloseHandle(out_read);
        return 0;
    }

    SpecPtyHandle* h = (SpecPtyHandle*)malloc(sizeof(SpecPtyHandle));
    if (!h) {
        TerminateProcess(pi.hProcess, 1);
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
        pClosePC(hpc);
        CloseHandle(in_write);
        CloseHandle(out_read);
        return 0;
    }
    h->hpc = hpc;
    h->in_write = in_write;
    h->out_read = out_read;
    h->h_process = pi.hProcess;
    h->h_thread = pi.hThread;
    h->alive = 1;
    h->exit_code = -1;
    return (long long)(intptr_t)h;
}

long long spec_pal_pty_read(long long handle_ll, long long buf_addr, long long max_len) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    return _spec_win_pipe_read_nb(h->out_read, h->h_process, buf_addr, max_len, &h->alive);
}

long long spec_pal_pty_write(long long handle_ll, long long buf_addr, long long len) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || h->in_write == INVALID_HANDLE_VALUE || !buf_addr || len <= 0) return -1;
    DWORD written = 0;
    if (!WriteFile(h->in_write, (const void*)(intptr_t)buf_addr, (DWORD)len, &written, NULL)) return -1;
    return (long long)written;
}

long long spec_pal_pty_resize(long long handle_ll, long long cols_ll, long long rows_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || !h->hpc || cols_ll <= 0 || rows_ll <= 0) return -1;
    HMODULE k32 = GetModuleHandleA("kernel32.dll");
    PFN_ResizePseudoConsole pResizePC = k32 ? (PFN_ResizePseudoConsole)(void*)GetProcAddress(k32, "ResizePseudoConsole") : NULL;
    if (!pResizePC) return -1;
    COORD size = { (SHORT)cols_ll, (SHORT)rows_ll };
    return SUCCEEDED(pResizePC(h->hpc, size)) ? 0 : -1;
}

long long spec_pal_pty_is_alive(long long handle_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || !h->alive || h->h_process == INVALID_HANDLE_VALUE) return 0;
    if (WaitForSingleObject(h->h_process, 0) == WAIT_OBJECT_0) {
        DWORD ec = 0;
        if (GetExitCodeProcess(h->h_process, &ec) && ec != STILL_ACTIVE) {
            h->exit_code = (int)ec;
        }
        h->alive = 0;
        return 0;
    }
    return 1;
}

long long spec_pal_pty_pid(long long handle_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h || h->h_process == INVALID_HANDLE_VALUE) return 0;
    return (long long)GetProcessId(h->h_process);
}

long long spec_pal_pty_exit_code(long long handle_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    if (h->exit_code < 0 && h->h_process != INVALID_HANDLE_VALUE) {
        DWORD ec = 0;
        if (GetExitCodeProcess(h->h_process, &ec) && ec != STILL_ACTIVE) {
            h->exit_code = (int)ec;
            h->alive = 0;
        }
    }
    return (long long)h->exit_code;
}

void spec_pal_pty_close(long long handle_ll) {
    SpecPtyHandle* h = (SpecPtyHandle*)(intptr_t)handle_ll;
    if (!h) return;
    HMODULE k32 = GetModuleHandleA("kernel32.dll");
    PFN_ClosePseudoConsole pClosePC = k32 ? (PFN_ClosePseudoConsole)(void*)GetProcAddress(k32, "ClosePseudoConsole") : NULL;
    if (h->hpc && pClosePC) {
        pClosePC(h->hpc);
        h->hpc = NULL;
    }
    if (h->in_write != INVALID_HANDLE_VALUE) { CloseHandle(h->in_write); h->in_write = INVALID_HANDLE_VALUE; }
    if (h->out_read != INVALID_HANDLE_VALUE) { CloseHandle(h->out_read); h->out_read = INVALID_HANDLE_VALUE; }
    if (h->h_process != INVALID_HANDLE_VALUE) {
        if (WaitForSingleObject(h->h_process, 50) != WAIT_OBJECT_0) {
            TerminateProcess(h->h_process, 1);
            WaitForSingleObject(h->h_process, 50);
        }
        CloseHandle(h->h_process);
        h->h_process = INVALID_HANDLE_VALUE;
    }
    if (h->h_thread != INVALID_HANDLE_VALUE) { CloseHandle(h->h_thread); h->h_thread = INVALID_HANDLE_VALUE; }
    h->alive = 0;
    free(h);
}
#endif

/* ============================================================================
 * Bidirectional Async Process Pipe PAL (stdin / stdout / stderr)
 * ============================================================================ */
#if !defined(_WIN32)
typedef struct {
    int in_fd;
    int out_fd;
    int err_fd;
    pid_t child_pid;
    int alive;
    int exit_code;
} SpecPipeHandle;

long long spec_pal_pipe_spawn(long long cmd_cstr, long long argv_addr, long long nargs_ll, long long cwd_cstr) {
    const char* cmd = (const char*)(intptr_t)cmd_cstr;
    if (!cmd || !*cmd) return 0;
    const char* cwd = (const char*)(intptr_t)cwd_cstr;

    int in_pipe[2] = {-1, -1};
    int out_pipe[2] = {-1, -1};
    int err_pipe[2] = {-1, -1};
    if (pipe(in_pipe) != 0) return 0;
    if (pipe(out_pipe) != 0) {
        close(in_pipe[0]); close(in_pipe[1]);
        return 0;
    }
    if (pipe(err_pipe) != 0) {
        close(in_pipe[0]); close(in_pipe[1]);
        close(out_pipe[0]); close(out_pipe[1]);
        return 0;
    }

    long long nargs = nargs_ll > 0 ? nargs_ll : 0;
    char** argv_exec = (char**)malloc((size_t)(nargs + 2) * sizeof(char*));
    if (!argv_exec) {
        close(in_pipe[0]); close(in_pipe[1]);
        close(out_pipe[0]); close(out_pipe[1]);
        close(err_pipe[0]); close(err_pipe[1]);
        return 0;
    }
    argv_exec[0] = (char*)cmd;
    if (argv_addr && nargs > 0) {
        long long* raw = (long long*)(intptr_t)argv_addr;
        for (long long i = 0; i < nargs; i++) {
            argv_exec[i + 1] = (char*)(intptr_t)raw[i];
        }
    }
    argv_exec[nargs + 1] = NULL;

    pid_t pid = fork();
    if (pid < 0) {
        free(argv_exec);
        close(in_pipe[0]); close(in_pipe[1]);
        close(out_pipe[0]); close(out_pipe[1]);
        close(err_pipe[0]); close(err_pipe[1]);
        return 0;
    }
    if (pid == 0) {
        close(in_pipe[1]);
        close(out_pipe[0]);
        close(err_pipe[0]);
        dup2(in_pipe[0], STDIN_FILENO);
        dup2(out_pipe[1], STDOUT_FILENO);
        dup2(err_pipe[1], STDERR_FILENO);
        close(in_pipe[0]);
        close(out_pipe[1]);
        close(err_pipe[1]);
        if (cwd && *cwd) {
            if (chdir(cwd) != 0) { /* ignore */ }
        }
        execvp(cmd, argv_exec);
        _exit(127);
    }

    free(argv_exec);
    close(in_pipe[0]);
    close(out_pipe[1]);
    close(err_pipe[1]);

    int out_fl = fcntl(out_pipe[0], F_GETFL, 0);
    if (out_fl >= 0) fcntl(out_pipe[0], F_SETFL, out_fl | O_NONBLOCK);
    int err_fl = fcntl(err_pipe[0], F_GETFL, 0);
    if (err_fl >= 0) fcntl(err_pipe[0], F_SETFL, err_fl | O_NONBLOCK);

    SpecPipeHandle* h = (SpecPipeHandle*)malloc(sizeof(SpecPipeHandle));
    if (!h) {
        close(in_pipe[1]);
        close(out_pipe[0]);
        close(err_pipe[0]);
        kill(pid, SIGTERM);
        return 0;
    }
    h->in_fd = in_pipe[1];
    h->out_fd = out_pipe[0];
    h->err_fd = err_pipe[0];
    h->child_pid = pid;
    h->alive = 1;
    h->exit_code = -1;
    return (long long)(intptr_t)h;
}

static long long _spec_pipe_read_fd(int fd, long long buf_addr, long long max_len) {
    if (fd < 0 || !buf_addr || max_len <= 0) return -1;
    ssize_t n = read(fd, (void*)(intptr_t)buf_addr, (size_t)max_len);
    if (n > 0) return (long long)n;
    if (n == 0) return -1;
    if (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR) return 0;
    return -1;
}

long long spec_pal_pipe_read(long long handle_ll, long long buf_addr, long long max_len) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    return _spec_pipe_read_fd(h->out_fd, buf_addr, max_len);
}

long long spec_pal_pipe_read_err(long long handle_ll, long long buf_addr, long long max_len) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    return _spec_pipe_read_fd(h->err_fd, buf_addr, max_len);
}

long long spec_pal_pipe_write(long long handle_ll, long long buf_addr, long long len) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h || h->in_fd < 0 || !buf_addr || len <= 0) return -1;
    signal(SIGPIPE, SIG_IGN);
    const char* p = (const char*)(intptr_t)buf_addr;
    size_t left = (size_t)len;
    size_t total = 0;
    while (left > 0) {
        ssize_t n = write(h->in_fd, p + total, left);
        if (n > 0) {
            total += (size_t)n;
            left -= (size_t)n;
        } else if (n < 0 && errno == EINTR) {
            continue;
        } else {
            return total > 0 ? (long long)total : -1;
        }
    }
    return (long long)total;
}

long long spec_pal_pipe_is_alive(long long handle_ll) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h || !h->alive || h->child_pid <= 0) return 0;
    int status = 0;
    pid_t res = waitpid(h->child_pid, &status, WNOHANG);
    if (res == 0) return 1;
    if (res > 0) {
        if (WIFEXITED(status)) h->exit_code = WEXITSTATUS(status);
        else if (WIFSIGNALED(status)) h->exit_code = 128 + WTERMSIG(status);
    }
    h->alive = 0;
    return 0;
}

long long spec_pal_pipe_pid(long long handle_ll) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h || h->child_pid <= 0) return 0;
    return (long long)h->child_pid;
}

long long spec_pal_pipe_exit_code(long long handle_ll) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    if (h->exit_code < 0 && h->child_pid > 0) {
        int status = 0;
        pid_t res = waitpid(h->child_pid, &status, WNOHANG);
        if (res > 0) {
            if (WIFEXITED(status)) h->exit_code = WEXITSTATUS(status);
            else if (WIFSIGNALED(status)) h->exit_code = 128 + WTERMSIG(status);
            h->alive = 0;
        }
    }
    return (long long)h->exit_code;
}

void spec_pal_pipe_close(long long handle_ll) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h) return;
    if (h->in_fd >= 0) { close(h->in_fd); h->in_fd = -1; }
    if (h->out_fd >= 0) { close(h->out_fd); h->out_fd = -1; }
    if (h->err_fd >= 0) { close(h->err_fd); h->err_fd = -1; }
    if (h->child_pid > 0 && h->alive) {
        kill(h->child_pid, SIGTERM);
        int status = 0;
        if (waitpid(h->child_pid, &status, WNOHANG) == 0) {
            usleep(20000);
            if (waitpid(h->child_pid, &status, WNOHANG) == 0) {
                kill(h->child_pid, SIGKILL);
                waitpid(h->child_pid, &status, 0);
            }
        }
        h->alive = 0;
    }
    free(h);
}
#else
typedef struct {
    HANDLE in_write;
    HANDLE out_read;
    HANDLE err_read;
    HANDLE h_process;
    HANDLE h_thread;
    int alive;
    int exit_code;
} SpecPipeHandle;

long long spec_pal_pipe_spawn(long long cmd_cstr, long long argv_addr, long long nargs_ll, long long cwd_cstr) {
    const char* cmd = (const char*)(intptr_t)cmd_cstr;
    if (!cmd || !*cmd) return 0;
    const char* cwd = (const char*)(intptr_t)cwd_cstr;

    SECURITY_ATTRIBUTES sa;
    memset(&sa, 0, sizeof(sa));
    sa.nLength = sizeof(sa);
    sa.bInheritHandle = TRUE;

    HANDLE in_read = INVALID_HANDLE_VALUE, in_write = INVALID_HANDLE_VALUE;
    HANDLE out_read = INVALID_HANDLE_VALUE, out_write = INVALID_HANDLE_VALUE;
    HANDLE err_read = INVALID_HANDLE_VALUE, err_write = INVALID_HANDLE_VALUE;

    if (!CreatePipe(&in_read, &in_write, &sa, 0)) return 0;
    if (!CreatePipe(&out_read, &out_write, &sa, 0)) {
        CloseHandle(in_read); CloseHandle(in_write);
        return 0;
    }
    if (!CreatePipe(&err_read, &err_write, &sa, 0)) {
        CloseHandle(in_read); CloseHandle(in_write);
        CloseHandle(out_read); CloseHandle(out_write);
        return 0;
    }
    SetHandleInformation(in_write, HANDLE_FLAG_INHERIT, 0);
    SetHandleInformation(out_read, HANDLE_FLAG_INHERIT, 0);
    SetHandleInformation(err_read, HANDLE_FLAG_INHERIT, 0);

    char* cmd_line = _spec_win_build_cmdline(cmd, argv_addr, nargs_ll);
    wchar_t* wcmd = cmd_line ? spec_win_utf8_to_wide(cmd_line) : NULL;
    wchar_t* wcwd = (cwd && *cwd) ? spec_win_utf8_to_wide(cwd) : NULL;
    free(cmd_line);
    if (!wcmd) {
        free(wcwd);
        CloseHandle(in_read); CloseHandle(in_write);
        CloseHandle(out_read); CloseHandle(out_write);
        CloseHandle(err_read); CloseHandle(err_write);
        return 0;
    }

    STARTUPINFOW si;
    memset(&si, 0, sizeof(si));
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdInput = in_read;
    si.hStdOutput = out_write;
    si.hStdError = err_write;
    PROCESS_INFORMATION pi;
    memset(&pi, 0, sizeof(pi));

    BOOL ok = CreateProcessW(NULL, wcmd, NULL, NULL, TRUE, CREATE_NO_WINDOW, NULL, wcwd, &si, &pi);
    free(wcmd);
    free(wcwd);
    CloseHandle(in_read);
    CloseHandle(out_write);
    CloseHandle(err_write);

    if (!ok) {
        CloseHandle(in_write);
        CloseHandle(out_read);
        CloseHandle(err_read);
        return 0;
    }

    SpecPipeHandle* h = (SpecPipeHandle*)malloc(sizeof(SpecPipeHandle));
    if (!h) {
        TerminateProcess(pi.hProcess, 1);
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
        CloseHandle(in_write);
        CloseHandle(out_read);
        CloseHandle(err_read);
        return 0;
    }
    h->in_write = in_write;
    h->out_read = out_read;
    h->err_read = err_read;
    h->h_process = pi.hProcess;
    h->h_thread = pi.hThread;
    h->alive = 1;
    h->exit_code = -1;
    return (long long)(intptr_t)h;
}

long long spec_pal_pipe_read(long long handle_ll, long long buf_addr, long long max_len) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    return _spec_win_pipe_read_nb(h->out_read, h->h_process, buf_addr, max_len, &h->alive);
}

long long spec_pal_pipe_read_err(long long handle_ll, long long buf_addr, long long max_len) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    return _spec_win_pipe_read_nb(h->err_read, h->h_process, buf_addr, max_len, &h->alive);
}

long long spec_pal_pipe_write(long long handle_ll, long long buf_addr, long long len) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h || h->in_write == INVALID_HANDLE_VALUE || !buf_addr || len <= 0) return -1;
    DWORD written = 0;
    if (!WriteFile(h->in_write, (const void*)(intptr_t)buf_addr, (DWORD)len, &written, NULL)) return -1;
    return (long long)written;
}

long long spec_pal_pipe_is_alive(long long handle_ll) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h || !h->alive || h->h_process == INVALID_HANDLE_VALUE) return 0;
    if (WaitForSingleObject(h->h_process, 0) == WAIT_OBJECT_0) {
        DWORD ec = 0;
        if (GetExitCodeProcess(h->h_process, &ec) && ec != STILL_ACTIVE) {
            h->exit_code = (int)ec;
        }
        h->alive = 0;
        return 0;
    }
    return 1;
}

long long spec_pal_pipe_pid(long long handle_ll) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h || h->h_process == INVALID_HANDLE_VALUE) return 0;
    return (long long)GetProcessId(h->h_process);
}

long long spec_pal_pipe_exit_code(long long handle_ll) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h) return -1;
    if (h->exit_code < 0 && h->h_process != INVALID_HANDLE_VALUE) {
        DWORD ec = 0;
        if (GetExitCodeProcess(h->h_process, &ec) && ec != STILL_ACTIVE) {
            h->exit_code = (int)ec;
            h->alive = 0;
        }
    }
    return (long long)h->exit_code;
}

void spec_pal_pipe_close(long long handle_ll) {
    SpecPipeHandle* h = (SpecPipeHandle*)(intptr_t)handle_ll;
    if (!h) return;
    if (h->in_write != INVALID_HANDLE_VALUE) { CloseHandle(h->in_write); h->in_write = INVALID_HANDLE_VALUE; }
    if (h->out_read != INVALID_HANDLE_VALUE) { CloseHandle(h->out_read); h->out_read = INVALID_HANDLE_VALUE; }
    if (h->err_read != INVALID_HANDLE_VALUE) { CloseHandle(h->err_read); h->err_read = INVALID_HANDLE_VALUE; }
    if (h->h_process != INVALID_HANDLE_VALUE) {
        if (WaitForSingleObject(h->h_process, 50) != WAIT_OBJECT_0) {
            TerminateProcess(h->h_process, 1);
            WaitForSingleObject(h->h_process, 50);
        }
        CloseHandle(h->h_process);
        h->h_process = INVALID_HANDLE_VALUE;
    }
    if (h->h_thread != INVALID_HANDLE_VALUE) { CloseHandle(h->h_thread); h->h_thread = INVALID_HANDLE_VALUE; }
    h->alive = 0;
    free(h);
}
#endif
