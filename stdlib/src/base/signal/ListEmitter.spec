#! Package base:signal
#! Generic list-specialized [Emitter] convenience subclass.

Class of Emitter is ListEmitter of T{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [
		['base', 'signal', Emitter],
		['base', 'signal', BoolCollector]
	];

	[T] is listValue: [];
	Array of [T] is replayBuffer: Array();

	## Initializes a new [ListEmitter] instance with [initial], [replay].
	replace Function is init([T] is initial: [], Int is replay: 1){
		initEmitter(replay: replay);
		listValue: initial;
		replayBuffer: Array();
		if { replay != 0 } then {
			replayBuffer:add(item: initial);
		}
	}

	## Returns the most recent list value.
	Function of [T] is current(){
		return listValue;
	}

	## Emits a new list [value].
	Function is emit([T] is value){
		listValue: value;
		if { replayCount != 0 } then {
			replayBuffer:add(item: value);
			if { replayCount > 0 && replayBuffer:length() > replayCount } then {
				replayBuffer:removeAt(index: 0);
			}
		}
		notifyCollectors(value: value);
	}

	## Executes replay into with [collector].
	replace Function is replayInto(Collector is collector){
		local Int is i: 0;
		while { i < replayBuffer:length() } {
			if { collector:active } then {
				collector:onSignal(value: replayBuffer:get(index: i));
			}
			i: i + 1;
		}
	}

	## Attaches a zero-argument change callback as a [BoolCollector] and returns it.
	Function of BoolCollector is collect(Function is onEmit){
		local BoolCollector is c: BoolCollector(onEmit: onEmit);
		attach(collector: c);
		return c;
	}
}
