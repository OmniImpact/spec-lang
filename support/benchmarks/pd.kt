// Polymorphic virtual dispatch benchmark — Kotlin.
private interface PdShape { fun area(): Double; fun perimeter(): Double }
private class PdCircle(val r: Double) : PdShape {
    override fun area() = 3.141592653589793 * r * r
    override fun perimeter() = 6.283185307179586 * r
}
private class PdRect(val w: Double, val h: Double) : PdShape {
    override fun area() = w * h
    override fun perimeter() = 2.0 * (w + h)
}
private class PdTriangle(val b: Double, val h: Double) : PdShape {
    override fun area() = 0.5 * b * h
    override fun perimeter() = b + h + (b * b + h * h)
}
private class PdEllipse(val a: Double, val b: Double) : PdShape {
    override fun area() = 3.141592653589793 * a * b
    override fun perimeter() = 3.141592653589793 * (a + b)
}
private fun runPd(shapes: Array<PdShape>, rounds: Long): Double {
    var sum = 0.0
    var r = 0L
    while (r < rounds) {
        for (s in shapes) sum += s.area() + s.perimeter()
        r++
    }
    return sum
}
fun main(args: Array<String>) {
    val rounds = if (args.isNotEmpty()) maxOf(1L, args[0].toLong()) else 20000L
    val count = 4096
    val shapes = Array<PdShape>(count) { i ->
        val a = ((i % 97) + 1).toDouble()
        val b = ((i % 53) + 1).toDouble()
        when (i and 3) {
            0 -> PdCircle(a)
            1 -> PdRect(a, b)
            2 -> PdTriangle(a, b)
            else -> PdEllipse(a, b)
        }
    }
    runPd(shapes, minOf(rounds, 2000L))
    val t0 = System.nanoTime()
    val sum = runPd(shapes, rounds)
    val ms = maxOf(1.0, (System.nanoTime() - t0) / 1e6)
    val calls = rounds * count * 2L
    println(String.format("checksum=%.2f calls=%d ms=%.0f rate=%.4e", sum, calls, ms, calls / (ms / 1000.0)))
}
