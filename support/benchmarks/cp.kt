// MPSC channel pipeline benchmark — Kotlin (ArrayBlockingQueue).
import java.util.concurrent.ArrayBlockingQueue

private fun runCp(perProd: Long): Long {
    val total = perProd * 4L
    val q = ArrayBlockingQueue<Long>(4096)
    val threads = Array(4) { p ->
        val base = p.toLong() * 1000000L
        Thread {
            var k = 1L
            while (k <= perProd) {
                q.put(base + k)
                k++
            }
        }.also { it.start() }
    }
    var sum = 0L
    var i = 0L
    while (i < total) {
        sum += q.take()
        i++
    }
    for (t in threads) t.join()
    return sum
}

fun main(args: Array<String>) {
    val msgs = if (args.isNotEmpty()) args[0].toLong() else 1000000L
    val perProd = maxOf(1L, msgs / 4L)
    val total = perProd * 4L
    runCp(minOf(perProd, 10000L))
    val t0 = System.nanoTime()
    val sum = runCp(perProd)
    val ms = maxOf(1.0, (System.nanoTime() - t0) / 1e6)
    println(String.format("checksum=%d msgs=%d ms=%.0f rate=%.4e", sum, total, ms, total / (ms / 1000.0)))
}
