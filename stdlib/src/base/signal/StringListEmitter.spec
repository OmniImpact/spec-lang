#! Package base:signal
#! Concrete `[String]`-specialized [Emitter] for reactive list bindings in `base:stitch` and ViewModels.

Class of Emitter is StringListEmitter{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [Collector, Emitter, ValueCollector]]
	];

	[String] is listValue: [];
	Array of [String] is replayBuffer: Array();

	## Initializes a new [StringListEmitter] with [initial] items and [replay] buffer size.
	replace Function is init([String] is initial: [], Int is replay: 1){
		initEmitter(replay: replay);
		listValue: initial;
		replayBuffer: Array();
		if { replay != 0 } then {
			replayBuffer:add(item: initial);
		}
	}

	## Returns the most recent list value.
	Function of [String] is current(){
		listValue
	}

	## Emits a new list [value] and notifies active collectors.
	Function is emit([String] is value){
		listValue: value;
		if { replayCount != 0 } then {
			replayBuffer:add(item: value);
			if { replayCount > 0 && replayBuffer:length() > replayCount } then {
				replayBuffer:removeAt(index: 0);
			}
		}
		notifyCollectors(value: value);
	}

	## Replays buffered items into [collector].
	replace Function is replayInto(Collector is collector){
		local Int is i: 0;
		while { i < replayBuffer:length() } {
			if { collector:active } then {
				collector:onSignal(value: replayBuffer:get(index: i));
			}
			i++;
		}
	}

	## Attaches a change callback as a [ValueCollector] and returns it.
	Function of ValueCollector is collect(Function is onEmit){
		local ValueCollector is c: (onEmit: onEmit);
		attach(collector: c);
		c
	}
}
