#! Package base:signal
#! Value-forwarding [Collector] delivering emitted objects directly to `onEmit`.

Class of Collector is ValueCollector{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [
		['base', 'signal', Collector]
	];

	Function is cb;

	## Initializes a new [ValueCollector] with [onEmit].
	replace Function is init(Function is onEmit){
		active: true;
		cb: onEmit;
	}

	## Forwards the emitted [value] directly to the callback when active.
	replace Function is onSignal(Any is value){
		if { active } then {
			local Function is f: cb;
			f(value);
		}
	}
}
