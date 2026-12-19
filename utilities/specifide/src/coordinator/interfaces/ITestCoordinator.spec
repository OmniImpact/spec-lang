#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface driving the dockable `Tests` runner tool tab.

## Feature coordinator interface for discovering and running SpecUnit test suites asynchronously.
Interface is ITestCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'model', TestCaseDetail]
	];

	## Emits `true` while suites are compiling or running.
	Function of BoolEmitter is running();

	## Emits overall summary status text.
	Function of TextEmitter is statusText();

	## Emits overall completion progress in `[0.0, 1.0]`.
	Function of FloatEmitter is progress();

	## Emits suite table rows (`['Status', 'Suite', 'Passed', 'Failed', 'Time']`).
	Function of ListEmitter of Array of String is suiteRows();

	## Emits compile progress fractions (`0.0..1.0`) for each suite row.
	Function of ListEmitter of Float is compileProgress();

	## Emits `true` for rows currently compiling.
	Function of ListEmitter of Boolean is compilingFlags();

	## Emits individual test case rows (`['Status', 'Test', 'Details']`) for the selected suite.
	Function of ListEmitter of Array of String is selectedCaseRows();

	## Emits the class/suite doc summary for the selected suite.
	Function of TextEmitter is selectedSuiteDoc();

	## Increments whenever [selectedCaseDetails] updates.
	Function of IntEmitter is caseDetailsRevision();

	## Returns per-case [TestCaseDetail] entries (with extracted docstrings) for the selected suite.
	Function of Array of TestCaseDetail is selectedCaseDetails();

	## Emits detailed output/failure text for the selected suite (e.g. compile errors).
	Function of TextEmitter is selectedOutputText();

	## Emits `true` when [selectedOutputText] is non-empty.
	Function of BoolEmitter is hasSelectedOutput();

	## Discovers and runs all test suites in the active project.
	Function is runAll();

	## Requests cancellation of the active test run.
	Function is stopRun();

	## Clears test results and output.
	Function is clearResults();

	## Selects suite row [index] to display its detailed output.
	Function is selectSuiteAt(Int is index);

	## Opens the suite source file for row [index] in the editor.
	Function is openSuiteAt(Int is index);
}
