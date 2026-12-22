/* macOS uses pure-Spec MacOsFileAbi; only Linux and Windows compile the C implementations.
 * On macOS, abort() stubs satisfy dead else-branches in the shared bootstrap/spec.ll. */
#if defined(__APPLE__)
#include <stdlib.h>
static void spec_pal_file_dead_macos(void) { abort(); }
long long spec_pal_file_read(long long path_cstr, long long out_len_addr) { (void)path_cstr; (void)out_len_addr; spec_pal_file_dead_macos(); return -1; }
long long spec_pal_file_write(long long path_cstr, long long data_addr, long long len_ll, long long append) { (void)path_cstr; (void)data_addr; (void)len_ll; (void)append; spec_pal_file_dead_macos(); return -1; }
bool spec_pal_file_exists(long long path_cstr) { (void)path_cstr; spec_pal_file_dead_macos(); return false; }
bool spec_pal_file_remove(long long path_cstr) { (void)path_cstr; spec_pal_file_dead_macos(); return false; }
bool spec_pal_file_rename(long long src_cstr, long long dst_cstr) { (void)src_cstr; (void)dst_cstr; spec_pal_file_dead_macos(); return false; }
long long spec_pal_file_temp(long long tpl_cstr) { (void)tpl_cstr; spec_pal_file_dead_macos(); return 0; }
void spec_pal_file_free(long long ptr) { (void)ptr; spec_pal_file_dead_macos(); }
long long spec_pal_file_open(long long path_cstr, long long mode_cstr) { (void)path_cstr; (void)mode_cstr; spec_pal_file_dead_macos(); return 0; }
long long spec_pal_file_read_chunk(long long handle, long long dst_addr, long long max_bytes) { (void)handle; (void)dst_addr; (void)max_bytes; spec_pal_file_dead_macos(); return -1; }
long long spec_pal_file_write_chunk(long long handle, long long src_addr, long long len) { (void)handle; (void)src_addr; (void)len; spec_pal_file_dead_macos(); return -1; }
long long spec_pal_file_seek(long long handle, long long offset, long long whence) { (void)handle; (void)offset; (void)whence; spec_pal_file_dead_macos(); return -1; }
long long spec_pal_file_tell(long long handle) { (void)handle; spec_pal_file_dead_macos(); return -1; }
long long spec_pal_file_flush(long long handle) { (void)handle; spec_pal_file_dead_macos(); return -1; }
long long spec_pal_file_close(long long handle) { (void)handle; spec_pal_file_dead_macos(); return -1; }
#else /* !defined(__APPLE__) */
#if defined(_WIN32)
static void _spec_pal_ensure_tmp_dir(const char* pc) {
    if (!pc || strncmp(pc, "/tmp/", 5) == 0 || strncmp(pc, "\\tmp\\", 5) == 0 || strcmp(pc, "/tmp") == 0) {
        CreateDirectoryW(L"/tmp", NULL);
    }
}

static int _spec_pal_mkstemp_win_fallback(const char* tpl, char** buf_io, char* suffix, size_t suffix_cap) {
    if (strncmp(tpl, "/tmp/", 5) != 0 && strcmp(tpl, "/tmp") != 0) return -1;
    wchar_t wtemp_dir[MAX_PATH];
    DWORD td_len = GetTempPathW(MAX_PATH, wtemp_dir);
    if (td_len == 0 || td_len >= MAX_PATH) return -1;
    char temp_dir[MAX_PATH * 4];
    if (!spec_win_wide_to_utf8_buf(wtemp_dir, temp_dir, sizeof(temp_dir))) return -1;
    const char* base = strrchr(tpl, '/');
    const char* b2 = strrchr(tpl, '\\');
    if (b2 && (!base || b2 > base)) base = b2;
    if (base) base++; else base = tpl;
    free(*buf_io);
    char* buf = (char*)spec_xmalloc(strlen(temp_dir) + strlen(base) + 32);
    sprintf(buf, "%s%s", temp_dir, base);
    suffix[0] = '\0';
    char* xpos = strstr(buf, "XXXXXX");
    if (!xpos) {
        strcat(buf, "_XXXXXX");
    } else {
        if (strlen(xpos + 6) < suffix_cap) {
            strcpy(suffix, xpos + 6);
        }
        xpos[6] = '\0';
    }
    *buf_io = buf;
    return mkstemp(buf);
}
#else
static void _spec_pal_ensure_tmp_dir(const char* pc) {
    (void)pc;
}

static int _spec_pal_mkstemp_win_fallback(const char* tpl, char** buf_io, char* suffix, size_t suffix_cap) {
    (void)tpl; (void)buf_io; (void)suffix; (void)suffix_cap;
    return -1;
}
#endif

long long spec_pal_file_read(long long path_cstr, long long out_len_addr) {
    long long* out_len = (long long*)(intptr_t)out_len_addr;
    if (out_len) *out_len = 0;
    const char* pc = (const char*)(intptr_t)path_cstr;
    if (!pc || !*pc) return -1;
#ifdef _WIN32
    wchar_t* wpc = spec_win_utf8_to_wide(pc);
    FILE* f = wpc ? _wfopen(wpc, L"rb") : NULL;
    free(wpc);
#else
    FILE* f = fopen(pc, "rb");
#endif
    if (!f) return -1;
    if (fseek(f, 0, SEEK_END) != 0) {
        fclose(f);
        return -1;
    }
    long size = ftell(f);
    if (size < 0) {
        fclose(f);
        return -1;
    }
    fseek(f, 0, SEEK_SET);
    char* buf = (char*)malloc((size_t)size + 1);
    if (!buf) {
        fclose(f);
        return -2;
    }
    size_t read_bytes = fread(buf, 1, (size_t)size, f);
    fclose(f);
    buf[read_bytes] = '\0';
    if (out_len) *out_len = (long long)read_bytes;
    return (long long)(intptr_t)buf;
}

long long spec_pal_file_write(long long path_cstr, long long data_addr, long long len_ll, long long append) {
    const char* pc = (const char*)(intptr_t)path_cstr;
    if (!pc || !*pc) return -1;
    _spec_pal_ensure_tmp_dir(pc);
    size_t len = (len_ll > 0 && data_addr) ? (size_t)len_ll : 0;
    if (append && len == 0) return 0;
    const char* cc = len ? (const char*)(intptr_t)data_addr : "";
#ifdef _WIN32
    wchar_t* wpc = spec_win_utf8_to_wide(pc);
    FILE* f = wpc ? _wfopen(wpc, append ? L"ab" : L"wb") : NULL;
    free(wpc);
#else
    FILE* f = fopen(pc, append ? "ab" : "wb");
#endif
    if (!f) return -1;
    size_t written = fwrite(cc, 1, len, f);
    if (fclose(f) != 0) return -1;
    if (written != len) return -1;
    return (long long)written;
}

bool spec_pal_file_exists(long long path_cstr) {
    const char* pc = (const char*)(intptr_t)path_cstr;
    if (!pc || !*pc) return false;
#ifdef _WIN32
    wchar_t* wpc = spec_win_utf8_to_wide(pc);
    if (!wpc) return false;
    DWORD attrs = GetFileAttributesW(wpc);
    free(wpc);
    return attrs != INVALID_FILE_ATTRIBUTES;
#else
    struct stat st;
    return stat(pc, &st) == 0;
#endif
}

bool spec_pal_file_remove(long long path_cstr) {
    const char* pc = (const char*)(intptr_t)path_cstr;
    if (!pc || !*pc) return false;
#ifdef _WIN32
    wchar_t* wpc = spec_win_utf8_to_wide(pc);
    if (!wpc) return false;
    int r = _wremove(wpc);
    free(wpc);
    return r == 0;
#else
    return remove(pc) == 0;
#endif
}

bool spec_pal_file_rename(long long src_cstr, long long dst_cstr) {
    const char* sc = (const char*)(intptr_t)src_cstr;
    const char* dc = (const char*)(intptr_t)dst_cstr;
    if (!sc || !*sc || !dc || !*dc) return false;
#ifdef _WIN32
    wchar_t* wsc = spec_win_utf8_to_wide(sc);
    wchar_t* wdc = spec_win_utf8_to_wide(dc);
    bool ok = (wsc && wdc) ? (MoveFileExW(wsc, wdc, MOVEFILE_REPLACE_EXISTING) != 0) : false;
    free(wsc);
    free(wdc);
    return ok;
#else
    return rename(sc, dc) == 0;
#endif
}

long long spec_pal_file_temp(long long tpl_cstr) {
    _spec_pal_ensure_tmp_dir(NULL);
    const char* tpl = (const char*)(intptr_t)tpl_cstr;
    if (!tpl || !*tpl) tpl = "/tmp/spec_XXXXXX";
    size_t len = strlen(tpl);
    char* buf = (char*)spec_xmalloc(len + 32);
    strcpy(buf, tpl);
    char suffix[64];
    suffix[0] = '\0';
    char* xpos = strstr(buf, "XXXXXX");
    if (!xpos) {
        strcat(buf, "_XXXXXX");
    } else {
        if (strlen(xpos + 6) < sizeof(suffix)) {
            strcpy(suffix, xpos + 6);
        }
        xpos[6] = '\0';
    }
    int fd = mkstemp(buf);
    if (fd == -1) {
        fd = _spec_pal_mkstemp_win_fallback(tpl, &buf, suffix, sizeof(suffix));
    }
    if (fd == -1) {
        free(buf);
        return 0;
    }
    close(fd);
    if (suffix[0] != '\0') {
        size_t final_len = strlen(buf) + strlen(suffix) + 1;
        char* final_path = (char*)spec_xmalloc(final_len);
        sprintf(final_path, "%s%s", buf, suffix);
        if (rename(buf, final_path) != 0) {
            free(final_path);
            free(buf);
            return 0;
        }
        free(buf);
        return (long long)(intptr_t)final_path;
    }
    return (long long)(intptr_t)buf;
}

void spec_pal_file_free(long long ptr) {
    if (ptr) free((void*)(intptr_t)ptr);
}

long long spec_pal_file_open(long long path_cstr, long long mode_cstr) {
    const char* pc = (const char*)(intptr_t)path_cstr;
    const char* mc = (const char*)(intptr_t)mode_cstr;
    if (!pc || !*pc || !mc || !*mc) return 0;
#ifdef _WIN32
    wchar_t* wpc = spec_win_utf8_to_wide(pc);
    wchar_t* wmc = spec_win_utf8_to_wide(mc);
    FILE* f = (wpc && wmc) ? _wfopen(wpc, wmc) : NULL;
    free(wpc);
    free(wmc);
#else
    FILE* f = fopen(pc, mc);
#endif
    return (long long)(intptr_t)f;
}

long long spec_pal_file_read_chunk(long long handle, long long dst_addr, long long max_bytes) {
    if (!handle || !dst_addr || max_bytes <= 0) return -1;
    FILE* f = (FILE*)(intptr_t)handle;
    size_t n = fread((void*)(intptr_t)dst_addr, 1, (size_t)max_bytes, f);
    if (n == 0 && ferror(f)) return -1;
    return (long long)n;
}

long long spec_pal_file_write_chunk(long long handle, long long src_addr, long long len) {
    if (!handle || !src_addr || len <= 0) return (len == 0 && handle) ? 0 : -1;
    FILE* f = (FILE*)(intptr_t)handle;
    size_t n = fwrite((const void*)(intptr_t)src_addr, 1, (size_t)len, f);
    if (n != (size_t)len && ferror(f)) return -1;
    return (long long)n;
}

long long spec_pal_file_seek(long long handle, long long offset, long long whence) {
    if (!handle) return -1;
    FILE* f = (FILE*)(intptr_t)handle;
    int w = (whence == 1) ? SEEK_CUR : ((whence == 2) ? SEEK_END : SEEK_SET);
#ifdef _WIN32
    return (_fseeki64(f, (__int64)offset, w) == 0) ? 0 : -1;
#else
    return (fseeko(f, (off_t)offset, w) == 0) ? 0 : -1;
#endif
}

long long spec_pal_file_tell(long long handle) {
    if (!handle) return -1;
    FILE* f = (FILE*)(intptr_t)handle;
#ifdef _WIN32
    return (long long)_ftelli64(f);
#else
    return (long long)ftello(f);
#endif
}

long long spec_pal_file_flush(long long handle) {
    if (!handle) return -1;
    return (fflush((FILE*)(intptr_t)handle) == 0) ? 0 : -1;
}

long long spec_pal_file_close(long long handle) {
    if (!handle) return 0;
    return (fclose((FILE*)(intptr_t)handle) == 0) ? 0 : -1;
}
#endif /* !defined(__APPLE__) */
