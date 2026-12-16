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

#if defined(__x86_64__) || defined(_M_X64) || defined(__SSE2__)
#include <emmintrin.h>
#endif

static inline uint32_t _spec_blend_src_over_u32(uint32_t dst, uint32_t srcA, uint32_t srcR, uint32_t srcG, uint32_t srcB) {
    uint32_t invA = 255u - srcA;
    uint32_t dstA = (dst >> 24) & 0xFFu;
    uint32_t dstR = (dst >> 16) & 0xFFu;
    uint32_t dstG = (dst >> 8) & 0xFFu;
    uint32_t dstB = dst & 0xFFu;
    uint32_t outA = srcA + ((dstA * invA + 127u) / 255u);
    uint32_t outR = (srcR * srcA + dstR * invA + 127u) / 255u;
    uint32_t outG = (srcG * srcA + dstG * invA + 127u) / 255u;
    uint32_t outB = (srcB * srcA + dstB * invA + 127u) / 255u;
    return (outA << 24) | (outR << 16) | (outG << 8) | outB;
}

void spec_simd_fill_span_i32(int64_t dst_ptr, int64_t count, int64_t argb) {
    if (dst_ptr == 0 || count <= 0) return;
    uint32_t* dst = (uint32_t*)(uintptr_t)dst_ptr;
    uint32_t val = (uint32_t)argb;
    int64_t i = 0;
#if defined(__x86_64__) || defined(_M_X64) || defined(__SSE2__)
    __m128i v = _mm_set1_epi32((int32_t)val);
    for (; i + 4 <= count; i += 4) {
        _mm_storeu_si128((__m128i*)(dst + i), v);
    }
#endif
    for (; i < count; i++) {
        dst[i] = val;
    }
}

void spec_simd_blend_span_const_argb(int64_t dst_ptr, int64_t count, int64_t argb) {
    if (dst_ptr == 0 || count <= 0) return;
    uint32_t val = (uint32_t)argb;
    uint32_t srcA = (val >> 24) & 0xFFu;
    if (srcA == 0) return;
    if (srcA >= 255u) {
        spec_simd_fill_span_i32(dst_ptr, count, argb);
        return;
    }
    uint32_t* dst = (uint32_t*)(uintptr_t)dst_ptr;
    uint32_t srcR = (val >> 16) & 0xFFu;
    uint32_t srcG = (val >> 8) & 0xFFu;
    uint32_t srcB = val & 0xFFu;
    int64_t i = 0;
#if defined(__x86_64__) || defined(_M_X64) || defined(__SSE2__)
    uint16_t invA = (uint16_t)(255u - srcA);
    __m128i zero = _mm_setzero_si128();
    __m128i vInvA = _mm_set1_epi16((short)invA);
    __m128i vHalf = _mm_set1_epi16(128);
    __m128i vSrcPremul = _mm_set_epi16(
        (short)(srcA * 255u), (short)(srcR * srcA), (short)(srcG * srcA), (short)(srcB * srcA),
        (short)(srcA * 255u), (short)(srcR * srcA), (short)(srcG * srcA), (short)(srcB * srcA)
    );
    for (; i + 2 <= count; i += 2) {
        __m128i d = _mm_loadl_epi64((const __m128i*)(dst + i));
        __m128i d16 = _mm_unpacklo_epi8(d, zero);
        __m128i prod = _mm_add_epi16(_mm_mullo_epi16(d16, vInvA), vSrcPremul);
        prod = _mm_add_epi16(prod, vHalf);
        __m128i out16 = _mm_srli_epi16(_mm_add_epi16(prod, _mm_srli_epi16(prod, 8)), 8);
        __m128i out8 = _mm_packus_epi16(out16, zero);
        _mm_storel_epi64((__m128i*)(dst + i), out8);
    }
#endif
    for (; i < count; i++) {
        dst[i] = _spec_blend_src_over_u32(dst[i], srcA, srcR, srcG, srcB);
    }
}

void spec_simd_blend_span_alpha_cov(int64_t dst_ptr, int64_t cov_ptr, int64_t count, int64_t argb) {
    if (dst_ptr == 0 || cov_ptr == 0 || count <= 0) return;
    uint32_t* dst = (uint32_t*)(uintptr_t)dst_ptr;
    const double* cov = (const double*)(uintptr_t)cov_ptr;
    uint32_t val = (uint32_t)argb;
    uint32_t baseA = (val >> 24) & 0xFFu;
    if (baseA == 0) return;
    uint32_t srcR = (val >> 16) & 0xFFu;
    uint32_t srcG = (val >> 8) & 0xFFu;
    uint32_t srcB = val & 0xFFu;
    for (int64_t i = 0; i < count; i++) {
        double c = cov[i];
        if (c <= 0.0) continue;
        if (c >= 1.0 && baseA >= 255u) {
            dst[i] = val;
        } else {
            if (c > 1.0) c = 1.0;
            uint32_t a = (uint32_t)((double)baseA * c + 0.5);
            if (a >= 255u) {
                dst[i] = val;
            } else if (a > 0u) {
                dst[i] = _spec_blend_src_over_u32(dst[i], a, srcR, srcG, srcB);
            }
        }
    }
}

static inline uint32_t _spec_blend_premul_over_u32(uint32_t dst, uint32_t srcPremul) {
    uint32_t sa = (srcPremul >> 24) & 0xFFu;
    if (sa == 0u) return dst;
    if (sa >= 255u || dst == 0u) return srcPremul;
    uint32_t invA = 255u - sa;
    uint32_t outA = sa + (((dst >> 24) & 0xFFu) * invA + 127u) / 255u;
    uint32_t outR = ((srcPremul >> 16) & 0xFFu) + (((dst >> 16) & 0xFFu) * invA + 127u) / 255u;
    uint32_t outG = ((srcPremul >> 8) & 0xFFu) + (((dst >> 8) & 0xFFu) * invA + 127u) / 255u;
    uint32_t outB = (srcPremul & 0xFFu) + ((dst & 0xFFu) * invA + 127u) / 255u;
    if (outA > 255u) outA = 255u;
    if (outR > outA) outR = outA;
    if (outG > outA) outG = outA;
    if (outB > outA) outB = outA;
    return (outA << 24) | (outR << 16) | (outG << 8) | outB;
}

void spec_simd_blit_span_src_over(int64_t dst_ptr, int64_t src_ptr, int64_t count) {
    if (dst_ptr == 0 || src_ptr == 0 || count <= 0) return;
    uint32_t* dst = (uint32_t*)(uintptr_t)dst_ptr;
    const uint32_t* src = (const uint32_t*)(uintptr_t)src_ptr;
    int64_t i = 0;
#if defined(__x86_64__) || defined(_M_X64) || defined(__SSE2__)
    const __m128i zero = _mm_setzero_si128();
    const __m128i alphaMask = _mm_set1_epi32((int32_t)0xFF000000u);
    const __m128i c255 = _mm_set1_epi16(255);
    const __m128i c128 = _mm_set1_epi16(128);
    const __m128i c257 = _mm_set1_epi16(257);
    for (; i + 4 <= count; i += 4) {
        __m128i s = _mm_loadu_si128((const __m128i*)(src + i));
        __m128i sa = _mm_and_si128(s, alphaMask);
        if (_mm_movemask_epi8(_mm_cmpeq_epi32(sa, zero)) == 0xFFFF) continue;
        if (_mm_movemask_epi8(_mm_cmpeq_epi32(sa, alphaMask)) == 0xFFFF) {
            _mm_storeu_si128((__m128i*)(dst + i), s);
            continue;
        }
        __m128i d = _mm_loadu_si128((const __m128i*)(dst + i));
        __m128i sLo = _mm_unpacklo_epi8(s, zero);
        __m128i sHi = _mm_unpackhi_epi8(s, zero);
        __m128i dLo = _mm_unpacklo_epi8(d, zero);
        __m128i dHi = _mm_unpackhi_epi8(d, zero);
        __m128i aLo = _mm_shufflehi_epi16(_mm_shufflelo_epi16(sLo, _MM_SHUFFLE(3, 3, 3, 3)), _MM_SHUFFLE(3, 3, 3, 3));
        __m128i aHi = _mm_shufflehi_epi16(_mm_shufflelo_epi16(sHi, _MM_SHUFFLE(3, 3, 3, 3)), _MM_SHUFFLE(3, 3, 3, 3));
        __m128i invLo = _mm_sub_epi16(c255, aLo);
        __m128i invHi = _mm_sub_epi16(c255, aHi);
        __m128i bdLo = _mm_mulhi_epu16(_mm_add_epi16(_mm_mullo_epi16(dLo, invLo), c128), c257);
        __m128i bdHi = _mm_mulhi_epu16(_mm_add_epi16(_mm_mullo_epi16(dHi, invHi), c128), c257);
        __m128i out8 = _mm_adds_epu8(s, _mm_packus_epi16(bdLo, bdHi));
        _mm_storeu_si128((__m128i*)(dst + i), out8);
    }
#endif
    for (; i < count; i++) {
        dst[i] = _spec_blend_premul_over_u32(dst[i], src[i]);
    }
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

