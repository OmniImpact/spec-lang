// In-place Quicksort benchmark — Node.js.
function qsortImpl(arr, lo, hi, cmp) {
  while (hi - lo > 16) {
    const mid = lo + ((hi - lo) >> 1);
    let a = arr[lo], b = arr[mid], c = arr[hi];
    if (cmp(b, a) < 0) { arr[lo] = b; arr[mid] = a; const t = a; a = b; b = t; }
    if (cmp(c, b) < 0) {
      arr[mid] = c; arr[hi] = b; const t = b; b = c; c = t;
      if (cmp(b, a) < 0) { arr[lo] = b; arr[mid] = a; const t2 = a; a = b; b = t2; }
    }
    const pivot = b; let i = lo, j = hi;
    while (i <= j) {
      while (cmp(arr[i], pivot) < 0) i++;
      while (cmp(pivot, arr[j]) < 0) j--;
      if (i <= j) { const vi = arr[i]; arr[i] = arr[j]; arr[j] = vi; i++; j--; }
    }
    if (j - lo < hi - i) {
      if (lo < j) qsortImpl(arr, lo, j, cmp);
      lo = i;
    } else {
      if (i < hi) qsortImpl(arr, i, hi, cmp);
      hi = j;
    }
  }
  for (let k = lo + 1; k <= hi; k++) {
    const key = arr[k]; let m = k - 1;
    while (m >= lo && cmp(key, arr[m]) < 0) { arr[m + 1] = arr[m]; m--; }
    arr[m + 1] = key;
  }
}

const count = Math.max(2, parseInt(process.argv[2] || '2000000', 10));
const arr = new Array(count);
let st = 2463534242 >>> 0;
for (let i = 0; i < count; i++) {
  st = (st ^ ((st << 13) >>> 0)) >>> 0;
  st = (st ^ (st >>> 17)) >>> 0;
  st = (st ^ ((st << 5) >>> 0)) >>> 0;
  arr[i] = st & 0x7FFFFFFF;
}
const cmp = (a, b) => a - b;
const t0 = performance.now();
qsortImpl(arr, 0, count - 1, cmp);
const ms = Math.max(1.0, performance.now() - t0);
const chk = (arr[0] ^ arr[count >> 1] ^ arr[count - 1]) >>> 0;
console.log(`checksum=${chk} count=${count} ms=${Math.round(ms)} rate=${(count / (ms / 1000.0)).toExponential(4)}`);
