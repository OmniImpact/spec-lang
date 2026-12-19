#! Package specifide:util
#! [SpecUnitBatchListener] forwarding background test suite events into a [SpinLock]-guarded queue.

## Thread-safe listener pushing [SpecUnitSuiteOutcome] and compile-progress events for [TestCoordinator].
Class of SpecUnitBatchListener is TestProgressListener{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', SpinLock],
		['base', 'tooling', 'unit', [SpecUnitBatchListener, SpecUnitSuiteOutcome]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, NoOpIdeHost]]
	];

	local IIdeHost is host: NoOpIdeHost();
	local SpinLock is lock: ();
	local Boolean is cancelled: false;
	local Array of Int is evKinds: Array();
	local Array of Int is evIdxs: Array();
	local Array of Float is evFractions: Array();
	local Array of SpecUnitSuiteOutcome is evOutcomes: Array();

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

	## Clears cancellation and queued events before starting a run.
	Function is reset(){
		lock:lock();
		cancelled: false;
		evKinds: Array();
		evIdxs: Array();
		evFractions: Array();
		evOutcomes: Array();
		lock:unlock();
	}

	replace Function of Boolean is isCancelled(){
		lock:lock();
		local Boolean is c: cancelled;
		lock:unlock();
		return c;
	}

	local Function is pushEvent(Int is kind, Int is idx, Float is frac, SpecUnitSuiteOutcome is outcome){
		lock:lock();
		evKinds:add(item: kind);
		evIdxs:add(item: idx);
		evFractions:add(item: frac);
		evOutcomes:add(item: outcome);
		lock:unlock();
		host:requestUiRedraw();
	}

	replace Function is onCompiling(Int is idx){
		pushEvent(kind: 1, idx: idx, frac: 0.0, outcome: SpecUnitSuiteOutcome());
	}

	replace Function is onCompileProgress(Int is idx, Float is fraction, String is label){
		pushEvent(kind: 5, idx: idx, frac: fraction, outcome: SpecUnitSuiteOutcome());
	}

	replace Function is onRunning(Int is idx, Int is _expectedTests){
		pushEvent(kind: 2, idx: idx, frac: 1.0, outcome: SpecUnitSuiteOutcome());
	}

	replace Function is onCompleted(Int is idx, Int is _expectedTests, SpecUnitSuiteOutcome is outcome){
		pushEvent(kind: 3, idx: idx, frac: 1.0, outcome: outcome);
	}

	## Signals that the batch runner has finished.
	Function is markFinished(){
		pushEvent(kind: 4, idx: -1, frac: 1.0, outcome: SpecUnitSuiteOutcome());
	}

	## Atomically drains queued event kinds (`1=compiling, 2=running, 3=done, 4=finished, 5=progress`).
	Function of Array of Int is drainKinds(){
		local Array of Int is out: Array();
		lock:lock();
		times evKinds:length() { (Int is i) out:add(item: evKinds:get(index: i)); }
		evKinds:clear();
		lock:unlock();
		return out;
	}

	## Atomically drains queued suite indices paired with [drainKinds].
	Function of Array of Int is drainIndices(){
		local Array of Int is out: Array();
		lock:lock();
		times evIdxs:length() { (Int is i) out:add(item: evIdxs:get(index: i)); }
		evIdxs:clear();
		lock:unlock();
		return out;
	}

	## Atomically drains queued compile progress fractions paired with [drainKinds].
	Function of Array of Float is drainFractions(){
		local Array of Float is out: Array();
		lock:lock();
		times evFractions:length() { (Int is i) out:add(item: evFractions:get(index: i)); }
		evFractions:clear();
		lock:unlock();
		return out;
	}

	## Atomically drains queued suite outcomes paired with [drainKinds].
	Function of Array of SpecUnitSuiteOutcome is drainOutcomes(){
		local Array of SpecUnitSuiteOutcome is out: Array();
		lock:lock();
		times evOutcomes:length() { (Int is i) out:add(item: evOutcomes:get(index: i)); }
		evOutcomes:clear();
		lock:unlock();
		return out;
	}
}
