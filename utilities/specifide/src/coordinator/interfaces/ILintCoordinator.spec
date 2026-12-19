#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface driving the dockable `Lint` runner tool tab.

## Feature coordinator interface for background `speclint` analysis and clickable issue navigation.
Interface is ILintCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'model', [LintFilterMode, LintFixPreview]]
	];

	## Emits `true` while a lint scan is running.
	Function of BoolEmitter is running();

	## Emits the summary status line for the active/last lint scan.
	Function of TextEmitter is statusText();

	## Emits table rows (`['Severity', 'Rule', 'Location', 'Message']`).
	Function of ListEmitter of Array of String is issueRows();

	## Emits distinct rule labels discovered in the latest lint report.
	Function of ListEmitter of String is ruleOptions();

	## Emits distinct relative file labels discovered in the latest lint report.
	Function of ListEmitter of String is fileOptions();

	## Emits `true` when the selected issue has an applicable auto-fix preview.
	Function of BoolEmitter is hasFixPreview();

	## Increments whenever the active [LintFixPreview] snapshot updates.
	Function of IntEmitter is fixPreviewRevision();

	## Returns the active [LintFixPreview] snapshot.
	Function of LintFixPreview is currentFixPreview();

	## Emits active severity filter selection states.
	Function of BoolEmitter is filterAllSelected();
	Function of BoolEmitter is filterWarnSelected();
	Function of BoolEmitter is filterNoticeSelected();
	Function of BoolEmitter is filterErrorSelected();

	## Runs `LintRunner` on the active project directory on a background worker thread.
	Function is runLint();

	## Clears all lint results and any active fix preview.
	Function is clearResults();

	## Selects severity filter [mode].
	Function is setFilterMode(LintFilterMode is mode);

	## Updates the rule multi-select filter mask (parallel to [ruleOptions]).
	Function is setRuleFilterMask(Array of Boolean is mask);

	## Updates the file multi-select filter mask (parallel to [fileOptions]).
	Function is setFileFilterMask(Array of Boolean is mask);

	## Selects issue row [index] and computes an auto-fix preview if available.
	Function is selectIssueAt(Int is index);

	## Applies the currently previewed fix to disk, re-lints that file, and refreshes rows.
	Function is applySelectedFix();

	## Dismisses the active auto-fix preview without modifying files.
	Function is dismissFixPreview();

	## Opens the source file for issue row [index] in the editor.
	Function is openIssueAt(Int is index);
}
