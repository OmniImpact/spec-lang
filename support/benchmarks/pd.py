# Polymorphic virtual dispatch benchmark — Python.
import sys, time

class Circle:
    __slots__ = ('r',)
    def __init__(self, r): self.r = r
    def area(self): return 3.141592653589793 * self.r * self.r
    def perimeter(self): return 6.283185307179586 * self.r

class Rect:
    __slots__ = ('w', 'h')
    def __init__(self, w, h): self.w = w; self.h = h
    def area(self): return self.w * self.h
    def perimeter(self): return 2.0 * (self.w + self.h)

class Triangle:
    __slots__ = ('b', 'h')
    def __init__(self, b, h): self.b = b; self.h = h
    def area(self): return 0.5 * self.b * self.h
    def perimeter(self): return self.b + self.h + (self.b * self.b + self.h * self.h)

class Ellipse:
    __slots__ = ('a', 'b')
    def __init__(self, a, b): self.a = a; self.b = b
    def area(self): return 3.141592653589793 * self.a * self.b
    def perimeter(self): return 3.141592653589793 * (self.a + self.b)

rounds = max(1, int(sys.argv[1])) if len(sys.argv) > 1 else 500
count = 4096
shapes = []
for i in range(count):
    a, b = float((i % 97) + 1), float((i % 53) + 1)
    k = i & 3
    shapes.append(Circle(a) if k == 0 else Rect(a, b) if k == 1 else Triangle(a, b) if k == 2 else Ellipse(a, b))

t0 = time.perf_counter()
total = 0.0
for _ in range(rounds):
    for s in shapes:
        total += s.area() + s.perimeter()
ms = max(1.0, (time.perf_counter() - t0) * 1000.0)
calls = rounds * count * 2
print(f"checksum={total:.2f} calls={calls} ms={ms:.0f} rate={calls / (ms / 1000.0):.4e}")
