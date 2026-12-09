#! Package cleopi:model
#! Atomic shared-slot telemetry for parallel Monte Carlo Pi workers.

## Encapsulates atomic slot offsets for sample/hit totals, worker coordinates, and active flags.
Class is PiTelemetry{
	replace [String] is namespace: ['cleopi', 'model'];

	merge [[String]] is using: [
		['base', 'sys', as Process()],
		['cleopi', 'util', CleoPiConstants]
	];

	## Resets all counters and initializes [threads] worker slots to centered idle state.
	##
	## @param threads: Number of worker threads to initialize.
	Function is reset(Int is threads){
		atomicPut(slot: CleoPiConstants:SLOT_SAMPLES, value: 0);
		atomicPut(slot: CleoPiConstants:SLOT_HITS, value: 0);
		times threads { (Int is wi)
			atomicPut(slot: CleoPiConstants:SLOT_COORDS_BASE + wi * 2, value: CleoPiConstants:IDLE_COORD);
			atomicPut(slot: CleoPiConstants:SLOT_COORDS_BASE + wi * 2 + 1, value: CleoPiConstants:IDLE_COORD);
			atomicPut(slot: CleoPiConstants:SLOT_ACTIVE_BASE + wi, value: 0);
		}
	}

	## Atomically adds a completed batch's [batchSamples] and [batchHits] to the global totals.
	##
	## @param batchSamples: Number of samples completed in the batch.
	## @param batchHits: Number of unit-circle hits in the batch.
	Function is recordBatch(Int is batchSamples, Int is batchHits){
		atomicAdd(slot: CleoPiConstants:SLOT_SAMPLES, value: batchSamples);
		atomicAdd(slot: CleoPiConstants:SLOT_HITS, value: batchHits);
	}

	## Updates the normalized `[0, 1000)` position of [threadIndex].
	##
	## @param threadIndex: Zero-based worker thread index.
	## @param x: Normalized X coordinate in `[0, 1000)`.
	## @param y: Normalized Y coordinate in `[0, 1000)`.
	Function is setWorkerPos(Int is threadIndex, Int is x, Int is y){
		atomicPut(slot: CleoPiConstants:SLOT_COORDS_BASE + threadIndex * 2, value: x);
		atomicPut(slot: CleoPiConstants:SLOT_COORDS_BASE + threadIndex * 2 + 1, value: y);
	}

	## Marks [threadIndex] as active (`1`) or idle (`0`).
	##
	## @param threadIndex: Zero-based worker thread index.
	## @param active: `true` while the worker is executing, `false` when finished.
	Function is setWorkerActive(Int is threadIndex, Boolean is active){
		atomicPut(slot: CleoPiConstants:SLOT_ACTIVE_BASE + threadIndex, value: if({ active }, { 1 }, { 0 }));
	}

	## Returns the total sample count recorded across all workers.
	##
	## @return: Atomic sample count.
	Function of Int is samples(){ atomicGet(slot: CleoPiConstants:SLOT_SAMPLES) }

	## Returns the total unit-circle hit count recorded across all workers.
	##
	## @return: Atomic hit count.
	Function of Int is hits(){ atomicGet(slot: CleoPiConstants:SLOT_HITS) }

	## Returns the last recorded normalized X coordinate for [threadIndex].
	##
	## @param threadIndex: Zero-based worker thread index.
	## @return: Normalized X coordinate in `[0, 1000)`.
	Function of Int is workerX(Int is threadIndex){ atomicGet(slot: CleoPiConstants:SLOT_COORDS_BASE + threadIndex * 2) }

	## Returns the last recorded normalized Y coordinate for [threadIndex].
	##
	## @param threadIndex: Zero-based worker thread index.
	## @return: Normalized Y coordinate in `[0, 1000)`.
	Function of Int is workerY(Int is threadIndex){ atomicGet(slot: CleoPiConstants:SLOT_COORDS_BASE + threadIndex * 2 + 1) }

	## Returns `true` when [threadIndex] is currently marked active.
	##
	## @param threadIndex: Zero-based worker thread index.
	## @return: Worker active flag.
	Function of Boolean is isWorkerActive(Int is threadIndex){ atomicGet(slot: CleoPiConstants:SLOT_ACTIVE_BASE + threadIndex) != 0 }
}
