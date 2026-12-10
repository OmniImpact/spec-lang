// In-place Quicksort benchmark — Kotlin.
private fun qsortSa(arr: LongArray, lo0: Int, hi0: Int, cmp: (Long, Long) -> Long) {
    var lo = lo0; var hi = hi0
    while (hi - lo > 16) {
        val mid = lo + ((hi - lo) shr 1)
        var a = arr[lo]; var b = arr[mid]; var c = arr[hi]
        if (cmp(b, a) < 0) { arr[lo] = b; arr[mid] = a; val t = a; a = b; b = t }
        if (cmp(c, b) < 0) {
            arr[mid] = c; arr[hi] = b; val t = b; b = c; c = t
            if (cmp(b, a) < 0) { arr[lo] = b; arr[mid] = a; val t2 = a; a = b; b = t2 }
        }
        val pivot = b; var i = lo; var j = hi
        while (i <= j) {
            while (cmp(arr[i], pivot) < 0) i++
            while (cmp(pivot, arr[j]) < 0) j--
            if (i <= j) { val vi = arr[i]; arr[i] = arr[j]; arr[j] = vi; i++; j-- }
        }
        if (j - lo < hi - i) {
            if (lo < j) qsortSa(arr, lo, j, cmp)
            lo = i
        } else {
            if (i < hi) qsortSa(arr, i, hi, cmp)
            hi = j
        }
    }
    for (k in (lo + 1)..hi) {
        val key = arr[k]; var m = k - 1
        while (m >= lo && cmp(key, arr[m]) < 0) { arr[m + 1] = arr[m]; m-- }
        arr[m + 1] = key
    }
}
private fun genSa(count: Int): LongArray {
    val arr = LongArray(count)
    var st = 2463534242L.toInt()
    for (i in 0 until count) {
        st = st xor (st shl 13); st = st xor (st ushr 17); st = st xor (st shl 5)
        arr[i] = st.toLong() and 0x7FFFFFFFL
    }
    return arr
}
fun main(args: Array<String>) {
    val count = if (args.isNotEmpty()) maxOf(2, args[0].toInt()) else 2000000
    val cmp: (Long, Long) -> Long = { a, b -> a - b }
    val warm = genSa(minOf(count, 50000))
    qsortSa(warm, 0, warm.size - 1, cmp)
    val arr = genSa(count)
    val t0 = System.nanoTime()
    qsortSa(arr, 0, count - 1, cmp)
    val ms = maxOf(1.0, (System.nanoTime() - t0) / 1e6)
    val chk = arr[0] xor arr[count / 2] xor arr[count - 1]
    println(String.format("checksum=%d count=%d ms=%.0f rate=%.4e", chk, count, ms, count / (ms / 1000.0)))
}
