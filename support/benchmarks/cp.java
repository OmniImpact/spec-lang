// MPSC channel pipeline benchmark — Java (ArrayBlockingQueue).
import java.util.concurrent.ArrayBlockingQueue;

class ChannelPipe {
    static long run(long perProd) throws Exception {
        long total = perProd * 4L;
        ArrayBlockingQueue<Long> q = new ArrayBlockingQueue<>(4096);
        Thread[] th = new Thread[4];
        for (int p = 0; p < 4; p++) {
            final long base = (long) p * 1000000L;
            th[p] = new Thread(() -> {
                try {
                    for (long k = 1; k <= perProd; k++) q.put(base + k);
                } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            });
            th[p].start();
        }
        long sum = 0;
        for (long i = 0; i < total; i++) sum += q.take();
        for (Thread t : th) t.join();
        return sum;
    }
    public static void main(String[] args) throws Exception {
        long msgs = args.length > 0 ? Long.parseLong(args[0]) : 1000000L;
        long perProd = Math.max(1L, msgs / 4L);
        long total = perProd * 4L;
        run(Math.min(perProd, 10000L)); // JIT warm-up
        long t0 = System.nanoTime();
        long sum = run(perProd);
        double ms = Math.max(1.0, (System.nanoTime() - t0) / 1e6);
        System.out.printf("checksum=%d msgs=%d ms=%.0f rate=%.4e%n", sum, total, ms, total / (ms / 1000.0));
    }
}
