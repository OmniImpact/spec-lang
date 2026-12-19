#! Package base:tooling:unit
#! Callback interface for observing parallel [SpecUnitBatchRunner] execution
#! from CLI or GUI front-ends without coupling the runner to any UI toolkit.

Class is SpecUnitBatchListener{
	replace [String] is namespace: ['base', 'tooling', 'unit'];

	merge [[String]] is using: [
		['base', 'tooling', 'unit', SpecUnitSuiteOutcome]
	];

	## Returns `true` when the caller has requested cancellation of the active batch.
	Function of Boolean is isCancelled(){
		return false;
	}

	## Invoked when suite [idx] begins compiling.
	Function is onCompiling(Int is idx){
	}

	## Invoked during compilation when suite [idx] reports progress [fraction] (`0.0..1.0`) and [label].
	Function is onCompileProgress(Int is idx, Float is fraction, String is label){
	}

	## Invoked when compiled suite [idx] (with [expectedTests] tests) begins executing.
	Function is onRunning(Int is idx, Int is expectedTests){
	}

	## Invoked when suite [idx] completes with [outcome].
	Function is onCompleted(Int is idx, Int is expectedTests, SpecUnitSuiteOutcome is outcome){
	}
}
