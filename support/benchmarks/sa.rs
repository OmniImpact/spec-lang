// In-place Quicksort benchmark — Rust (median-of-3 + insertion sort + comparator closure).
use std::env;
use std::time::Instant;

fn qsort_impl<F: Fn(i64, i64) -> i64 + Copy>(arr: &mut [i64], mut lo: isize, mut hi: isize, cmp: F) {
    while hi - lo > 16 {
        let mid = lo + ((hi - lo) >> 1);
        let (mut a, mut b, mut c) = (arr[lo as usize], arr[mid as usize], arr[hi as usize]);
        if cmp(b, a) < 0 { arr[lo as usize] = b; arr[mid as usize] = a; std::mem::swap(&mut a, &mut b); }
        if cmp(c, b) < 0 {
            arr[mid as usize] = c; arr[hi as usize] = b; std::mem::swap(&mut b, &mut c);
            if cmp(b, a) < 0 { arr[lo as usize] = b; arr[mid as usize] = a; std::mem::swap(&mut a, &mut b); }
        }
        let pivot = b;
        let (mut i, mut j) = (lo, hi);
        while i <= j {
            while cmp(arr[i as usize], pivot) < 0 { i += 1; }
            while cmp(pivot, arr[j as usize]) < 0 { j -= 1; }
            if i <= j {
                arr.swap(i as usize, j as usize);
                i += 1; j -= 1;
            }
        }
        if j - lo < hi - i {
            if lo < j { qsort_impl(arr, lo, j, cmp); }
            lo = i;
        } else {
            if i < hi { qsort_impl(arr, i, hi, cmp); }
            hi = j;
        }
    }
    for k in (lo + 1)..=hi {
        let key = arr[k as usize];
        let mut m = k - 1;
        while m >= lo && cmp(key, arr[m as usize]) < 0 {
            arr[(m + 1) as usize] = arr[m as usize];
            m -= 1;
        }
        arr[(m + 1) as usize] = key;
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let count: usize = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(2_000_000).max(2);
    let mut arr = Vec::with_capacity(count);
    let mut st: u32 = 2463534242;
    for _ in 0..count {
        st ^= st << 13; st ^= st >> 17; st ^= st << 5;
        arr.push((st & 0x7FFF_FFFF) as i64);
    }
    let cmp = |a: i64, b: i64| a - b;
    let t0 = Instant::now();
    qsort_impl(&mut arr, 0, (count - 1) as isize, cmp);
    let ms = (t0.elapsed().as_secs_f64() * 1000.0).max(1.0);
    let chk = arr[0] ^ arr[count / 2] ^ arr[count - 1];
    println!("checksum={} count={} ms={:.0} rate={:.4e}", chk, count, ms, (count as f64) / (ms / 1000.0));
}
