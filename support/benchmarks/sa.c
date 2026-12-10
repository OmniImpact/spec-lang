/* In-place Quicksort benchmark — C anchor (median-of-3 + insertion sort + comparator fn ptr). */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef long long (*CmpFn)(long long, long long);
static long long cmp_asc(long long a, long long b) { return a - b; }

static void qsort_impl(long long* arr, long long lo, long long hi, CmpFn cmp) {
    while (hi - lo > 16) {
        long long mid = lo + ((hi - lo) >> 1);
        long long a = arr[lo], b = arr[mid], c = arr[hi];
        if (cmp(b, a) < 0) { arr[lo] = b; arr[mid] = a; long long t = a; a = b; b = t; }
        if (cmp(c, b) < 0) {
            arr[mid] = c; arr[hi] = b; long long t = b; b = c; c = t;
            if (cmp(b, a) < 0) { arr[lo] = b; arr[mid] = a; long long t2 = a; a = b; b = t2; }
        }
        long long pivot = b, i = lo, j = hi;
        while (i <= j) {
            while (cmp(arr[i], pivot) < 0) i++;
            while (cmp(pivot, arr[j]) < 0) j--;
            if (i <= j) {
                long long vi = arr[i]; arr[i] = arr[j]; arr[j] = vi;
                i++; j--;
            }
        }
        if (j - lo < hi - i) {
            if (lo < j) qsort_impl(arr, lo, j, cmp);
            lo = i;
        } else {
            if (i < hi) qsort_impl(arr, i, hi, cmp);
            hi = j;
        }
    }
    for (long long k = lo + 1; k <= hi; k++) {
        long long key = arr[k], m = k - 1;
        while (m >= lo && cmp(key, arr[m]) < 0) { arr[m + 1] = arr[m]; m--; }
        arr[m + 1] = key;
    }
}

static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

int main(int argc, char** argv) {
    long long count = argc > 1 ? atoll(argv[1]) : 2000000LL;
    if (count < 2) count = 2;
    long long* arr = (long long*)malloc(sizeof(long long) * (size_t)count);
    uint32_t st = 2463534242U;
    for (long long i = 0; i < count; i++) {
        st ^= st << 13; st ^= st >> 17; st ^= st << 5;
        arr[i] = (long long)(st & 0x7FFFFFFFU);
    }
    volatile CmpFn cmp = cmp_asc;
    double t0 = now_ms();
    qsort_impl(arr, 0, count - 1, cmp);
    double ms = now_ms() - t0;
    if (ms < 1.0) ms = 1.0;
    long long chk = arr[0] ^ arr[count / 2] ^ arr[count - 1];
    printf("checksum=%lld count=%lld ms=%.0f rate=%.4e\n", chk, count, ms, (double)count / (ms / 1000.0));
    free(arr);
    return 0;
}
