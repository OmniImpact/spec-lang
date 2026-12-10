// Functional closure pipeline benchmark — Node.js.
const count = Math.max(1, parseInt(process.argv[2] || '2000000', 10));
const data = new Array(count);
let st = 2463534242 >>> 0;
for (let i = 0; i < count; i++) {
  st = (st ^ ((st << 13) >>> 0)) >>> 0;
  st = (st ^ (st >>> 17)) >>> 0;
  st = (st ^ ((st << 5) >>> 0)) >>> 0;
  data[i] = st & 0x7FFFFFFF;
}
const mask = 3, threshold = 100000000, mult = 31, offset = 17, salt = 1234567;
const t0 = performance.now();
const filtered = data.filter((x) => (x & mask) !== 0 && x > threshold);
const mapped = filtered.map((x) => (x * mult + offset) & 0x7FFFFFFF);
let acc = 0n;
for (let i = 0; i < mapped.length; i++) acc += BigInt((mapped[i] ^ salt) >>> 0);
const ms = Math.max(1.0, performance.now() - t0);
console.log(`checksum=${acc.toString()} count=${count} ms=${Math.round(ms)} rate=${(count / (ms / 1000.0)).toExponential(4)}`);
