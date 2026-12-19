#! Package specifide:coordinator:interfaces
#! Narrow coordinator contract consumed by the dockable `Build` [SuitView].

## Coordinator interface driving live build progress, telemetry, passes, diagnostics, and summary.
Interface is IBuildCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, StringListEmitter, TextEmitter]]
	];

	## Emits `true` while a headless build is actively running.
	Function of BoolEmitter is running();

	## Emits overall build status label (`Idle`, `Building...`, `Build Succeeded`, `Build Failed`, `Cancelled`).
	Function of TextEmitter is statusText();

	## Emits normalized build progress (`0.0..1.0`).
	Function of FloatEmitter is progress();

	## Emits the current stage label (e.g. `[4/6] optimizing IR`).
	Function of TextEmitter is stageLabel();

	## Emits the current active file, class, pass, or shard ticker text.
	Function of TextEmitter is activeItemText();

	## Emits live CPU / threads / memory telemetry text.
	Function of TextEmitter is metricsText();

	## Emits formatted optimizer pass timings and shard summary text.
	Function of TextEmitter is passesText();

	## Emits the final build summary statistics block.
	Function of TextEmitter is summaryText();

	## Emits clickable diagnostic labels for the Diagnostics selector.
	Function of StringListEmitter is diagnosticLabels();

	## Emits `true` when at least one diagnostic is present.
	Function of BoolEmitter is hasDiagnostics();

	## Emits bounded raw NDJSON / log stream text.
	Function of TextEmitter is rawLogText();

	## Emits `true` when the Raw Stream panel is expanded.
	Function of BoolEmitter is rawLogVisible();

	## Re-runs the most recent build plan.
	Function is triggerBuild();

	## Re-runs the most recent build plan with `--no-cache`.
	Function is triggerRebuild();

	## Cancels the currently running build.
	Function is cancelBuild();

	## Clears build output, diagnostics, and metrics.
	Function is clearBuild();

	## Toggles visibility of the raw NDJSON stream panel.
	Function is toggleRawLog();

	## Opens the diagnostic at [index] in the code editor.
	Function is openDiagnosticAt(Int is index);
}
