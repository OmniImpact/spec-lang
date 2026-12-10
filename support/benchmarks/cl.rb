# Functional closure pipeline benchmark — Ruby.
count = ARGV[0] ? [1, ARGV[0].to_i].max : 200000
data = Array.new(count, 0)
st = 2463534242
i = 0
while i < count
  st = (st ^ ((st << 13) & 0xFFFFFFFF)) & 0xFFFFFFFF
  st = (st ^ (st >> 17)) & 0xFFFFFFFF
  st = (st ^ ((st << 5) & 0xFFFFFFFF)) & 0xFFFFFFFF
  data[i] = st & 0x7FFFFFFF
  i += 1
end

mask = 3; threshold = 100000000; mult = 31; offset = 17; salt = 1234567
t0 = Process.clock_gettime(Process::CLOCK_MONOTONIC)
filtered = data.select { |x| (x & mask) != 0 && x > threshold }
mapped = filtered.map { |x| (x * mult + offset) & 0x7FFFFFFF }
acc = mapped.reduce(0) { |a, x| a + (x ^ salt) }
ms = [(Process.clock_gettime(Process::CLOCK_MONOTONIC) - t0) * 1000.0, 1.0].max
printf("checksum=%d count=%d ms=%.0f rate=%.4e\n", acc, count, ms, count / (ms / 1000.0))
