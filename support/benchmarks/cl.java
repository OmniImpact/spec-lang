// Functional closure pipeline benchmark — Java.
import java.util.Arrays;
import java.util.function.LongBinaryOperator;
import java.util.function.LongPredicate;
import java.util.function.LongUnaryOperator;

class ClosurePipe {
    static long[] filterArr(long[] in, LongPredicate pred) {
        long[] out = new long[in.length];
        int len = 0;
        for (long x : in) if (pred.test(x)) out[len++] = x;
        return Arrays.copyOf(out, len);
    }
    static long[] mapArr(long[] in, LongUnaryOperator fn) {
        long[] out = new long[in.length];
        for (int i = 0; i < in.length; i++) out[i] = fn.applyAsLong(in[i]);
        return out;
    }
    static long reduceArr(long[] in, long init, LongBinaryOperator fn) {
        long acc = init;
        for (long x : in) acc = fn.applyAsLong(acc, x);
        return acc;
    }
    static long run(long[] data, long mask, long threshold, long mult, long offset, long salt) {
        long[] filtered = filterArr(data, x -> (x & mask) != 0 && x > threshold);
        long[] mapped = mapArr(filtered, x -> (x * mult + offset) & 0x7FFFFFFFL);
        return reduceArr(mapped, 0L, (a, x) -> a + (x ^ salt));
    }
    public static void main(String[] args) {
        int count = args.length > 0 ? Math.max(1, Integer.parseInt(args[0])) : 2000000;
        long[] data = new long[count];
        int st = (int) 2463534242L;
        for (int i = 0; i < count; i++) {
            st ^= st << 13; st ^= st >>> 17; st ^= st << 5;
            data[i] = st & 0x7FFFFFFFL;
        }
        long mask = 3, threshold = 100000000L, mult = 31, offset = 17, salt = 1234567L;
        run(Arrays.copyOf(data, Math.min(count, 50000)), mask, threshold, mult, offset, salt);
        long t0 = System.nanoTime();
        long acc = run(data, mask, threshold, mult, offset, salt);
        double ms = Math.max(1.0, (System.nanoTime() - t0) / 1e6);
        System.out.printf("checksum=%d count=%d ms=%.0f rate=%.4e%n", acc, count, ms, count / (ms / 1000.0));
    }
}
