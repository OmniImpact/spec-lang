#! Package base:signal
#! Int-specialized [Collector] convenience subclass.

Class of Collector is IntCollector{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [];

	Function is cb;

	## Initializes a new [IntCollector] instance with [onEmit].
	replace Function is init(Function is onEmit){
		:active: true;
		:cb: onEmit;
	}

	## Handles the signal callback with [value].
	replace Function is onSignal(Any is value){
		if({ active }, {
			local Function is f: cb;
			local Int is iv: (value as String):parseInt(default: 0);
			f(iv);
		});
	}
}
