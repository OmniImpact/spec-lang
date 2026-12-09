#! Package cleopi:coordinator
#! CIMV Coordinator managing parallel Monte Carlo Pi state, formatting, and worker execution.

## Owns benchmark configuration, [PiTelemetry], [DomainGrid], formatted presentation getters, and [Parallel] orchestration.
Class of ICleoPiCoordinator is CleoPiCoordinator{
	replace [String] is namespace: ['cleopi', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'sys', [Parallel, as Process()]],
		['base', 'sys', 'thread', ThreadScope],
		['cleopi', 'coordinator', 'interfaces', ICleoPiCoordinator],
		['cleopi', 'model', [DomainGrid, PiStats, PiTelemetry]],
		['cleopi', 'util', CleoPiConstants]
	];

	Int is threads: CleoPiConstants:DEFAULT_THREADS;
	Int is points: CleoPiConstants:DEFAULT_POINTS;
	Int is refreshMs: CleoPiConstants:DEFAULT_REFRESH_MS;
	Int is gridWidth: CleoPiConstants:DEFAULT_GRID_WIDTH;
	Int is gridHeight: CleoPiConstants:DEFAULT_GRID_HEIGHT;

	PiTelemetry is telemetry: ();
	local PiStats is stats: ();
	local DomainGrid is grid: ();

	Int is startedAtMs: 0;
	Int is curSamples: 0;
	Int is curHits: 0;
	Int is nowMs: 0;

	Function() is onStateChanged: local Function(){};

	## Initializes the coordinator, clamping [threads] to `[MIN_THREADS, MAX_THREADS]` and resetting telemetry.
	##
	## @param threads: Requested worker thread count.
	## @param points: Total Monte Carlo sample points to evaluate.
	## @param refreshMs: Minimum dashboard refresh interval in milliseconds.
	## @param gridWidth: Unit-circle ASCII grid width in columns.
	## @param gridHeight: Unit-circle ASCII grid height in rows.
	replace Function is init(
		Int is threads: CleoPiConstants:DEFAULT_THREADS,
		Int is points: CleoPiConstants:DEFAULT_POINTS,
		Int is refreshMs: CleoPiConstants:DEFAULT_REFRESH_MS,
		Int is gridWidth: CleoPiConstants:DEFAULT_GRID_WIDTH,
		Int is gridHeight: CleoPiConstants:DEFAULT_GRID_HEIGHT
	){
		local Int is t: threads;
		if { t < CleoPiConstants:MIN_THREADS } then { t: CleoPiConstants:MIN_THREADS; }
		if { t > CleoPiConstants:MAX_THREADS } then { t: CleoPiConstants:MAX_THREADS; }
		:threads: t;
		:points: points;
		:refreshMs: refreshMs;
		:gridWidth: gridWidth;
		:gridHeight: gridHeight;
		grid: DomainGrid(width: gridWidth, height: gridHeight);
		telemetry:reset(threads: t);
	}

	## Registers the view refresh callback invoked when a snapshot updates.
	##
	## @param handler: Zero-argument callback invoked from [syncSnapshot].
	replace Function is bindOnStateChanged(Function() is handler){
		onStateChanged: handler;
	}

	## Returns the formatted title for the unit-circle domain section.
	##
	## @return: Domain section header string.
	replace Function of String is domainTitle(){ " Unit Circle Domain ({{threads}} threads · {{points}} pts) " }

	## Returns the formatted title for the workers section.
	##
	## @return: Workers section header string.
	replace Function of String is workersTitle(){ " Workers ({{threads}} threads) " }

	## Renders all rows of the unit-circle domain with live worker markers.
	##
	## @return: Array of ANSI-colored domain grid rows.
	replace Function of Array of String is domainRows(){
		local Array of String is rows: Array();
		times gridHeight { (Int is r)
			rows:add(item: grid:renderRow(row: r, threads: threads, telemetry: telemetry));
		}
		return rows;
	}

	## Returns a visual bar of active (`■`) and idle (`□`) worker indicators.
	##
	## @return: Space-separated worker status glyphs.
	replace Function of String is workerBarText(){
		local String is boxes: '';
		times threads { (Int is wi)
			if { wi > 0 } then { boxes: "{{boxes}} "; }
			if { telemetry:isWorkerActive(threadIndex: wi) } then {
				boxes: "{{boxes}}■";
			} else {
				boxes: "{{boxes}}□";
			}
		}
		return boxes;
	}

	## Returns the active-worker count summary (`<active>/<total> active`).
	##
	## @return: Active worker count string.
	replace Function of String is workerCountText(){
		local Int is activeCount: 0;
		times threads { (Int is wi)
			if { telemetry:isWorkerActive(threadIndex: wi) } then {
				activeCount++;
			}
		}
		return "{{activeCount}}/{{threads}} active";
	}

	## Returns the formatted current Pi estimate (`Pi ≈ X.XXX`).
	##
	## @return: Formatted Pi estimate string.
	replace Function of String is piEstimateText(){
		local Float is pi: stats:estimatePi(hits: curHits, samples: curSamples);
		return "Pi ≈ {{stats:piText(value: pi)}}";
	}

	## Returns the formatted absolute error against `PI_EXACT` (`error X.XXX`).
	##
	## @return: Formatted error string.
	replace Function of String is piErrorText(){
		local Float is pi: stats:estimatePi(hits: curHits, samples: curSamples);
		local Float is err: abs(value: pi - CleoPiConstants:PI_EXACT);
		return "error {{stats:piText(value: err)}}";
	}

	## Returns the sample and hit counters summary.
	##
	## @return: Formatted samples and hits string.
	replace Function of String is samplesText(){ "Samples: {{curSamples}} · Hits: {{curHits}}" }

	## Returns elapsed time and throughput (`<ms> ms · <rate> pts/sec`).
	##
	## @return: Formatted throughput string.
	replace Function of String is throughputText(){
		local Int is elapsed: nowMs - startedAtMs;
		local Int is perSec: if({ elapsed > 0 }, { (curSamples * 1000) / elapsed }, { 0 });
		return "{{elapsed}} ms · {{perSec}} pts/sec";
	}

	## Returns the progress counter label (`<done>/<total> points`).
	##
	## @return: Formatted progress label.
	replace Function of String is progressText(){ "{{curSamples}}/{{points}} points" }

	## Returns normalized completion progress in `[0.0, 1.0]`.
	##
	## @return: Completion fraction clamped to `1.0`.
	replace Function of Float is progressFraction(){
		if { points <= 0 } then { return 1.0; }
		local Float is pct: toFloat(value: curSamples) / toFloat(value: points);
		if { pct > 1.0 } then { return 1.0; }
		return pct;
	}

	## Updates the snapshot and notifies [onStateChanged].
	##
	## @param samples: Total completed samples.
	## @param hits: Total unit-circle hits.
	## @param timestampMs: Current monotonic timestamp in milliseconds.
	Function is syncSnapshot(Int is samples, Int is hits, Int is timestampMs){
		curSamples: samples;
		curHits: hits;
		nowMs: timestampMs;
		onStateChanged();
	}

	## Runs the parallel Monte Carlo benchmark, invoking [onStart] and [onFinish] on the [ThreadScope].
	##
	## @param onStart: Callback invoked with the open [ThreadScope] before workers start.
	## @param onFinish: Callback invoked after all workers complete and the final snapshot syncs.
	Function is run(Function(ThreadScope) is onStart, Function() is onFinish){
		telemetry:reset(threads: threads);
		startedAtMs: clockMs();
		curSamples: 0;
		curHits: 0;
		nowMs: startedAtMs;

		local Function of Int(Int, Int) is sampler: local Function of Int(Int is threadIndex, Int is count){
			telemetry:setWorkerActive(threadIndex: threadIndex, active: true);
			local Int is hits: 0;
			local Int is done: 0;
			local Int is batch: count / 100 + 1;
			local Float is lastXf: 0.5;
			local Float is lastYf: 0.5;
			local Int is lastHits: 0;
			local Int is lastDraw: clockMs();

			while { done < count } {
				local Int is b: 0;
				while { b < batch && done < count } {
					local Float is x: fastRandom();
					local Float is y: fastRandom();
					if { (x * x + y * y) <= 1.0 } then {
						hits++;
					}
					lastXf: x;
					lastYf: y;
					done++;
					b++;
				}
				telemetry:recordBatch(batchSamples: b, batchHits: hits - lastHits);
				lastHits: hits;
				telemetry:setWorkerPos(threadIndex: threadIndex, x: toInt(value: lastXf * 1000.0), y: toInt(value: lastYf * 1000.0));

				if { threadIndex == 0 } then {
					local Int is now: clockMs();
					if { now - lastDraw >= refreshMs } then {
						syncSnapshot(samples: telemetry:samples(), hits: telemetry:hits(), timestampMs: now);
						lastDraw: now;
					}
				}
			}
			telemetry:setWorkerActive(threadIndex: threadIndex, active: false);
			return hits;
		};

		local Parallel is par: ();
		local Int is totalHits: 0;
		ThreadScope:open(
			body: local Function(ThreadScope is scope){
				onStart(scope);
				totalHits: par:run(scope: scope, threads: threads, iterations: points, worker: sampler);
				syncSnapshot(samples: points, hits: totalHits, timestampMs: clockMs());
				onFinish();
			},
			onError: local Function of Boolean(SpecError is _err){ false }
		);
	}
}
