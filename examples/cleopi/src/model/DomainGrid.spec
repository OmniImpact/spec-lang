#! Package cleopi:model
#! Unit-circle ASCII visualization with live colored worker position markers.

## Renders rows of the `[-1, 1] x [-1, 1]` unit-circle domain and overlays active worker markers.
Class is DomainGrid{
	replace [String] is namespace: ['cleopi', 'model'];

	merge [[String]] is using: [
		['base', 'sys', as Ansi()],
		['base', 'math', as Math()],
		['cleopi', 'model', [PiStats, PiTelemetry]],
		['cleopi', 'util', CleoPiConstants]
	];

	Int is width: CleoPiConstants:DEFAULT_GRID_WIDTH;
	Int is height: CleoPiConstants:DEFAULT_GRID_HEIGHT;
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

	## Renders a single [row] of the unit circle with live worker markers from [telemetry].
	##
	## @param row: Zero-based grid row to render.
	## @param threads: Total number of worker threads.
	## @param telemetry: Live shared-slot telemetry source.
	## @return: ANSI-colored ASCII row string.
	Function of String is renderRow(Int is row, Int is threads, PiTelemetry is telemetry){
		local String is buf: '';
		times width { (Int is col)
			local Float is cx: ((toFloat(value: col) + 0.5) / toFloat(value: width)) * 2.0 - 1.0;
			local Float is cy: ((toFloat(value: row) + 0.5) / toFloat(value: height)) * 2.0 - 1.0;
			local Float is dist: sqrt(value: cx * cx + cy * cy);
			local Int is marker: markerAt(col: col, row: row, threads: threads, telemetry: telemetry);
			match [
				{ marker >= 0 }: { buf: buf . color256(code: stats:threadColor(index: marker), text: '●'); },
				{ dist <= 1.0 }: { buf: buf . color256(code: CleoPiConstants:COLOR_GRID_CIRCLE, text: '·'); },
				else:            { buf: "{{buf}} "; }
			]
		}
		return buf;
	}
}
