// In-place Quicksort benchmark — Java.
class SortArray {
    @FunctionalInterface interface Cmp { long apply(long a, long b); }
    static void qsortImpl(long[] arr, int lo, int hi, Cmp cmp) {
        while (hi - lo > 16) {
            int mid = lo + ((hi - lo) >> 1);
            long a = arr[lo], b = arr[mid], c = arr[hi];
            if (cmp.apply(b, a) < 0) { arr[lo] = b; arr[mid] = a; long t = a; a = b; b = t; }
            if (cmp.apply(c, b) < 0) {
                arr[mid] = c; arr[hi] = b; long t = b; b = c; c = t;
                if (cmp.apply(b, a) < 0) { arr[lo] = b; arr[mid] = a; long t2 = a; a = b; b = t2; }
            }
            long pivot = b; int i = lo, j = hi;
            while (i <= j) {
                while (cmp.apply(arr[i], pivot) < 0) i++;
                while (cmp.apply(pivot, arr[j]) < 0) j--;
                if (i <= j) { long vi = arr[i]; arr[i] = arr[j]; arr[j] = vi; i++; j--; }
            }
            if (j - lo < hi - i) {
                if (lo < j) qsortImpl(arr, lo, j, cmp);
                lo = i;
            } else {
                if (i < hi) qsortImpl(arr, i, hi, cmp);
                hi = j;
            }
        }
        for (int k = lo + 1; k <= hi; k++) {
            long key = arr[k]; int m = k - 1;
            while (m >= lo && cmp.apply(key, arr[m]) < 0) { arr[m + 1] = arr[m]; m--; }
            arr[m + 1] = key;
        }
    }
    static long[] gen(int count) {
        long[] arr = new long[count];
        int st = (int) 2463534242L;
        for (int i = 0; i < count; i++) {
            st ^= st << 13; st ^= st >>> 17; st ^= st << 5;
            arr[i] = st & 0x7FFFFFFFL;
        }
        return arr;
    }
    public static void main(String[] args) {
        int count = args.length > 0 ? Math.max(2, Integer.parseInt(args[0])) : 2000000;
        Cmp cmp = (a, b) -> a - b;
        long[] warm = gen(Math.min(count, 50000));
        qsortImpl(warm, 0, warm.length - 1, cmp);
        long[] arr = gen(count);
        long t0 = System.nanoTime();
        qsortImpl(arr, 0, count - 1, cmp);
        double ms = Math.max(1.0, (System.nanoTime() - t0) / 1e6);
        long chk = arr[0] ^ arr[count / 2] ^ arr[count - 1];
        System.out.printf("checksum=%d count=%d ms=%.0f rate=%.4e%n", chk, count, ms, count / (ms / 1000.0));
    }
}
