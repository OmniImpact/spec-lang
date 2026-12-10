// N-Body solar-system simulation — C++.
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>

static constexpr double PI = 3.141592653589793;
static constexpr double SOLAR_MASS = 4.0 * PI * PI;
static constexpr double DAYS_PER_YEAR = 365.24;

struct Body { double x, y, z, vx, vy, vz, mass; };

static void advance(std::array<Body, 5>& b, double dt) {
    for (int i = 0; i < 5; i++) {
        for (int j = i + 1; j < 5; j++) {
            double dx = b[i].x - b[j].x, dy = b[i].y - b[j].y, dz = b[i].z - b[j].z;
            double d2 = dx * dx + dy * dy + dz * dz;
            double mag = dt / (d2 * std::sqrt(d2));
            b[i].vx -= dx * b[j].mass * mag;
            b[i].vy -= dy * b[j].mass * mag;
            b[i].vz -= dz * b[j].mass * mag;
            b[j].vx += dx * b[i].mass * mag;
            b[j].vy += dy * b[i].mass * mag;
            b[j].vz += dz * b[i].mass * mag;
        }
    }
    for (int i = 0; i < 5; i++) {
        b[i].x += dt * b[i].vx;
        b[i].y += dt * b[i].vy;
        b[i].z += dt * b[i].vz;
    }
}

static double energy(const std::array<Body, 5>& b) {
    double e = 0.0;
    for (int i = 0; i < 5; i++) {
        e += 0.5 * b[i].mass * (b[i].vx * b[i].vx + b[i].vy * b[i].vy + b[i].vz * b[i].vz);
        for (int j = i + 1; j < 5; j++) {
            double dx = b[i].x - b[j].x, dy = b[i].y - b[j].y, dz = b[i].z - b[j].z;
            e -= (b[i].mass * b[j].mass) / std::sqrt(dx * dx + dy * dy + dz * dz);
        }
    }
    return e;
}

int main(int argc, char** argv) {
    long long steps = argc > 1 ? std::atoll(argv[1]) : 10000000LL;
    if (steps < 1) steps = 1;
    std::array<Body, 5> b = {{
        { 0, 0, 0, 0, 0, 0, SOLAR_MASS },
        { 4.84143144246472090, -1.16032004402742839, -0.103622044471123109,
          0.00166007664274403694 * DAYS_PER_YEAR, 0.00769901118419740425 * DAYS_PER_YEAR, -0.0000690460016972063023 * DAYS_PER_YEAR,
          0.000954791938424326609 * SOLAR_MASS },
        { 8.34336671824457987, 4.12479856412430479, -0.403523417114321381,
          -0.00276742510726862411 * DAYS_PER_YEAR, 0.00499852801234917238 * DAYS_PER_YEAR, 0.0000230417297573763929 * DAYS_PER_YEAR,
          0.000285885980666130812 * SOLAR_MASS },
        { 12.8943695621391310, -15.1111514016986312, -0.223307578892655734,
          0.00296460137564761618 * DAYS_PER_YEAR, 0.00237847173959480950 * DAYS_PER_YEAR, -0.0000296589568540237556 * DAYS_PER_YEAR,
          0.0000436624404335156298 * SOLAR_MASS },
        { 15.3796971148509165, -25.9193146099879641, 0.179258772950371181,
          0.00268067772490389322 * DAYS_PER_YEAR, 0.00162824170038242295 * DAYS_PER_YEAR, -0.0000951592254519715870 * DAYS_PER_YEAR,
          0.0000515138902046611451 * SOLAR_MASS }
    }};
    double px = 0, py = 0, pz = 0;
    for (int i = 0; i < 5; i++) { px += b[i].vx * b[i].mass; py += b[i].vy * b[i].mass; pz += b[i].vz * b[i].mass; }
    b[0].vx = -px / SOLAR_MASS; b[0].vy = -py / SOLAR_MASS; b[0].vz = -pz / SOLAR_MASS;
    double e0 = energy(b);
    auto t0 = std::chrono::steady_clock::now();
    for (long long s = 0; s < steps; s++) advance(b, 0.01);
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    if (ms < 1.0) ms = 1.0;
    double e1 = energy(b);
    std::printf("e0=%.9f e1=%.9f steps=%lld ms=%.0f rate=%.4e\n", e0, e1, steps, ms, (double)steps / (ms / 1000.0));
    return 0;
}
