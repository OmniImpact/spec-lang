/* Functional closure pipeline benchmark — C anchor (closure structs + fn ptrs). */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef struct { long long mask, threshold; } FilterEnv;
typedef struct { long long mult, offset; } MapEnv;
typedef struct { long long salt; } ReduceEnv;

typedef int (*PredFn)(const void*, long long);
typedef long long (*MapFn)(const void*, long long);
typedef long long (*RedFn)(const void*, long long, long long);

static int pred_fn(const void* env, long long x) {
    const FilterEnv* e = (const FilterEnv*)env;
    return ((x & e->mask) != 0) && (x > e->threshold);
}
static long long map_fn(const void* env, long long x) {
    const MapEnv* e = (const MapEnv*)env;
    return (x * e->mult + e->offset) & 0x7FFFFFFFLL;
}
static long long red_fn(const void* env, long long acc, long long x) {
    const ReduceEnv* e = (const ReduceEnv*)env;
    return acc + (x ^ e->salt);
}

static long long* filter_arr(const long long* in, long long n, PredFn fn, const void* env, long long* out_n) {
    long long cap = n / 2 + 16, len = 0;
    long long* out = (long long*)malloc(sizeof(long long) * (size_t)cap);
    for (long long i = 0; i < n; i++) {
        if (fn(env, in[i])) {
            if (len == cap) { cap *= 2; out = (long long*)realloc(out, sizeof(long long) * (size_t)cap); }
            out[len++] = in[i];
        }
    }
    *out_n = len;
    return out;
}
static long long* map_arr(const long long* in, long long n, MapFn fn, const void* env) {
    long long* out = (long long*)malloc(sizeof(long long) * (size_t)(n > 0 ? n : 1));
    for (long long i = 0; i < n; i++) out[i] = fn(env, in[i]);
    return out;
}
static long long reduce_arr(const long long* in, long long n, long long init, RedFn fn, const void* env) {
    long long acc = init;
    for (long long i = 0; i < n; i++) acc = fn(env, acc, in[i]);
    return acc;
}

static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

int main(int argc, char** argv) {
    long long count = argc > 1 ? atoll(argv[1]) : 2000000LL;
    if (count < 1) count = 1;
    long long* data = (long long*)malloc(sizeof(long long) * (size_t)count);
    uint32_t st = 2463534242U;
    for (long long i = 0; i < count; i++) {
        st ^= st << 13; st ^= st >> 17; st ^= st << 5;
        data[i] = (long long)(st & 0x7FFFFFFFU);
    }
    FilterEnv fe = { 3, 100000000LL };
    MapEnv me = { 31, 17 };
    ReduceEnv re = { 1234567LL };
    volatile PredFn pf = pred_fn;
    volatile MapFn mf = map_fn;
    volatile RedFn rf = red_fn;
    double t0 = now_ms();
    long long fn = 0;
    long long* filtered = filter_arr(data, count, pf, &fe, &fn);
    long long* mapped = map_arr(filtered, fn, mf, &me);
    long long acc = reduce_arr(mapped, fn, 0, rf, &re);
    double ms = now_ms() - t0;
    if (ms < 1.0) ms = 1.0;
    printf("checksum=%lld count=%lld ms=%.0f rate=%.4e\n", acc, count, ms, (double)count / (ms / 1000.0));
    free(mapped); free(filtered); free(data);
    return 0;
}
