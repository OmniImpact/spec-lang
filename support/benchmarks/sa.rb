# In-place Quicksort benchmark — Ruby.
def qsort_impl(arr, lo, hi, cmp)
  while hi - lo > 16
    mid = lo + ((hi - lo) >> 1)
    a = arr[lo]; b = arr[mid]; c = arr[hi]
    if cmp.call(b, a) < 0
      arr[lo] = b; arr[mid] = a; a, b = b, a
    end
    if cmp.call(c, b) < 0
      arr[mid] = c; arr[hi] = b; b, c = c, b
      if cmp.call(b, a) < 0
        arr[lo] = b; arr[mid] = a; a, b = b, a
      end
    end
    pivot = b; i = lo; j = hi
    while i <= j
      i += 1 while cmp.call(arr[i], pivot) < 0
      j -= 1 while cmp.call(pivot, arr[j]) < 0
      if i <= j
        arr[i], arr[j] = arr[j], arr[i]
        i += 1; j -= 1
      end
    end
    if j - lo < hi - i
      qsort_impl(arr, lo, j, cmp) if lo < j
      lo = i
    else
      qsort_impl(arr, i, hi, cmp) if i < hi
      hi = j
    end
  end
  k = lo + 1
  while k <= hi
    key = arr[k]; m = k - 1
    while m >= lo && cmp.call(key, arr[m]) < 0
      arr[m + 1] = arr[m]
      m -= 1
    end
    arr[m + 1] = key
    k += 1
  end
end

count = ARGV[0] ? [2, ARGV[0].to_i].max : 200000
arr = Array.new(count, 0)
st = 2463534242
i = 0
while i < count
  st = (st ^ ((st << 13) & 0xFFFFFFFF)) & 0xFFFFFFFF
  st = (st ^ (st >> 17)) & 0xFFFFFFFF
  st = (st ^ ((st << 5) & 0xFFFFFFFF)) & 0xFFFFFFFF
  arr[i] = st & 0x7FFFFFFF
  i += 1
end

cmp = ->(a, b) { a - b }
t0 = Process.clock_gettime(Process::CLOCK_MONOTONIC)
qsort_impl(arr, 0, count - 1, cmp)
ms = [(Process.clock_gettime(Process::CLOCK_MONOTONIC) - t0) * 1000.0, 1.0].max
chk = arr[0] ^ arr[count / 2] ^ arr[count - 1]
printf("checksum=%d count=%d ms=%.0f rate=%.4e\n", chk, count, ms, count / (ms / 1000.0))
