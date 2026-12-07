#! Package base:signal
#! Float-specialized [Collector] convenience subclass.

Class of Collector is FloatCollector{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [
		['base', 'sys', Box]
	];

	Function is cb;

	## Initializes a new [FloatCollector] instance with [onEmit].
	replace Function is init(Function is onEmit){
		active: true;
		cb: onEmit;
	}

	## Handles the signal callback with [value].
	replace Function is onSignal(Any is value){
		if { active } then {
			local Function is f: cb;
			local Box of Float is boxed: value as Box;
			local Float is fv: boxed:get();
			f(fv);
		}
	}
}
