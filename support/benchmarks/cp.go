// MPSC channel pipeline benchmark — Go (buffered chan int64).
package main

import (
	"fmt"
	"os"
	"strconv"
	"sync"
	"time"
)

func main() {
	msgs := int64(1000000)
	if len(os.Args) > 1 {
		if v, err := strconv.ParseInt(os.Args[1], 10, 64); err == nil {
			msgs = v
		}
	}
	perProd := msgs / 4
	if perProd < 1 { perProd = 1 }
	total := perProd * 4
	ch := make(chan int64, 4096)
	var wg sync.WaitGroup
	t0 := time.Now()
	for p := int64(0); p < 4; p++ {
		wg.Add(1)
		go func(idx int64) {
			defer wg.Done()
			base := idx * 1000000
			for k := int64(1); k <= perProd; k++ {
				ch <- base + k
			}
		}(p)
	}
	var sum int64
	for i := int64(0); i < total; i++ {
		sum += <-ch
	}
	wg.Wait()
	ms := float64(time.Since(t0).Nanoseconds()) / 1e6
	if ms < 1.0 { ms = 1.0 }
	fmt.Printf("checksum=%d msgs=%d ms=%.0f rate=%.4e\n", sum, total, ms, float64(total)/(ms/1000.0))
}
