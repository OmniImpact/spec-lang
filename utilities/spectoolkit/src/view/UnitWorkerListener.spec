#! Package spectoolkit:view
#! [SpecUnitBatchListener] adapter bridging background [SpecUnitBatchRunner]
#! callbacks onto [BrowserWorkers]' progress queue and UI redraw trigger.

Class of SpecUnitBatchListener is UnitWorkerListener{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'suit', SuitApp],
		['base', 'tooling', 'unit', [SpecUnitBatchListener, SpecUnitSuiteOutcome]],
		['spectoolkit', 'model', [UnitProgressEvent, UnitProgressKind]]
	];

	>>UnitProgressEvent<< is progressChannel: ();
	SuitApp is app: ();
	local |Boolean| is cancelFlag: false;

	## Returns `true` when cancellation has been requested.
	replace Function of Boolean is isCancelled(){
		return cancelFlag:get();
	}

	## Marks the active run as cancelled.
	Function is requestCancel(){
		cancelFlag:set(value: true);
	}

	## Resets cancellation state before starting a run.
	Function is resetCancel(){
		cancelFlag:set(value: false);
	}

	## Forwards suite-compiling notification to the UI progress queue.
	replace Function is onCompiling(Int is idx){
		progressChannel:push(item: UnitProgressEvent(kind: UnitProgressKind:COMPILING, suiteIdx: idx));
		app:requestUiRedraw();
	}

	## Forwards suite-running notification to the UI progress queue.
	replace Function is onRunning(Int is idx, Int is expectedTests){
		progressChannel:push(item: UnitProgressEvent(kind: UnitProgressKind:RUNNING, suiteIdx: idx, done: 0, total: expectedTests, passed: 0, failed: 0));
		app:requestUiRedraw();
	}

	## Forwards suite-completed notification to the UI progress queue.
	replace Function is onCompleted(Int is idx, Int is expectedTests, SpecUnitSuiteOutcome is outcome){
		progressChannel:push(item: UnitProgressEvent(
			kind: UnitProgressKind:COMPLETED,
			suiteIdx: idx,
			done: outcome:testsPassed + outcome:testsFailed,
			total: expectedTests,
			passed: outcome:testsPassed,
			failed: outcome:testsFailed,
			outcome: outcome
		));
		app:requestUiRedraw();
	}
}
