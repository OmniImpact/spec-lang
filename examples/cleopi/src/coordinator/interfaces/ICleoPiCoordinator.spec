#! Package cleopi:coordinator:interfaces
#! Interface contract driving [CleoDashboard] with live Monte Carlo Pi telemetry and formatted rows.

## Cohesive CIMV interface exposing benchmark display strings, progress, and refresh binding to [CleoDashboard].
Interface is ICleoPiCoordinator{
	replace [String] is namespace: ['cleopi', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Returns the formatted title for the unit-circle domain section.
	##
	## @return: Section header showing thread count and total sample points.
	Function of String is domainTitle();

	## Returns the formatted title for the worker activity section.
	##
	## @return: Section header showing thread count.
	Function of String is workersTitle();

	## Returns pre-rendered ANSI rows for the unit-circle domain and active worker markers.
	##
	## @return: Array of formatted terminal rows.
	Function of Array of String is domainRows();

	## Returns the visual worker activity bar (`■` active, `□` idle).
	##
	## @return: Space-separated worker status glyphs.
	Function of String is workerBarText();

	## Returns the active-worker count summary (`<active>/<total> active`).
	##
	## @return: Active worker count string.
	Function of String is workerCountText();

	## Returns the formatted current Pi estimate (`Pi ≈ X.XXX`).
	##
	## @return: Formatted Pi estimate string.
	Function of String is piEstimateText();

	## Returns the absolute error against `PI_EXACT` (`error X.XXX`).
	##
	## @return: Formatted error string.
	Function of String is piErrorText();

	## Returns the sample and hit counters summary.
	##
	## @return: Formatted samples/hits string.
	Function of String is samplesText();

	## Returns elapsed time and throughput (`<ms> ms · <rate> pts/sec`).
	##
	## @return: Formatted throughput string.
	Function of String is throughputText();

	## Returns the progress counter label (`<done>/<total> points`).
	##
	## @return: Formatted progress label.
	Function of String is progressText();

	## Returns normalized completion progress in `[0.0, 1.0]`.
	##
	## @return: Completion fraction clamped to `1.0`.
	Function of Float is progressFraction();

	## Registers the view refresh callback invoked whenever a snapshot updates.
	##
	## @param handler: Zero-argument callback triggered after [CleoPiCoordinator:syncSnapshot].
	Function is bindOnStateChanged(Function() is handler);
}
