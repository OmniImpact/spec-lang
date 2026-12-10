// In-place Quicksort benchmark — C++ (median-of-3 + insertion sort + lambda comparator).
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

template <typename Cmp>
static void qsort_impl(std::vector<long long>& arr, long long lo, long long hi, Cmp cmp) {
    while (hi - lo > 16) {
        long long mid = lo + ((hi - lo) >> 1);
        long long a = arr[lo], b = arr[mid], c = arr[hi];
        if (cmp(b, a) < 0) { arr[lo] = b; arr[mid] = a; std::swap(a, b); }
        if (cmp(c, b) < 0) {
            arr[mid] = c; arr[hi] = b; std::swap(b, c);
            if (cmp(b, a) < 0) { arr[lo] = b; arr[mid] = a; std::swap(a, b); }
        }
        long long pivot = b, i = lo, j = hi;
        while (i <= j) {
            while (cmp(arr[i], pivot) < 0) i++;
            while (cmp(pivot, arr[j]) < 0) j--;
            if (i <= j) { std::swap(arr[i], arr[j]); i++; j--; }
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

int main(int argc, char** argv) {
    long long count = argc > 1 ? std::atoll(argv[1]) : 2000000LL;
    if (count < 2) count = 2;
    std::vector<long long> arr((size_t)count);
    uint32_t st = 2463534242U;
    for (long long i = 0; i < count; i++) {
        st ^= st << 13; st ^= st >> 17; st ^= st << 5;
        arr[(size_t)i] = (long long)(st & 0x7FFFFFFFU);
    }
    auto cmp = [](long long a, long long b) { return a - b; };
    auto t0 = std::chrono::steady_clock::now();
    qsort_impl(arr, 0, count - 1, cmp);
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    if (ms < 1.0) ms = 1.0;
    long long chk = arr[0] ^ arr[(size_t)(count / 2)] ^ arr[(size_t)(count - 1)];
    std::printf("checksum=%lld count=%lld ms=%.0f rate=%.4e\n", chk, count, ms, (double)count / (ms / 1000.0));
    return 0;
}
