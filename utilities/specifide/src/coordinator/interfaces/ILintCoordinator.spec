#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface driving the dockable `Lint` runner tool tab.

## Feature coordinator interface for background `speclint` analysis and clickable issue navigation.
Interface is ILintCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', Array]
	];

	## Emits `true` while a lint scan is running.
	Function of BoolEmitter is running();

	## Emits the summary status line for the active/last lint scan.
	Function of TextEmitter is statusText();

	## Emits table rows (`['Severity', 'Rule', 'Location', 'Message']`).
	Function of ListEmitter of Array of String is issueRows();

	## Emits active severity filter index (`0=All, 1=Warnings, 2=Notices, 3=Errors`).
	Function of BoolEmitter is filterAllSelected();
	Function of BoolEmitter is filterWarnSelected();
	Function of BoolEmitter is filterNoticeSelected();
	Function of BoolEmitter is filterErrorSelected();

	## Runs `LintRunner` on the active project directory on a background worker thread.
	Function is runLint();

	## Clears all lint results.
	Function is clearResults();

	## Selects severity filter [mode] (`0=All, 1=Warnings, 2=Notices, 3=Errors`).
	Function is setFilterMode(Int is mode);

	## Opens the source file for issue row [index] in the editor.
	Function is openIssueAt(Int is index);
}
