// MPSC channel pipeline benchmark — C++ (std::thread + mutex/condvar ring queue).
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <thread>
#include <vector>

class Queue {
    static constexpr int CAP = 4096;
    long long buf[CAP];
    int head = 0, tail = 0, count = 0;
    std::mutex mu;
    std::condition_variable not_empty, not_full;
public:
    void push(long long v) {
        std::unique_lock<std::mutex> lk(mu);
        not_full.wait(lk, [&] { return count < CAP; });
        buf[tail] = v;
        tail = (tail + 1) & (CAP - 1);
        count++;
        not_empty.notify_one();
    }
    long long take() {
        std::unique_lock<std::mutex> lk(mu);
        not_empty.wait(lk, [&] { return count > 0; });
        long long v = buf[head];
        head = (head + 1) & (CAP - 1);
        count--;
        not_full.notify_one();
        return v;
    }
};

int main(int argc, char** argv) {
    long long msgs = argc > 1 ? std::atoll(argv[1]) : 1000000LL;
    long long per_prod = msgs / 4;
    if (per_prod < 1) per_prod = 1;
    long long total = per_prod * 4;
    Queue q;
    auto t0 = std::chrono::steady_clock::now();
    std::vector<std::thread> th;
    for (int p = 0; p < 4; p++) {
        th.emplace_back([&, p] {
            long long base = (long long)p * 1000000LL;
            for (long long k = 1; k <= per_prod; k++) q.push(base + k);
        });
    }
    long long sum = 0;
    for (long long i = 0; i < total; i++) sum += q.take();
    for (auto& t : th) t.join();
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    if (ms < 1.0) ms = 1.0;
    std::printf("checksum=%lld msgs=%lld ms=%.0f rate=%.4e\n", sum, total, ms, (double)total / (ms / 1000.0));
    return 0;
}
