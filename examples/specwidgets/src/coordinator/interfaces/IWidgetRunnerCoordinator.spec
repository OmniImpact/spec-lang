#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the Run-mode borderless, backgroundless widget window.

## Capability contract for the Run-mode transparent widget preview window.
Interface is IWidgetRunnerCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'signal', IntEmitter],
		['specwidgets', 'model', WidgetDoc]
	];

	## Increments whenever the document or controllable text changes.
	Function of IntEmitter is revision();

	## Current [WidgetDoc] to render.
	Function of WidgetDoc is currentDoc();

	## Current controllable text overrides keyed by `controlKey`.
	Function of Map of String is textOverrides();

	## Polls IPC state; returns `false` when the Run session has ended.
	Function of Boolean is pollActive();
}
