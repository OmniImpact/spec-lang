// N-Body solar-system simulation — Java.
class NBody {
    static final double PI = 3.141592653589793;
    static final double SOLAR_MASS = 4.0 * PI * PI;
    static final double DAYS_PER_YEAR = 365.24;
    static final class Body {
        double x, y, z, vx, vy, vz, mass;
        Body(double x, double y, double z, double vx, double vy, double vz, double mass) {
            this.x = x; this.y = y; this.z = z; this.vx = vx; this.vy = vy; this.vz = vz; this.mass = mass;
        }
    }
    static Body[] initBodies() {
        Body[] b = new Body[] {
            new Body(0, 0, 0, 0, 0, 0, SOLAR_MASS),
            new Body(4.84143144246472090, -1.16032004402742839, -0.103622044471123109,
                0.00166007664274403694 * DAYS_PER_YEAR, 0.00769901118419740425 * DAYS_PER_YEAR, -0.0000690460016972063023 * DAYS_PER_YEAR,
                0.000954791938424326609 * SOLAR_MASS),
            new Body(8.34336671824457987, 4.12479856412430479, -0.403523417114321381,
                -0.00276742510726862411 * DAYS_PER_YEAR, 0.00499852801234917238 * DAYS_PER_YEAR, 0.0000230417297573763929 * DAYS_PER_YEAR,
                0.000285885980666130812 * SOLAR_MASS),
            new Body(12.8943695621391310, -15.1111514016986312, -0.223307578892655734,
                0.00296460137564761618 * DAYS_PER_YEAR, 0.00237847173959480950 * DAYS_PER_YEAR, -0.0000296589568540237556 * DAYS_PER_YEAR,
                0.0000436624404335156298 * SOLAR_MASS),
            new Body(15.3796971148509165, -25.9193146099879641, 0.179258772950371181,
                0.00268067772490389322 * DAYS_PER_YEAR, 0.00162824170038242295 * DAYS_PER_YEAR, -0.0000951592254519715870 * DAYS_PER_YEAR,
                0.0000515138902046611451 * SOLAR_MASS)
        };
        double px = 0, py = 0, pz = 0;
        for (Body body : b) { px += body.vx * body.mass; py += body.vy * body.mass; pz += body.vz * body.mass; }
        b[0].vx = -px / SOLAR_MASS; b[0].vy = -py / SOLAR_MASS; b[0].vz = -pz / SOLAR_MASS;
        return b;
    }
    static void advance(Body[] b, double dt) {
        for (int i = 0; i < 5; i++) {
            Body bi = b[i];
            for (int j = i + 1; j < 5; j++) {
                Body bj = b[j];
                double dx = bi.x - bj.x, dy = bi.y - bj.y, dz = bi.z - bj.z;
                double d2 = dx * dx + dy * dy + dz * dz;
                double mag = dt / (d2 * Math.sqrt(d2));
                bi.vx -= dx * bj.mass * mag; bi.vy -= dy * bj.mass * mag; bi.vz -= dz * bj.mass * mag;
                bj.vx += dx * bi.mass * mag; bj.vy += dy * bi.mass * mag; bj.vz += dz * bi.mass * mag;
            }
        }
        for (int i = 0; i < 5; i++) { Body bi = b[i]; bi.x += dt * bi.vx; bi.y += dt * bi.vy; bi.z += dt * bi.vz; }
    }
    static double energy(Body[] b) {
        double e = 0.0;
        for (int i = 0; i < 5; i++) {
            Body bi = b[i];
            e += 0.5 * bi.mass * (bi.vx * bi.vx + bi.vy * bi.vy + bi.vz * bi.vz);
            for (int j = i + 1; j < 5; j++) {
                Body bj = b[j];
                double dx = bi.x - bj.x, dy = bi.y - bj.y, dz = bi.z - bj.z;
                e -= (bi.mass * bj.mass) / Math.sqrt(dx * dx + dy * dy + dz * dz);
            }
        }
        return e;
    }
    public static void main(String[] args) {
        long steps = args.length > 0 ? Math.max(1L, Long.parseLong(args[0])) : 10000000L;
        Body[] warm = initBodies();
        for (long s = 0; s < Math.min(steps, 100000L); s++) advance(warm, 0.01);
        Body[] b = initBodies();
        double e0 = energy(b);
        long t0 = System.nanoTime();
        for (long s = 0; s < steps; s++) advance(b, 0.01);
        double ms = Math.max(1.0, (System.nanoTime() - t0) / 1e6);
        double e1 = energy(b);
        System.out.printf("e0=%.9f e1=%.9f steps=%d ms=%.0f rate=%.4e%n", e0, e1, steps, ms, steps / (ms / 1000.0));
    }
}
