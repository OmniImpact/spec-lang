#! Package base:signal
#! Generic enum-specialized [Collector] convenience subclass.

Class of Collector is EnumCollector of T{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [
		['base', 'signal', Collector]
	];

	Function is cb;

	## Initializes a new [EnumCollector] instance with [onEmit].
	replace Function is init(Function is onEmit){
		:active: true;
		:cb: onEmit;
	}

	## Handles the signal callback with [value].
	replace Function is onSignal(Any is value){
		if({ active }, {
			local Function is f: cb;
			f(value as T);
		});
	}
}
