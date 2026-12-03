#! Package base:signal
#! Base reactive signal subscriber receiving values emitted by an [Emitter].

Class is Collector{
	replace [String] is namespace: ['base', 'signal'];

	Boolean is active: true;

	## Initializes a new [Collector] instance.
	replace Function is init(){
		:active: true;
	}

	## Delivers an emitted [value] to this collector if still active.
	Function is onSignal(Any is value){
	}

	## Deactivates this collector so future signals are ignored.
	Function is dispose(){
		active: false;
	}
}
