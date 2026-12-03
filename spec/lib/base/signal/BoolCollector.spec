#! Package base:signal
#! Boolean-specialized [Collector] convenience subclass.

Class of Collector is BoolCollector{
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
			local Boolean is bv: (value as String) == 'true';
			f(bv);
		});
	}
}
