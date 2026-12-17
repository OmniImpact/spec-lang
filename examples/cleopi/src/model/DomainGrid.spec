#! Package cleopi:model
#! Pure unit-circle grid model with live worker position markers.

## Builds rows of [DomainCell] for the `[-1, 1] x [-1, 1]` unit-circle domain.
Class is DomainGrid{
	replace [String] is namespace: ['cleopi', 'model'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['cleopi', 'model', [DomainCell, PiStats, PiTelemetry]]
	];

	held Int is DEFAULT_GRID_WIDTH: 44;
	held Int is DEFAULT_GRID_HEIGHT: 20;
	held Int is COLOR_GRID_CIRCLE: 24;

	Int is width: DomainGrid:DEFAULT_GRID_WIDTH;
	Int is height: DomainGrid:DEFAULT_GRID_HEIGHT;
	local PiStats is stats: ();

	## Returns the thread index occupying `(col, row)`, or `-1` if none.
	##
	## @param col: Zero-based grid column.
	## @param row: Zero-based grid row.
	## @param threads: Total number of worker threads to check.
	## @param telemetry: Live shared-slot telemetry source.
	## @return: Occupying worker thread index, or `-1` if unoccupied.
	Function of Int is markerAt(Int is col, Int is row, Int is threads, PiTelemetry is telemetry){
		local Int is i: 0;
		while { i < threads } {
			local Int is gx: (telemetry:workerX(threadIndex: i) * width) / 1000;
			local Int is gy: (telemetry:workerY(threadIndex: i) * height) / 1000;
			if { gx == col && gy == row } then { return i; }
			i++;
		}
		return -1;
	}

	## Builds a single [row] of [DomainCell] values with live worker markers from [telemetry].
	##
	## @param row: Zero-based grid row to build.
	## @param threads: Total number of worker threads.
	## @param telemetry: Live telemetry source.
	## @return: Array of [DomainCell] values for [row].
	Function of Array of DomainCell is rowCells(Int is row, Int is threads, PiTelemetry is telemetry){
		local Array of DomainCell is cells: Array();
		times width { (Int is col)
			local Float is cx: ((toFloat(value: col) + 0.5) / toFloat(value: width)) * 2.0 - 1.0;
			local Float is cy: ((toFloat(value: row) + 0.5) / toFloat(value: height)) * 2.0 - 1.0;
			local Float is dist: sqrt(value: cx * cx + cy * cy);
			local Int is marker: markerAt(col: col, row: row, threads: threads, telemetry: telemetry);
			match [
				{ marker >= 0 }: { cells:add(item: DomainCell(glyph: '●', colorCode: stats:threadColor(index: marker))); },
				{ dist <= 1.0 }: { cells:add(item: DomainCell(glyph: '·', colorCode: DomainGrid:COLOR_GRID_CIRCLE)); },
				else:            { cells:add(item: DomainCell(glyph: ' ', colorCode: -1)); }
			]
		}
		return cells;
	}
}
