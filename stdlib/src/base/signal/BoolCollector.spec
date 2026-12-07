#! Package base:signal
#! Boolean-specialized [Collector] convenience subclass.

Class of Collector is BoolCollector{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [];

	Function is cb;

	## Initializes a new [BoolCollector] instance with [onEmit].
	replace Function is init(Function is onEmit){
		active: true;
		cb: onEmit;
	}

	## Handles the signal callback with [value].
	replace Function is onSignal(Any is value){
		if { active } then {
			local Function is f: cb;
			local Boolean is bv: (value as String) == 'true';
			f(bv);
		}
	}
}
