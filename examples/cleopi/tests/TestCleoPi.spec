#! specunit: suite

Class of SpecUnitTest is TestCleoPi{
	replace [String] is namespace: ['cleopi', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['cleopi', 'coordinator', CleoPiCoordinator],
		['cleopi', 'model', [DomainGrid, PiStats]],
		['cleopi', 'view', CleoDashboard]
	];

	replace [Str] is testGroup: ['examples', 'cleopi'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testEstimatePiAndFormat(){
		local PiStats is st: ();
		local Float is pi: st:estimatePi(hits: 785, samples: 1000);
		Assert:areEqualString('3.140', st:piText(value: pi));
		Assert:areEqualString('0.000', st:piText(value: st:estimatePi(hits: 0, samples: 0)));
	}

	Function is testCoordinatorTelemetryAndDomainGrid(){
		local CleoPiCoordinator is coord: (threads: 2, points: 1000, gridWidth: 10, gridHeight: 10);
		local CleoDashboard is _dashboard: (coord: coord);
		Assert:isFalse(coord:telemetry:isWorkerActive(threadIndex: 0));

		coord:telemetry:setWorkerActive(threadIndex: 0, active: true);
		coord:telemetry:setWorkerPos(threadIndex: 0, x: 500, y: 500);
		coord:syncSnapshot(samples: 250, hits: 196, timestampMs: coord:startedAtMs + 500);

		Assert:isTrue(coord:telemetry:isWorkerActive(threadIndex: 0));
		Assert:areEqualString('■ □', coord:workerBarText());
		Assert:areEqualString('1/2 active', coord:workerCountText());
		Assert:areEqualString('Samples: 250 · Hits: 196', coord:samplesText());
		Assert:areEqualString('250/1000 points', coord:progressText());
		Assert:areClose(0.25, coord:progressFraction(), 0.001);
		Assert:areEqualInt(10, coord:domainRows():length());

		local DomainGrid is grid: (width: 10, height: 10);
		Assert:areEqualInt(0, grid:markerAt(col: 5, row: 5, threads: 2, telemetry: coord:telemetry));
		Assert:isTrue(grid:renderRow(row: 5, threads: 2, telemetry: coord:telemetry):length() > 0);
	}
}
