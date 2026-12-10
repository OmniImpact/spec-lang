// MPSC channel pipeline benchmark — Node.js (worker_threads postMessage).
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');

if (!isMainThread) {
  const { pIdx, perProd } = workerData;
  const base = pIdx * 1000000;
  for (let k = 1; k <= perProd; k++) parentPort.postMessage(base + k);
  process.exit(0);
}

const msgs = parseInt(process.argv[2] || '100000', 10);
const perProd = Math.max(1, Math.floor(msgs / 4));
const total = perProd * 4;
const t0 = performance.now();
let sum = 0n;
let got = 0;

for (let p = 0; p < 4; p++) {
  const w = new Worker(__filename, { workerData: { pIdx: p, perProd } });
  w.on('message', (v) => {
    sum += BigInt(v);
    got++;
    if (got === total) {
      const ms = Math.max(1.0, performance.now() - t0);
      console.log(`checksum=${sum.toString()} msgs=${total} ms=${Math.round(ms)} rate=${(total / (ms / 1000.0)).toExponential(4)}`);
    }
  });
}
