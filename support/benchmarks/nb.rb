# N-Body solar-system simulation — Ruby.
PI = 3.141592653589793
SOLAR_MASS = 4.0 * PI * PI
DAYS_PER_YEAR = 365.24

class Body
  attr_accessor :x, :y, :z, :vx, :vy, :vz, :mass
  def initialize(x, y, z, vx, vy, vz, mass)
    @x = x; @y = y; @z = z; @vx = vx; @vy = vy; @vz = vz; @mass = mass
  end
end

b = [
  Body.new(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, SOLAR_MASS),
  Body.new(4.84143144246472090, -1.16032004402742839, -0.103622044471123109,
           0.00166007664274403694 * DAYS_PER_YEAR, 0.00769901118419740425 * DAYS_PER_YEAR, -0.0000690460016972063023 * DAYS_PER_YEAR,
           0.000954791938424326609 * SOLAR_MASS),
  Body.new(8.34336671824457987, 4.12479856412430479, -0.403523417114321381,
           -0.00276742510726862411 * DAYS_PER_YEAR, 0.00499852801234917238 * DAYS_PER_YEAR, 0.0000230417297573763929 * DAYS_PER_YEAR,
           0.000285885980666130812 * SOLAR_MASS),
  Body.new(12.8943695621391310, -15.1111514016986312, -0.223307578892655734,
           0.00296460137564761618 * DAYS_PER_YEAR, 0.00237847173959480950 * DAYS_PER_YEAR, -0.0000296589568540237556 * DAYS_PER_YEAR,
           0.0000436624404335156298 * SOLAR_MASS),
  Body.new(15.3796971148509165, -25.9193146099879641, 0.179258772950371181,
           0.00268067772490389322 * DAYS_PER_YEAR, 0.00162824170038242295 * DAYS_PER_YEAR, -0.0000951592254519715870 * DAYS_PER_YEAR,
           0.0000515138902046611451 * SOLAR_MASS)
]
px = py = pz = 0.0
b.each { |x| px += x.vx * x.mass; py += x.vy * x.mass; pz += x.vz * x.mass }
b[0].vx = -px / SOLAR_MASS; b[0].vy = -py / SOLAR_MASS; b[0].vz = -pz / SOLAR_MASS

def advance(b, dt)
  i = 0
  while i < 5
    bi = b[i]; j = i + 1
    while j < 5
      bj = b[j]
      dx = bi.x - bj.x; dy = bi.y - bj.y; dz = bi.z - bj.z
      d2 = dx * dx + dy * dy + dz * dz
      mag = dt / (d2 * Math.sqrt(d2))
      bi.vx -= dx * bj.mass * mag; bi.vy -= dy * bj.mass * mag; bi.vz -= dz * bj.mass * mag
      bj.vx += dx * bi.mass * mag; bj.vy += dy * bi.mass * mag; bj.vz += dz * bi.mass * mag
      j += 1
    end
    i += 1
  end
  i = 0
  while i < 5
    bi = b[i]; bi.x += dt * bi.vx; bi.y += dt * bi.vy; bi.z += dt * bi.vz
    i += 1
  end
end

def energy(b)
  e = 0.0
  i = 0
  while i < 5
    bi = b[i]
    e += 0.5 * bi.mass * (bi.vx * bi.vx + bi.vy * bi.vy + bi.vz * bi.vz)
    j = i + 1
    while j < 5
      bj = b[j]
      dx = bi.x - bj.x; dy = bi.y - bj.y; dz = bi.z - bj.z
      e -= (bi.mass * bj.mass) / Math.sqrt(dx * dx + dy * dy + dz * dz)
      j += 1
    end
    i += 1
  end
  e
end

steps = ARGV[0] ? [1, ARGV[0].to_i].max : 200000
e0 = energy(b)
t0 = Process.clock_gettime(Process::CLOCK_MONOTONIC)
s = 0
while s < steps
  advance(b, 0.01)
  s += 1
end
ms = [(Process.clock_gettime(Process::CLOCK_MONOTONIC) - t0) * 1000.0, 1.0].max
e1 = energy(b)
printf("e0=%.9f e1=%.9f steps=%d ms=%.0f rate=%.4e\n", e0, e1, steps, ms, steps / (ms / 1000.0))
