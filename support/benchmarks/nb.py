# N-Body solar-system simulation — Python.
import math, sys, time

PI = 3.141592653589793
SOLAR_MASS = 4.0 * PI * PI
DAYS_PER_YEAR = 365.24

class Body:
    __slots__ = ('x', 'y', 'z', 'vx', 'vy', 'vz', 'mass')
    def __init__(self, x, y, z, vx, vy, vz, mass):
        self.x = x; self.y = y; self.z = z
        self.vx = vx; self.vy = vy; self.vz = vz; self.mass = mass

b = [
    Body(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, SOLAR_MASS),
    Body(4.84143144246472090, -1.16032004402742839, -0.103622044471123109,
         0.00166007664274403694 * DAYS_PER_YEAR, 0.00769901118419740425 * DAYS_PER_YEAR, -0.0000690460016972063023 * DAYS_PER_YEAR,
         0.000954791938424326609 * SOLAR_MASS),
    Body(8.34336671824457987, 4.12479856412430479, -0.403523417114321381,
         -0.00276742510726862411 * DAYS_PER_YEAR, 0.00499852801234917238 * DAYS_PER_YEAR, 0.0000230417297573763929 * DAYS_PER_YEAR,
         0.000285885980666130812 * SOLAR_MASS),
    Body(12.8943695621391310, -15.1111514016986312, -0.223307578892655734,
         0.00296460137564761618 * DAYS_PER_YEAR, 0.00237847173959480950 * DAYS_PER_YEAR, -0.0000296589568540237556 * DAYS_PER_YEAR,
         0.0000436624404335156298 * SOLAR_MASS),
    Body(15.3796971148509165, -25.9193146099879641, 0.179258772950371181,
         0.00268067772490389322 * DAYS_PER_YEAR, 0.00162824170038242295 * DAYS_PER_YEAR, -0.0000951592254519715870 * DAYS_PER_YEAR,
         0.0000515138902046611451 * SOLAR_MASS),
]
px = sum(x.vx * x.mass for x in b); py = sum(x.vy * x.mass for x in b); pz = sum(x.vz * x.mass for x in b)
b[0].vx = -px / SOLAR_MASS; b[0].vy = -py / SOLAR_MASS; b[0].vz = -pz / SOLAR_MASS

def advance(dt):
    sqrt = math.sqrt
    for i in range(5):
        bi = b[i]
        for j in range(i + 1, 5):
            bj = b[j]
            dx = bi.x - bj.x; dy = bi.y - bj.y; dz = bi.z - bj.z
            d2 = dx * dx + dy * dy + dz * dz
            mag = dt / (d2 * sqrt(d2))
            bi.vx -= dx * bj.mass * mag; bi.vy -= dy * bj.mass * mag; bi.vz -= dz * bj.mass * mag
            bj.vx += dx * bi.mass * mag; bj.vy += dy * bi.mass * mag; bj.vz += dz * bi.mass * mag
    for bi in b:
        bi.x += dt * bi.vx; bi.y += dt * bi.vy; bi.z += dt * bi.vz

def energy():
    e = 0.0
    for i in range(5):
        bi = b[i]
        e += 0.5 * bi.mass * (bi.vx * bi.vx + bi.vy * bi.vy + bi.vz * bi.vz)
        for j in range(i + 1, 5):
            bj = b[j]
            dx = bi.x - bj.x; dy = bi.y - bj.y; dz = bi.z - bj.z
            e -= (bi.mass * bj.mass) / math.sqrt(dx * dx + dy * dy + dz * dz)
    return e

steps = max(1, int(sys.argv[1])) if len(sys.argv) > 1 else 200000
e0 = energy()
t0 = time.perf_counter()
for _ in range(steps): advance(0.01)
ms = max(1.0, (time.perf_counter() - t0) * 1000.0)
e1 = energy()
print(f"e0={e0:.9f} e1={e1:.9f} steps={steps} ms={ms:.0f} rate={steps / (ms / 1000.0):.4e}")
