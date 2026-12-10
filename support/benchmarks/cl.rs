// Functional closure pipeline benchmark — Rust (capturing closures + filter/map/fold).
use std::env;
use std::time::Instant;

fn main() {
    let args: Vec<String> = env::args().collect();
    let count: usize = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(2_000_000).max(1);
    let mut data = Vec::with_capacity(count);
    let mut st: u32 = 2463534242;
    for _ in 0..count {
        st ^= st << 13; st ^= st >> 17; st ^= st << 5;
        data.push((st & 0x7FFF_FFFF) as i64);
    }
    let (mask, threshold, mult, offset, salt) = (3_i64, 100_000_000_i64, 31_i64, 17_i64, 1_234_567_i64);
    let t0 = Instant::now();
    let filtered: Vec<i64> = data.iter().copied().filter(|&x| (x & mask) != 0 && x > threshold).collect();
    let mapped: Vec<i64> = filtered.iter().copied().map(|x| (x * mult + offset) & 0x7FFF_FFFF).collect();
    let acc: i64 = mapped.iter().copied().fold(0_i64, |a, x| a + (x ^ salt));
    let ms = (t0.elapsed().as_secs_f64() * 1000.0).max(1.0);
    println!("checksum={} count={} ms={:.0} rate={:.4e}", acc, count, ms, (count as f64) / (ms / 1000.0));
}
