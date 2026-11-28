#! Package base:signal
#! String-specialized [Collector] convenience subclass.

Class of Collector is TextCollector{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [];

	Function is cb;

	replace Function is init(Function is onEmit){
		:active: true;
		:cb: onEmit;
	}

	replace Function is onSignal(Any is value){
		if({ active }, {
			local Function is f: cb;
			f(value as String);
		});
	}
}
