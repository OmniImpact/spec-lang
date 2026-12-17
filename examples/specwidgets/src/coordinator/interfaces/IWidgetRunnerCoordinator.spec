#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the Run-mode borderless, backgroundless widget window.

## Capability contract for the Run-mode transparent widget preview window.
Interface is IWidgetRunnerCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'signal', IntEmitter],
		['specwidgets', 'model', WidgetDoc]
	];

	## Increments whenever the document or controllable text changes.
	Function of IntEmitter is revision();

	## Current [WidgetDoc] to render.
	Function of WidgetDoc is currentDoc();

	## Current document width in points.
	Function of Int is docWidthPt();

	## Current document height in points.
	Function of Int is docHeightPt();

	## Computed shadow/border bleed margins `[left, top, right, bottom]` in points.
	Function of Array of Float is shadowMarginsPt();

	## Current controllable text overrides keyed by `controlKey`.
	Function of Map of String is textOverrides();

	## Polls IPC state; returns `false` when the Run session has ended.
	Function of Boolean is pollActive();
}
