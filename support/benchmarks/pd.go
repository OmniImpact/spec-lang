// Polymorphic virtual dispatch benchmark — Go (interface dispatch).
package main

import (
	"fmt"
	"os"
	"strconv"
	"time"
)

type Shape interface {
	Area() float64
	Perimeter() float64
}
type Circle struct{ r float64 }
func (c *Circle) Area() float64      { return 3.141592653589793 * c.r * c.r }
func (c *Circle) Perimeter() float64 { return 6.283185307179586 * c.r }

type Rect struct{ w, h float64 }
func (r *Rect) Area() float64      { return r.w * r.h }
func (r *Rect) Perimeter() float64 { return 2.0 * (r.w + r.h) }

type Triangle struct{ b, h float64 }
func (t *Triangle) Area() float64      { return 0.5 * t.b * t.h }
func (t *Triangle) Perimeter() float64 { return t.b + t.h + (t.b*t.b + t.h*t.h) }

type Ellipse struct{ a, b float64 }
func (e *Ellipse) Area() float64      { return 3.141592653589793 * e.a * e.b }
func (e *Ellipse) Perimeter() float64 { return 3.141592653589793 * (e.a + e.b) }

func main() {
	rounds := int64(20000)
	if len(os.Args) > 1 {
		if v, err := strconv.ParseInt(os.Args[1], 10, 64); err == nil && v > 0 {
			rounds = v
		}
	}
	const count = 4096
	shapes := make([]Shape, count)
	for i := 0; i < count; i++ {
		a, b := float64((i%97)+1), float64((i%53)+1)
		switch i & 3 {
		case 0: shapes[i] = &Circle{a}
		case 1: shapes[i] = &Rect{a, b}
		case 2: shapes[i] = &Triangle{a, b}
		default: shapes[i] = &Ellipse{a, b}
		}
	}
	t0 := time.Now()
	sum := 0.0
	for r := int64(0); r < rounds; r++ {
		for _, s := range shapes {
			sum += s.Area() + s.Perimeter()
		}
	}
	ms := float64(time.Since(t0).Nanoseconds()) / 1e6
	if ms < 1.0 { ms = 1.0 }
	calls := rounds * count * 2
	fmt.Printf("checksum=%.2f calls=%d ms=%.0f rate=%.4e\n", sum, calls, ms, float64(calls)/(ms/1000.0))
}
