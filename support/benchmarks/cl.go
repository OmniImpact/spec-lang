// Functional closure pipeline benchmark — Go (capturing closures + filter/map/reduce).
package main

import (
	"fmt"
	"os"
	"strconv"
	"time"
)

func filterSlice(in []int64, pred func(int64) bool) []int64 {
	out := make([]int64, 0, len(in))
	for _, x := range in {
		if pred(x) { out = append(out, x) }
	}
	return out
}
func mapSlice(in []int64, fn func(int64) int64) []int64 {
	out := make([]int64, len(in))
	for i, x := range in { out[i] = fn(x) }
	return out
}
func reduceSlice(in []int64, init int64, fn func(int64, int64) int64) int64 {
	acc := init
	for _, x := range in { acc = fn(acc, x) }
	return acc
}

func main() {
	count := 2000000
	if len(os.Args) > 1 {
		if v, err := strconv.Atoi(os.Args[1]); err == nil && v >= 1 { count = v }
	}
	data := make([]int64, count)
	st := uint32(2463534242)
	for i := 0; i < count; i++ {
		st ^= st << 13; st ^= st >> 17; st ^= st << 5
		data[i] = int64(st & 0x7FFFFFFF)
	}
	mask, threshold, mult, offset, salt := int64(3), int64(100000000), int64(31), int64(17), int64(1234567)
	t0 := time.Now()
	filtered := filterSlice(data, func(x int64) bool { return (x&mask) != 0 && x > threshold })
	mapped := mapSlice(filtered, func(x int64) int64 { return (x*mult + offset) & 0x7FFFFFFF })
	acc := reduceSlice(mapped, 0, func(a, x int64) int64 { return a + (x ^ salt) })
	ms := float64(time.Since(t0).Nanoseconds()) / 1e6
	if ms < 1.0 { ms = 1.0 }
	fmt.Printf("checksum=%d count=%d ms=%.0f rate=%.4e\n", acc, count, ms, float64(count)/(ms/1000.0))
}
