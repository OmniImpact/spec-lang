#! Package spectoolkit:view
#! [SpecUnitBatchListener] adapter bridging background [SpecUnitBatchRunner]
#! callbacks onto [BrowserWorkers]' progress channel and UI redraw trigger.

Class of SpecUnitBatchListener is UnitWorkerListener{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', SpinLock],
		['base', 'sys', 'thread', [Channel, ReadOnly]],
		['base', 'suit', SuitApp],
		['base', 'tooling', 'unit', [SpecUnitBatchListener, SpecUnitSuiteOutcome]],
		['spectoolkit', 'model', [UnitProgressEvent, UnitProgressKind]]
	];

	Channel of UnitProgressEvent is progressChannel: Channel:bounded(capacity: 1);
	ReadOnly of SuitApp is roApp: ReadOnly(value: SuitApp());
	SpinLock is cancelLock: SpinLock();
	Boolean is cancelFlag: false;

	## Returns `true` when cancellation has been requested.
	replace Function of Boolean is isCancelled(){
		cancelLock:lock();
		local Boolean is c: cancelFlag;
		cancelLock:unlock();
		return c;
	}

	## Marks the active run as cancelled.
	Function is requestCancel(){
		cancelLock:lock();
		cancelFlag: true;
		cancelLock:unlock();
	}

	## Resets cancellation state before starting a run.
	Function is resetCancel(){
		cancelLock:lock();
		cancelFlag: false;
		cancelLock:unlock();
	}

	## Forwards suite-compiling notification to the UI progress channel.
	replace Function is onCompiling(Int is idx){
		progressChannel:send(item: UnitProgressEvent(kind: UnitProgressKind:COMPILING, suiteIdx: idx));
		roApp:get():requestUiRedraw();
	}

	## Forwards suite-running notification to the UI progress channel.
	replace Function is onRunning(Int is idx, Int is expectedTests){
		progressChannel:send(item: UnitProgressEvent(kind: UnitProgressKind:RUNNING, suiteIdx: idx, done: 0, total: expectedTests, passed: 0, failed: 0));
		roApp:get():requestUiRedraw();
	}

	## Forwards suite-completed notification to the UI progress channel.
	replace Function is onCompleted(Int is idx, Int is expectedTests, SpecUnitSuiteOutcome is outcome){
		progressChannel:send(item: UnitProgressEvent(
			kind: UnitProgressKind:COMPLETED,
			suiteIdx: idx,
			done: outcome:testsPassed + outcome:testsFailed,
			total: expectedTests,
			passed: outcome:testsPassed,
			failed: outcome:testsFailed,
			outcome: outcome
		));
		roApp:get():requestUiRedraw();
	}
}
