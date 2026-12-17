#! Package cleopi:model
#! Instance-owned atomic telemetry for parallel Monte Carlo Pi workers.

## Encapsulates instance-owned atomic boxes for sample/hit totals, worker coordinates, and active flags.
Class is PiTelemetry{
	replace [String] is namespace: ['cleopi', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['cleopi', 'util', CleoPiConstants]
	];

	local |Int| is totalSamples: 0;
	local |Int| is totalHits: 0;
	local Array of |Int| is workerXs: Array();
	local Array of |Int| is workerYs: Array();
	local Array of |Int| is workerActives: Array();

	## Resets all counters and initializes [threads] worker slots to centered idle state.
	##
	## @param threads: Number of worker threads to initialize.
	Function is reset(Int is threads){
		totalSamples:set(value: 0);
		totalHits:set(value: 0);
		workerXs: Array();
		workerYs: Array();
		workerActives: Array();
		times threads { (Int is _wi)
			local |Int| is xBox: CleoPiConstants:IDLE_COORD;
			local |Int| is yBox: CleoPiConstants:IDLE_COORD;
			local |Int| is activeBox: 0;
			workerXs:add(item: xBox);
			workerYs:add(item: yBox);
			workerActives:add(item: activeBox);
		}
	}

	## Atomically adds a completed batch's [batchSamples] and [batchHits] to the instance totals.
	##
	## @param batchSamples: Number of samples completed in the batch.
	## @param batchHits: Number of unit-circle hits in the batch.
	Function is recordBatch(Int is batchSamples, Int is batchHits){
		totalSamples:add(delta: batchSamples);
		totalHits:add(delta: batchHits);
	}

	## Updates the normalized `[0, 1000)` position of [threadIndex].
	##
	## @param threadIndex: Zero-based worker thread index.
	## @param x: Normalized X coordinate in `[0, 1000)`.
	## @param y: Normalized Y coordinate in `[0, 1000)`.
	Function is setWorkerPos(Int is threadIndex, Int is x, Int is y){
		if { threadIndex >= 0 && threadIndex < workerXs:length() } then {
			workerXs:get(index: threadIndex):set(value: x);
			workerYs:get(index: threadIndex):set(value: y);
		}
	}

	## Marks [threadIndex] as active (`1`) or idle (`0`).
	##
	## @param threadIndex: Zero-based worker thread index.
	## @param active: `true` while the worker is executing, `false` when finished.
	Function is setWorkerActive(Int is threadIndex, Boolean is active){
		if { threadIndex >= 0 && threadIndex < workerActives:length() } then {
			workerActives:get(index: threadIndex):set(value: if({ active }, { 1 }, { 0 }));
		}
	}

	## Returns the total sample count recorded across all workers.
	##
	## @return: Atomic sample count.
	Function of Int is samples(){ totalSamples:get() }

	## Returns the total unit-circle hit count recorded across all workers.
	##
	## @return: Atomic hit count.
	Function of Int is hits(){ totalHits:get() }

	## Returns the last recorded normalized X coordinate for [threadIndex].
	##
	## @param threadIndex: Zero-based worker thread index.
	## @return: Normalized X coordinate in `[0, 1000)`.
	Function of Int is workerX(Int is threadIndex){
		if { threadIndex >= 0 && threadIndex < workerXs:length() } then {
			return workerXs:get(index: threadIndex):get();
		}
		return CleoPiConstants:IDLE_COORD;
	}

	## Returns the last recorded normalized Y coordinate for [threadIndex].
	##
	## @param threadIndex: Zero-based worker thread index.
	## @return: Normalized Y coordinate in `[0, 1000)`.
	Function of Int is workerY(Int is threadIndex){
		if { threadIndex >= 0 && threadIndex < workerYs:length() } then {
			return workerYs:get(index: threadIndex):get();
		}
		return CleoPiConstants:IDLE_COORD;
	}

	## Returns `true` when [threadIndex] is currently marked active.
	##
	## @param threadIndex: Zero-based worker thread index.
	## @return: Worker active flag.
	Function of Boolean is isWorkerActive(Int is threadIndex){
		if { threadIndex >= 0 && threadIndex < workerActives:length() } then {
			return workerActives:get(index: threadIndex):get() != 0;
		}
		return false;
	}
}
