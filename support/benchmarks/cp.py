# MPSC channel pipeline benchmark — Python (threading + queue.Queue).
import queue, sys, threading, time

msgs = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
per_prod = max(1, msgs // 4)
total = per_prod * 4
q = queue.Queue(maxsize=4096)

def producer(p_idx):
    base = p_idx * 1000000
    for k in range(1, per_prod + 1):
        q.put(base + k)

t0 = time.perf_counter()
threads = [threading.Thread(target=producer, args=(p,)) for p in range(4)]
for t in threads: t.start()
total_sum = 0
for _ in range(total):
    total_sum += q.get()
for t in threads: t.join()
ms = max(1.0, (time.perf_counter() - t0) * 1000.0)
print(f"checksum={total_sum} msgs={total} ms={ms:.0f} rate={total / (ms / 1000.0):.4e}")
