// N-Body solar-system simulation — Kotlin.
import kotlin.math.sqrt

private const val NB_PI = 3.141592653589793
private const val NB_SOLAR_MASS = 4.0 * NB_PI * NB_PI
private const val NB_DAYS_PER_YEAR = 365.24

private class NbBody(var x: Double, var y: Double, var z: Double, var vx: Double, var vy: Double, var vz: Double, val mass: Double)

private fun initNbBodies(): Array<NbBody> {
    val b = arrayOf(
        NbBody(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, NB_SOLAR_MASS),
        NbBody(4.84143144246472090, -1.16032004402742839, -0.103622044471123109,
            0.00166007664274403694 * NB_DAYS_PER_YEAR, 0.00769901118419740425 * NB_DAYS_PER_YEAR, -0.0000690460016972063023 * NB_DAYS_PER_YEAR,
            0.000954791938424326609 * NB_SOLAR_MASS),
        NbBody(8.34336671824457987, 4.12479856412430479, -0.403523417114321381,
            -0.00276742510726862411 * NB_DAYS_PER_YEAR, 0.00499852801234917238 * NB_DAYS_PER_YEAR, 0.0000230417297573763929 * NB_DAYS_PER_YEAR,
            0.000285885980666130812 * NB_SOLAR_MASS),
        NbBody(12.8943695621391310, -15.1111514016986312, -0.223307578892655734,
            0.00296460137564761618 * NB_DAYS_PER_YEAR, 0.00237847173959480950 * NB_DAYS_PER_YEAR, -0.0000296589568540237556 * NB_DAYS_PER_YEAR,
            0.0000436624404335156298 * NB_SOLAR_MASS),
        NbBody(15.3796971148509165, -25.9193146099879641, 0.179258772950371181,
            0.00268067772490389322 * NB_DAYS_PER_YEAR, 0.00162824170038242295 * NB_DAYS_PER_YEAR, -0.0000951592254519715870 * NB_DAYS_PER_YEAR,
            0.0000515138902046611451 * NB_SOLAR_MASS)
    )
    var px = 0.0; var py = 0.0; var pz = 0.0
    for (body in b) { px += body.vx * body.mass; py += body.vy * body.mass; pz += body.vz * body.mass }
    b[0].vx = -px / NB_SOLAR_MASS; b[0].vy = -py / NB_SOLAR_MASS; b[0].vz = -pz / NB_SOLAR_MASS
    return b
}

private fun advanceNb(b: Array<NbBody>, dt: Double) {
    for (i in 0 until 5) {
        val bi = b[i]
        for (j in (i + 1) until 5) {
            val bj = b[j]
            val dx = bi.x - bj.x; val dy = bi.y - bj.y; val dz = bi.z - bj.z
            val d2 = dx * dx + dy * dy + dz * dz
            val mag = dt / (d2 * sqrt(d2))
            bi.vx -= dx * bj.mass * mag; bi.vy -= dy * bj.mass * mag; bi.vz -= dz * bj.mass * mag
            bj.vx += dx * bi.mass * mag; bj.vy += dy * bi.mass * mag; bj.vz += dz * bi.mass * mag
        }
    }
    for (i in 0 until 5) { val bi = b[i]; bi.x += dt * bi.vx; bi.y += dt * bi.vy; bi.z += dt * bi.vz }
}

private fun energyNb(b: Array<NbBody>): Double {
    var e = 0.0
    for (i in 0 until 5) {
        val bi = b[i]
        e += 0.5 * bi.mass * (bi.vx * bi.vx + bi.vy * bi.vy + bi.vz * bi.vz)
        for (j in (i + 1) until 5) {
            val bj = b[j]
            val dx = bi.x - bj.x; val dy = bi.y - bj.y; val dz = bi.z - bj.z
            e -= (bi.mass * bj.mass) / sqrt(dx * dx + dy * dy + dz * dz)
        }
    }
    return e
}

fun main(args: Array<String>) {
    val steps = if (args.isNotEmpty()) maxOf(1L, args[0].toLong()) else 10000000L
    val warm = initNbBodies()
    var w = 0L; while (w < minOf(steps, 100000L)) { advanceNb(warm, 0.01); w++ }
    val b = initNbBodies()
    val e0 = energyNb(b)
    val t0 = System.nanoTime()
    var s = 0L; while (s < steps) { advanceNb(b, 0.01); s++ }
    val ms = maxOf(1.0, (System.nanoTime() - t0) / 1e6)
    val e1 = energyNb(b)
    println(String.format("e0=%.9f e1=%.9f steps=%d ms=%.0f rate=%.4e", e0, e1, steps, ms, steps / (ms / 1000.0)))
}
