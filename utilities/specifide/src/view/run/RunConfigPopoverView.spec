#! Package specifide:view:run
#! Declarative CIMV popover wrapping [RunConfigEditorView] anchored to the action-bar gear button.

## Builds the Run Configurations popover anchored to the action-bar gear button.
Class is RunConfigPopoverView{
	replace [String] is namespace: ['specifide', 'view', 'run'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'wardrobe', Popover],
		['specifide', 'coordinator', 'interfaces', IRunCoordinator],
		['specifide', 'view', 'run', RunConfigEditorView]
	];

	## Builds the reactive Run Configuration popover anchored to [anchor].
	held Function of Popover is build(IRunCoordinator is runCoord, Node is anchor){
		return Popover(
			anchor: anchor,
			open: runCoord:popoverOpen(),
			content: RunConfigEditorView:build(runCoord: runCoord),
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: true,
			resizable: true,
			maxWidthPt: 600.0,
			maxHeightPt: 500.0,
			onOpenChange: runCoord:setPopoverOpen
		);
	}
}
