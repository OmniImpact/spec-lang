#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [AboutDialogView].

Interface is IAboutCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Reactive visibility emitter for the About dialog.
	Function of BoolEmitter is isOpen();

	## Reactive formatted process CPU/memory statistics text.
	Function of TextEmitter is processStatsText();

	## Samples process CPU/memory stats every 250 ms.
	Function is stepStats(Int is nowMs);

	## Refreshes process stats and opens the About dialog.
	Function is requestOpen();

	## Closes the About dialog.
	Function is requestClose();
}
