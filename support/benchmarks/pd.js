// Polymorphic virtual dispatch benchmark — Node.js.
class Circle { constructor(r) { this.r = r; } area() { return 3.141592653589793 * this.r * this.r; } perimeter() { return 6.283185307179586 * this.r; } }
class Rect { constructor(w, h) { this.w = w; this.h = h; } area() { return this.w * this.h; } perimeter() { return 2.0 * (this.w + this.h); } }
class Triangle { constructor(b, h) { this.b = b; this.h = h; } area() { return 0.5 * this.b * this.h; } perimeter() { return this.b + this.h + (this.b * this.b + this.h * this.h); } }
class Ellipse { constructor(a, b) { this.a = a; this.b = b; } area() { return 3.141592653589793 * this.a * this.b; } perimeter() { return 3.141592653589793 * (this.a + this.b); } }

const rounds = Math.max(1, parseInt(process.argv[2] || '20000', 10));
const count = 4096;
const shapes = new Array(count);
for (let i = 0; i < count; i++) {
  const a = (i % 97) + 1, b = (i % 53) + 1;
  const k = i & 3;
  shapes[i] = k === 0 ? new Circle(a) : k === 1 ? new Rect(a, b) : k === 2 ? new Triangle(a, b) : new Ellipse(a, b);
}
const t0 = performance.now();
let sum = 0.0;
for (let r = 0; r < rounds; r++) {
  for (let j = 0; j < count; j++) {
    const s = shapes[j];
    sum += s.area() + s.perimeter();
  }
}
const ms = Math.max(1.0, performance.now() - t0);
const calls = rounds * count * 2;
console.log(`checksum=${sum.toFixed(2)} calls=${calls} ms=${Math.round(ms)} rate=${(calls / (ms / 1000.0)).toExponential(4)}`);
