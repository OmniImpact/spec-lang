#! Package base:signal
#! String-specialized [Collector] convenience subclass.

Class of Collector is TextCollector{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [];

	Function is cb;

	## Initializes a new [TextCollector] instance with [onEmit].
	replace Function is init(Function is onEmit){
		:active: true;
		:cb: onEmit;
	}

	## Handles the signal callback with [value].
	replace Function is onSignal(Any is value){
		if({ active }, {
			local Function is f: cb;
			f(value as String);
		});
	}
}
