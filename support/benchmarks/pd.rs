// Polymorphic virtual dispatch benchmark — Rust (Box<dyn Shape>).
use std::env;
use std::time::Instant;

trait Shape {
    fn area(&self) -> f64;
    fn perimeter(&self) -> f64;
}
struct Circle { r: f64 }
impl Shape for Circle {
    fn area(&self) -> f64 { 3.141592653589793 * self.r * self.r }
    fn perimeter(&self) -> f64 { 6.283185307179586 * self.r }
}
struct Rect { w: f64, h: f64 }
impl Shape for Rect {
    fn area(&self) -> f64 { self.w * self.h }
    fn perimeter(&self) -> f64 { 2.0 * (self.w + self.h) }
}
struct Triangle { b: f64, h: f64 }
impl Shape for Triangle {
    fn area(&self) -> f64 { 0.5 * self.b * self.h }
    fn perimeter(&self) -> f64 { self.b + self.h + (self.b * self.b + self.h * self.h) }
}
struct Ellipse { a: f64, b: f64 }
impl Shape for Ellipse {
    fn area(&self) -> f64 { 3.141592653589793 * self.a * self.b }
    fn perimeter(&self) -> f64 { 3.141592653589793 * (self.a + self.b) }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let rounds: i64 = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(20_000).max(1);
    let count: usize = 4096;
    let mut shapes: Vec<Box<dyn Shape>> = Vec::with_capacity(count);
    for i in 0..count {
        let a = ((i % 97) + 1) as f64;
        let b = ((i % 53) + 1) as f64;
        let s: Box<dyn Shape> = match i & 3 {
            0 => Box::new(Circle { r: a }),
            1 => Box::new(Rect { w: a, h: b }),
            2 => Box::new(Triangle { b: a, h: b }),
            _ => Box::new(Ellipse { a, b }),
        };
        shapes.push(s);
    }
    let t0 = Instant::now();
    let mut sum = 0.0_f64;
    for _ in 0..rounds {
        for s in &shapes {
            sum += s.area() + s.perimeter();
        }
    }
    let ms = (t0.elapsed().as_secs_f64() * 1000.0).max(1.0);
    let calls = rounds * (count as i64) * 2;
    println!("checksum={:.2} calls={} ms={:.0} rate={:.4e}", sum, calls, ms, (calls as f64) / (ms / 1000.0));
}
