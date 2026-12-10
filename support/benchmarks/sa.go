// In-place Quicksort benchmark — Go (median-of-3 + insertion sort + comparator func).
package main

import (
	"fmt"
	"os"
	"strconv"
	"time"
)

func qsortImpl(arr []int64, lo, hi int, cmp func(int64, int64) int64) {
	for hi-lo > 16 {
		mid := lo + ((hi - lo) >> 1)
		a, b, c := arr[lo], arr[mid], arr[hi]
		if cmp(b, a) < 0 { arr[lo], arr[mid], a, b = b, a, b, a }
		if cmp(c, b) < 0 {
			arr[mid], arr[hi], b, c = c, b, c, b
			if cmp(b, a) < 0 { arr[lo], arr[mid], a, b = b, a, b, a }
		}
		pivot, i, j := b, lo, hi
		for i <= j {
			for cmp(arr[i], pivot) < 0 { i++ }
			for cmp(pivot, arr[j]) < 0 { j-- }
			if i <= j {
				arr[i], arr[j] = arr[j], arr[i]
				i++; j--
			}
		}
		if j-lo < hi-i {
			if lo < j { qsortImpl(arr, lo, j, cmp) }
			lo = i
		} else {
			if i < hi { qsortImpl(arr, i, hi, cmp) }
			hi = j
		}
	}
	for k := lo + 1; k <= hi; k++ {
		key, m := arr[k], k-1
		for m >= lo && cmp(key, arr[m]) < 0 {
			arr[m+1] = arr[m]
			m--
		}
		arr[m+1] = key
	}
}

func main() {
	count := 2000000
	if len(os.Args) > 1 {
		if v, err := strconv.Atoi(os.Args[1]); err == nil && v >= 2 { count = v }
	}
	arr := make([]int64, count)
	st := uint32(2463534242)
	for i := 0; i < count; i++ {
		st ^= st << 13; st ^= st >> 17; st ^= st << 5
		arr[i] = int64(st & 0x7FFFFFFF)
	}
	cmp := func(a, b int64) int64 { return a - b }
	t0 := time.Now()
	qsortImpl(arr, 0, count-1, cmp)
	ms := float64(time.Since(t0).Nanoseconds()) / 1e6
	if ms < 1.0 { ms = 1.0 }
	chk := arr[0] ^ arr[count/2] ^ arr[count-1]
	fmt.Printf("checksum=%d count=%d ms=%.0f rate=%.4e\n", chk, count, ms, float64(count)/(ms/1000.0))
}
