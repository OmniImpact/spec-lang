#! Package specedit:coordinator:interfaces
#! Interface contract driving [AboutDialogView].

Interface is IAboutCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Dialog metadata and reactive emitters.
	Function of String is getTitle();
	Function of BoolEmitter is getOpen();
	Function of Float is getWidthPt();
	Function of Float is getHeightPt();
	Function of TextEmitter is getProcessStatsText();

	## Frame-tick stats sampling hook and open intent.
	Function is requestOpen();
	Function is stepStats(Int is nowMs);
}
