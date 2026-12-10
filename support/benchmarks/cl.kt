// Functional closure pipeline benchmark — Kotlin.
private fun filterCl(inp: LongArray, pred: (Long) -> Boolean): LongArray {
    val out = LongArray(inp.size)
    var len = 0
    for (x in inp) if (pred(x)) out[len++] = x
    return out.copyOf(len)
}
private fun mapCl(inp: LongArray, fn: (Long) -> Long): LongArray {
    val out = LongArray(inp.size)
    for (i in inp.indices) out[i] = fn(inp[i])
    return out
}
private fun reduceCl(inp: LongArray, init: Long, fn: (Long, Long) -> Long): Long {
    var acc = init
    for (x in inp) acc = fn(acc, x)
    return acc
}
private fun runCl(data: LongArray, mask: Long, threshold: Long, mult: Long, offset: Long, salt: Long): Long {
    val filtered = filterCl(data) { x -> (x and mask) != 0L && x > threshold }
    val mapped = mapCl(filtered) { x -> (x * mult + offset) and 0x7FFFFFFFL }
    return reduceCl(mapped, 0L) { a, x -> a + (x xor salt) }
}
fun main(args: Array<String>) {
    val count = if (args.isNotEmpty()) maxOf(1, args[0].toInt()) else 2000000
    val data = LongArray(count)
    var st = 2463534242L.toInt()
    for (i in 0 until count) {
        st = st xor (st shl 13); st = st xor (st ushr 17); st = st xor (st shl 5)
        data[i] = st.toLong() and 0x7FFFFFFFL
    }
    val mask = 3L; val threshold = 100000000L; val mult = 31L; val offset = 17L; val salt = 1234567L
    runCl(data.copyOf(minOf(count, 50000)), mask, threshold, mult, offset, salt)
    val t0 = System.nanoTime()
    val acc = runCl(data, mask, threshold, mult, offset, salt)
    val ms = maxOf(1.0, (System.nanoTime() - t0) / 1e6)
    println(String.format("checksum=%d count=%d ms=%.0f rate=%.4e", acc, count, ms, count / (ms / 1000.0)))
}
