#! Package specinstaller:model
#! View-ready row model representing a single installation step on the Progress and Results screens.

## Declarative row payload rendered by [ProgressView] and [ResultsView].
Class is StepRow{
	replace [String] is namespace: ['specinstaller', 'model'];

	String is id: '';
	String is marker: '·';
	String is label: '';
	String is detail: '';
	Boolean is pending: true;
	Boolean is active: false;
	Boolean is done: false;
	Boolean is failed: false;
	Boolean is finished: false;
	Boolean is hasDetail: false;
}
