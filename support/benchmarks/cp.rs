// MPSC channel pipeline benchmark — Rust (std::sync::mpsc::channel).
use std::env;
use std::sync::mpsc;
use std::thread;
use std::time::Instant;

fn main() {
    let args: Vec<String> = env::args().collect();
    let msgs: i64 = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(1_000_000);
    let per_prod = (msgs / 4).max(1);
    let total = per_prod * 4;
    let (tx, rx) = mpsc::channel::<i64>();
    let t0 = Instant::now();
    let mut handles = Vec::with_capacity(4);
    for p in 0..4_i64 {
        let txp = tx.clone();
        handles.push(thread::spawn(move || {
            let base = p * 1_000_000;
            for k in 1..=per_prod {
                txp.send(base + k).unwrap();
            }
        }));
    }
    drop(tx);
    let mut sum: i64 = 0;
    for _ in 0..total {
        sum += rx.recv().unwrap();
    }
    for h in handles { h.join().unwrap(); }
    let ms = (t0.elapsed().as_secs_f64() * 1000.0).max(1.0);
    println!("checksum={} msgs={} ms={:.0} rate={:.4e}", sum, total, ms, (total as f64) / (ms / 1000.0));
}
