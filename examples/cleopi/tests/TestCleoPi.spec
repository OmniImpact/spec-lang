#! specunit: suite
#! Comprehensive tests for [PiStats], [PiTelemetry], [DomainGrid], [CleoPiCoordinator], and [CleoDashboard].

Class of SpecUnitTest is TestCleoPi{
	replace [String] is namespace: ['cleopi', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope],
		['cleopi', 'coordinator', CleoPiCoordinator],
		['cleopi', 'model', [DomainCell, DomainGrid, PiStats, PiTelemetry]],
		['cleopi', 'util', [CleoPiConstants, DomainGridFormatter]],
		['cleopi', 'view', CleoDashboard]
	];

	replace [Str] is testGroup: ['examples', 'cleopi'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testPiStatsEdgeCases(){
		local PiStats is st: ();
		Assert:areClose(0.0, st:estimatePi(hits: 10, samples: 0), 0.0001);
		Assert:areClose(0.0, st:estimatePi(hits: 10, samples: -5), 0.0001);
		Assert:areClose(0.0, st:estimatePi(hits: 0, samples: 100), 0.0001);
		Assert:areClose(3.140, st:estimatePi(hits: 785, samples: 1000), 0.0001);
		Assert:areClose(4.0, st:estimatePi(hits: 100, samples: 100), 0.0001);

		# Padding across 1-digit, 2-digit, and 3-digit fractional thousandths
		Assert:areEqualString('0.000', st:piText(value: 0.0));
		Assert:areEqualString('3.005', st:piText(value: 3.005));
		Assert:areEqualString('3.050', st:piText(value: 3.050));
		Assert:areEqualString('3.142', st:piText(value: 3.14159));

		# Thread colors are valid 256-color indices
		times 8 { (Int is idx)
			local Int is color: st:threadColor(index: idx);
			Assert:isTrue(color >= 16 && color <= 255);
		}
	}

	Function is testTelemetryAndDomainGrid(){
		local PiTelemetry is tel: ();
		tel:reset(threads: 3);
		Assert:areEqualInt(0, tel:samples());
		Assert:areEqualInt(0, tel:hits());
		Assert:areEqualInt(CleoPiConstants:IDLE_COORD, tel:workerX(threadIndex: 0));
		Assert:areEqualInt(CleoPiConstants:IDLE_COORD, tel:workerY(threadIndex: 2));
		Assert:isFalse(tel:isWorkerActive(threadIndex: 1));

		tel:recordBatch(batchSamples: 100, batchHits: 78);
		tel:recordBatch(batchSamples: 50, batchHits: 40);
		Assert:areEqualInt(150, tel:samples());
		Assert:areEqualInt(118, tel:hits());

		tel:setWorkerActive(threadIndex: 1, active: true);
		tel:setWorkerPos(threadIndex: 1, x: 200, y: 800);
		Assert:isTrue(tel:isWorkerActive(threadIndex: 1));
		Assert:areEqualInt(200, tel:workerX(threadIndex: 1));
		Assert:areEqualInt(800, tel:workerY(threadIndex: 1));

		local DomainGrid is grid: (width: 10, height: 10);
		Assert:areEqualInt(1, grid:markerAt(col: 2, row: 8, threads: 3, telemetry: tel));
		Assert:areEqualInt(0, grid:markerAt(col: 5, row: 5, threads: 3, telemetry: tel));
		Assert:areEqualInt(-1, grid:markerAt(col: 0, row: 0, threads: 3, telemetry: tel));
		local Array of DomainCell is row8: grid:rowCells(row: 8, threads: 3, telemetry: tel);
		Assert:areEqualInt(10, row8:length());
		Assert:areEqualString('●', row8:get(index: 2):glyph);
		Assert:isTrue(row8:get(index: 2):colorCode >= 16);
		local DomainGridFormatter is fmt: ();
		Assert:isTrue(fmt:formatRow(cells: row8):contains(needle: '●'));
		Assert:isTrue(fmt:formatRow(cells: grid:rowCells(row: 0, threads: 3, telemetry: tel)):length() > 0);

		# Separate PiTelemetry instances maintain independent state
		local PiTelemetry is otherTel: ();
		otherTel:reset(threads: 2);
		Assert:areEqualInt(0, otherTel:samples());
		Assert:areEqualInt(150, tel:samples());
	}

	Function is testCoordinatorClampingAndFormatting(){
		local CleoPiCoordinator is low: (threads: 0, points: 0);
		Assert:areEqualInt(CleoPiConstants:MIN_THREADS, low:threads);
		Assert:areClose(1.0, low:progressFraction(), 0.0001);

		local CleoPiCoordinator is high: (threads: 99, points: 100);
		Assert:areEqualInt(CleoPiConstants:MAX_THREADS, high:threads);

		local CleoPiCoordinator is coord: (threads: 2, points: 1000, gridWidth: 10, gridHeight: 10);
		Assert:areEqualString(' Unit Circle Domain (2 threads · 1000 pts) ', coord:domainTitle());
		Assert:areEqualString(' Workers (2 threads) ', coord:workersTitle());
		Assert:areEqualString('□ □', coord:workerBarText());
		Assert:areEqualString('0/2 active', coord:workerCountText());
		Assert:areEqualString('0 ms · 0 pts/sec', coord:throughputText());

		coord:telemetry:setWorkerActive(threadIndex: 0, active: true);
		coord:telemetry:setWorkerPos(threadIndex: 0, x: 500, y: 500);
		coord:syncSnapshot(samples: 250, hits: 196, timestampMs: coord:startedAtMs + 500);

		Assert:areEqualString('■ □', coord:workerBarText());
		Assert:areEqualString('1/2 active', coord:workerCountText());
		Assert:areEqualString('Pi ≈ 3.136', coord:piEstimateText());
		Assert:isTrue(coord:piErrorText():startsWith(prefix: 'error '));
		Assert:areEqualString('Samples: 250 · Hits: 196', coord:samplesText());
		Assert:areEqualString('500 ms · 500 pts/sec', coord:throughputText());
		Assert:areEqualString('250/1000 points', coord:progressText());
		Assert:areClose(0.25, coord:progressFraction(), 0.001);
		Assert:areEqualInt(10, coord:domainRows():length());

		# Clamps > 1.0
		coord:syncSnapshot(samples: 1500, hits: 1100, timestampMs: coord:startedAtMs + 1000);
		Assert:areClose(1.0, coord:progressFraction(), 0.0001);
	}

	Function is testCoordinatorParallelRunAndDashboard(){
		local CleoPiCoordinator is coord: (threads: 2, points: 50000, refreshMs: 1, gridWidth: 10, gridHeight: 10);
		local CleoDashboard is dashboard: (coord: coord);

		local Array of Boolean is flags: Array([false, false]);
		local Int is ticks: 0;
		coord:run(
			onStart: local Function(ThreadScope is scope){ flags:set(index: 0, item: true); },
			onTick: local Function(){
				ticks++;
				dashboard:sync();
			},
			onFinish: local Function(){ flags:set(index: 1, item: true); }
		);

		Assert:isTrue(flags:get(index: 0, default: false));
		Assert:isTrue(flags:get(index: 1, default: false));
		Assert:isTrue(ticks >= 1);
		Assert:areEqualInt(50000, coord:curSamples);
		Assert:isTrue(coord:curHits > 30000 && coord:curHits < 45000);
		Assert:areEqualString('50000/50000 points', coord:progressText());
		Assert:areClose(1.0, coord:progressFraction(), 0.0001);
		Assert:areEqualString('0/2 active', coord:workerCountText());
	}
}
