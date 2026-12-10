# Functional closure pipeline benchmark — Python.
import functools, sys, time

count = max(1, int(sys.argv[1])) if len(sys.argv) > 1 else 200000
data = [0] * count
st = 2463534242
for i in range(count):
    st = (st ^ ((st << 13) & 0xFFFFFFFF)) & 0xFFFFFFFF
    st = (st ^ (st >> 17)) & 0xFFFFFFFF
    st = (st ^ ((st << 5) & 0xFFFFFFFF)) & 0xFFFFFFFF
    data[i] = st & 0x7FFFFFFF

mask, threshold, mult, offset, salt = 3, 100000000, 31, 17, 1234567
t0 = time.perf_counter()
filtered = list(filter(lambda x: (x & mask) != 0 and x > threshold, data))
mapped = list(map(lambda x: (x * mult + offset) & 0x7FFFFFFF, filtered))
acc = functools.reduce(lambda a, x: a + (x ^ salt), mapped, 0)
ms = max(1.0, (time.perf_counter() - t0) * 1000.0)
print(f"checksum={acc} count={count} ms={ms:.0f} rate={count / (ms / 1000.0):.4e}")
