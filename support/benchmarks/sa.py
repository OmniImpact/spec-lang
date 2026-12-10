# In-place Quicksort benchmark — Python.
import sys, time

def qsort_impl(arr, lo, hi, cmp):
    while hi - lo > 16:
        mid = lo + ((hi - lo) >> 1)
        a, b, c = arr[lo], arr[mid], arr[hi]
        if cmp(b, a) < 0: arr[lo], arr[mid], a, b = b, a, b, a
        if cmp(c, b) < 0:
            arr[mid], arr[hi], b, c = c, b, c, b
            if cmp(b, a) < 0: arr[lo], arr[mid], a, b = b, a, b, a
        pivot, i, j = b, lo, hi
        while i <= j:
            while cmp(arr[i], pivot) < 0: i += 1
            while cmp(pivot, arr[j]) < 0: j -= 1
            if i <= j:
                arr[i], arr[j] = arr[j], arr[i]
                i += 1; j -= 1
        if j - lo < hi - i:
            if lo < j: qsort_impl(arr, lo, j, cmp)
            lo = i
        else:
            if i < hi: qsort_impl(arr, i, hi, cmp)
            hi = j
    for k in range(lo + 1, hi + 1):
        key, m = arr[k], k - 1
        while m >= lo and cmp(key, arr[m]) < 0:
            arr[m + 1] = arr[m]
            m -= 1
        arr[m + 1] = key

count = max(2, int(sys.argv[1])) if len(sys.argv) > 1 else 200000
arr = [0] * count
st = 2463534242
for i in range(count):
    st = (st ^ ((st << 13) & 0xFFFFFFFF)) & 0xFFFFFFFF
    st = (st ^ (st >> 17)) & 0xFFFFFFFF
    st = (st ^ ((st << 5) & 0xFFFFFFFF)) & 0xFFFFFFFF
    arr[i] = st & 0x7FFFFFFF

cmp_fn = lambda a, b: a - b
t0 = time.perf_counter()
qsort_impl(arr, 0, count - 1, cmp_fn)
ms = max(1.0, (time.perf_counter() - t0) * 1000.0)
chk = arr[0] ^ arr[count // 2] ^ arr[count - 1]
print(f"checksum={chk} count={count} ms={ms:.0f} rate={count / (ms / 1000.0):.4e}")
