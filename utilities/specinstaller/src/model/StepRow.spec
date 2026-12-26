#! Package specinstaller:model
#! Reactive view-ready row model representing a single installation step on the Progress screen.

## Holds per-row emitters so step transitions update in place without rebuilding the [ListColumn].
Class is StepRow{
	replace [String] is namespace: ['specinstaller', 'model'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	String is id: '';
	Boolean is finished: false;
	TextEmitter is iconSvg: (initial: '');
	TextEmitter is label: (initial: '');
	TextEmitter is detail: (initial: '');
	BoolEmitter is pending: (initial: true);
	BoolEmitter is active: (initial: false);
	BoolEmitter is hasDetail: (initial: false);

	## Updates this row's reactive state in place without tearing down its view widgets.
	Function is update(
		String is nextIconSvg,
		String is nextLabel,
		String is nextDetail,
		Boolean is nextPending,
		Boolean is nextActive,
		Boolean is nextFinished
	){
		finished: nextFinished;
		iconSvg:emit(value: nextIconSvg);
		label:emit(value: nextLabel);
		detail:emit(value: nextDetail);
		pending:emit(value: nextPending);
		active:emit(value: nextActive);
		hasDetail:emit(value: nextDetail != '');
	}
}
