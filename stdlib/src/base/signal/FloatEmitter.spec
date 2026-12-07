#! Package base:signal
#! Float-specialized [Emitter] convenience subclass.

Class of Emitter is FloatEmitter{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [
		['base', 'sys', Box],
		['base', 'signal', [Emitter, FloatCollector, TextEmitter]]
	];

	Float is floatValue: 0.0;
	Array of Float is replayBuffer: Array();

	## Initializes a new [FloatEmitter] instance with [initial], [replay].
	replace Function is init(Float is initial: 0.0, Int is replay: 1){
		initEmitter(replay: replay);
		floatValue: initial;
		replayBuffer: Array();
		if { replay != 0 } then {
			replayBuffer:add(item: initial);
		}
	}

	## Returns the most recent float value.
	Function of Float is current(){
		return floatValue;
	}

	## Emits a new float [value].
	Function is emit(Float is value){
		floatValue: value;
		if { replayCount != 0 } then {
			replayBuffer:add(item: value);
			if { replayCount > 0 && replayBuffer:length() > replayCount } then {
				replayBuffer:removeAt(index: 0);
			}
		}
		notifyCollectors(value: Box(value: value));
	}

	## Executes replay into [collector].
	replace Function is replayInto(Collector is collector){
		local Int is i: 0;
		while { i < replayBuffer:length() } {
			if { collector:active } then {
				collector:onSignal(value: Box(value: replayBuffer:get(index: i)));
			}
			i: i + 1;
		}
	}

	## Attaches a callback as a [FloatCollector] and returns it.
	Function of FloatCollector is collect(Function is onEmit){
		local FloatCollector is c: FloatCollector(onEmit: onEmit);
		attach(collector: c);
		return c;
	}

	## Maps this float emitter into a derived [TextEmitter] using [prefix] and [suffix].
	Function of TextEmitter is mapText(String is prefix: '', String is suffix: ''){
		local TextEmitter is out: TextEmitter(initial: "{{prefix}}{{floatValue}}{{suffix}}", replay: replayCount);
		local Boolean is first: true;
		attach(collector: FloatCollector(onEmit: {
			if { first } then {
				first: false;
				return;
			}
			out:emit(value: "{{prefix}}{{floatValue}}{{suffix}}");
		}));
		return out;
	}
}
