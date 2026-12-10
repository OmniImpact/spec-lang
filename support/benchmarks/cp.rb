# MPSC channel pipeline benchmark — Ruby (Thread + SizedQueue).
msgs = ARGV[0] ? ARGV[0].to_i : 100000
per_prod = [1, msgs / 4].max
total = per_prod * 4
q = Thread::SizedQueue.new(4096)

t0 = Process.clock_gettime(Process::CLOCK_MONOTONIC)
threads = (0...4).map do |p|
  Thread.new do
    base = p * 1000000
    k = 1
    while k <= per_prod
      q.push(base + k)
      k += 1
    end
  end
end
sum = 0
i = 0
while i < total
  sum += q.pop
  i += 1
end
threads.each(&:join)
ms = [(Process.clock_gettime(Process::CLOCK_MONOTONIC) - t0) * 1000.0, 1.0].max
printf("checksum=%d msgs=%d ms=%.0f rate=%.4e\n", sum, total, ms, total / (ms / 1000.0))
