# `cleopi:model` Symbol Guides

Pure domain math, atomic shared-slot telemetry, and ASCII unit-circle grid rendering.

<!-- @before cleopi:model:PiStats:estimatePi -->
Computes the Monte Carlo Pi approximation `4.0 * hits / samples`, safely returning `0.0` when `samples <= 0`.
<!-- @after cleopi:model:PiStats:estimatePi -->
```spec
local PiStats is stats: ();
local Float is pi: stats:estimatePi(hits: 785, samples: 1000);
local String is formatted: stats:piText(value: pi); # "3.140"
```
<!-- @end -->

<!-- @before cleopi:model:PiTelemetry:recordBatch -->
Atomically accumulates a worker batch's sample and hit counts into shared slots `SLOT_SAMPLES` and `SLOT_HITS` without locks.
<!-- @after cleopi:model:PiTelemetry:recordBatch -->
```spec
local PiTelemetry is telemetry: ();
telemetry:reset(threads: 4);
telemetry:setWorkerActive(threadIndex: 0, active: true);
telemetry:recordBatch(batchSamples: 1000, batchHits: 785);
```
<!-- @end -->

<!-- @before cleopi:model:DomainGrid:renderRow -->
Renders one horizontal row of the `[-1, 1] x [-1, 1]` unit circle, overlaying colored `●` markers for active worker positions.
<!-- @after cleopi:model:DomainGrid:renderRow -->
```spec
local DomainGrid is grid: (width: 44, height: 20);
local String is row0: grid:renderRow(row: 0, threads: 4, telemetry: telemetry);
```
<!-- @end -->
