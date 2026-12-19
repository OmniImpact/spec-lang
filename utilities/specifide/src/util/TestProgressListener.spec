#! Package specifide:util
#! [SpecUnitBatchListener] forwarding background test suite events into an atomic [SpinLock]-guarded queue.

## Thread-safe listener pushing [TestProgressEvent] items for [TestCoordinator].
Class of SpecUnitBatchListener is TestProgressListener{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', SpinLock],
		['base', 'tooling', 'unit', [SpecUnitBatchListener, SpecUnitSuiteOutcome]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, NoOpIdeHost]],
		['specifide', 'model', [TestEventKind, TestProgressEvent]]
	];

	local IIdeHost is host: NoOpIdeHost();
	local SpinLock is lock: ();
	local Boolean is cancelled: false;
	local Int is activeGen: 0;
	local Array of TestProgressEvent is events: Array();

	## Initializes [TestProgressListener] with UI redraw [host].
	replace Function is init(IIdeHost is host: NoOpIdeHost()){
		:host: host;
	}

	## Marks the active run as cancelled.
	Function is requestCancel(){
		lock:lock();
		cancelled: true;
		lock:unlock();
	}

	## Clears cancellation, advances generation, and clears queued events before starting a run.
	Function of Int is reset(){
		lock:lock();
		cancelled: false;
		activeGen: activeGen + 1;
		events: Array();
		local Int is gen: activeGen;
		lock:unlock();
		return gen;
	}

	## Invalidates any in-flight run without starting a new one.
	Function is invalidate(){
		lock:lock();
		cancelled: true;
		activeGen: activeGen + 1;
		events: Array();
		lock:unlock();
	}

	replace Function of Boolean is isCancelled(){
		lock:lock();
		local Boolean is c: cancelled;
		lock:unlock();
		return c;
	}

	local Function is pushEvent(TestEventKind is kind, Int is idx, Float is frac, SpecUnitSuiteOutcome is outcome, Int is gen: -1){
		lock:lock();
		local Int is evGen: if({ gen >= 0 }, { gen }, { activeGen });
		events:add(item: TestProgressEvent(kind: kind, idx: idx, fraction: frac, runGen: evGen, outcome: outcome));
		lock:unlock();
		host:requestUiRedraw();
	}

	replace Function is onCompiling(Int is idx){
		pushEvent(kind: TestEventKind:COMPILING, idx: idx, frac: 0.0, outcome: SpecUnitSuiteOutcome());
	}

	replace Function is onCompileProgress(Int is idx, Float is fraction, String is label){
		pushEvent(kind: TestEventKind:COMPILE_PROGRESS, idx: idx, frac: fraction, outcome: SpecUnitSuiteOutcome());
	}

	replace Function is onRunning(Int is idx, Int is _expectedTests){
		pushEvent(kind: TestEventKind:RUNNING, idx: idx, frac: 1.0, outcome: SpecUnitSuiteOutcome());
	}

	replace Function is onCompleted(Int is idx, Int is _expectedTests, SpecUnitSuiteOutcome is outcome){
		pushEvent(kind: TestEventKind:COMPLETED, idx: idx, frac: 1.0, outcome: outcome);
	}

	## Signals that batch run [gen] has finished.
	Function is markFinished(Int is gen){
		pushEvent(kind: TestEventKind:FINISHED, idx: -1, frac: 1.0, outcome: SpecUnitSuiteOutcome(), gen: gen);
	}

	## Atomically drains all queued [TestProgressEvent] items under a single lock acquisition.
	Function of Array of TestProgressEvent is drainEvents(){
		local Array of TestProgressEvent is out: Array();
		lock:lock();
		times events:length() { (Int is i) out:add(item: events:get(index: i)); }
		events:clear();
		lock:unlock();
		return out;
	}
}
