// Functional closure pipeline benchmark — C++ (capturing lambdas + filter/map/reduce).
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

template <typename F>
static std::vector<long long> filter_vec(const std::vector<long long>& in, F pred) {
    std::vector<long long> out;
    out.reserve(in.size());
    for (long long x : in) if (pred(x)) out.push_back(x);
    return out;
}
template <typename F>
static std::vector<long long> map_vec(const std::vector<long long>& in, F fn) {
    std::vector<long long> out;
    out.reserve(in.size());
    for (long long x : in) out.push_back(fn(x));
    return out;
}
template <typename F>
static long long reduce_vec(const std::vector<long long>& in, long long init, F fn) {
    long long acc = init;
    for (long long x : in) acc = fn(acc, x);
    return acc;
}

int main(int argc, char** argv) {
    long long count = argc > 1 ? std::atoll(argv[1]) : 2000000LL;
    if (count < 1) count = 1;
    std::vector<long long> data((size_t)count);
    uint32_t st = 2463534242U;
    for (long long i = 0; i < count; i++) {
        st ^= st << 13; st ^= st >> 17; st ^= st << 5;
        data[(size_t)i] = (long long)(st & 0x7FFFFFFFU);
    }
    long long mask = 3, threshold = 100000000LL, mult = 31, offset = 17, salt = 1234567LL;
    auto t0 = std::chrono::steady_clock::now();
    auto filtered = filter_vec(data, [=](long long x) { return ((x & mask) != 0) && (x > threshold); });
    auto mapped = map_vec(filtered, [=](long long x) { return (x * mult + offset) & 0x7FFFFFFFLL; });
    long long acc = reduce_vec(mapped, 0LL, [=](long long a, long long x) { return a + (x ^ salt); });
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    if (ms < 1.0) ms = 1.0;
    std::printf("checksum=%lld count=%lld ms=%.0f rate=%.4e\n", acc, count, ms, (double)count / (ms / 1000.0));
    return 0;
}
