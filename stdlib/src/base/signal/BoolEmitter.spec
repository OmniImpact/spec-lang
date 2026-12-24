#! Package base:signal
#! Boolean-specialized [Emitter] convenience subclass.

Class of Emitter is BoolEmitter{
	replace [String] is namespace: ['base', 'signal'];

	merge [[String]] is using: [
		['base', 'signal', [BoolCollector, Emitter, TextEmitter]]
	];

	Boolean is boolValue: false;
	Array of Boolean is replayBuffer: Array();

	## Initializes a new [BoolEmitter] instance with [initial], [replay].
	replace Function is init(Boolean is initial: false, Int is replay: 1){
		initEmitter(replay: replay);
		boolValue: initial;
		replayBuffer: Array();
		if { replay != 0 } then {
			replayBuffer:add(item: initial);
		}
	}

	## Returns the most recent boolean value.
	Function of Boolean is current(){
		return boolValue;
	}

	## Emits a new boolean [value].
	Function is emit(Boolean is value){
		boolValue: value;
		if { replayCount != 0 } then {
			replayBuffer:add(item: value);
			if { replayCount > 0 && replayBuffer:length() > replayCount } then {
				replayBuffer:removeAt(index: 0);
			}
		}
		local String is s: if({ value }, { 'true' }, { 'false' });
		notifyCollectors(value: s);
	}

	## Executes replay into with [collector].
	replace Function is replayInto(Collector is collector){
		local Int is i: 0;
		while { i < replayBuffer:length() } {
			if { collector:active } then {
				local Boolean is bv: replayBuffer:get(index: i);
				local String is s: if({ bv }, { 'true' }, { 'false' });
				collector:onSignal(value: s);
			}
			i: i + 1;
		}
	}

	## Attaches a zero-argument change callback as a [BoolCollector] and returns it.
	Function of BoolCollector is collect(Function is onEmit){
		local BoolCollector is c: (onEmit: onEmit);
		attach(collector: c);
		return c;
	}

	## Returns a derived [BoolEmitter] emitting the logical negation of this emitter.
	Function of BoolEmitter is not(){
		local BoolEmitter is out: (initial: !boolValue, replay: replayCount);
		local Boolean is first: true;
		attach(collector: BoolCollector(onEmit: local Function(Boolean is v){
			if { first } then {
				first: false;
				return;
			}
			out:emit(value: !v);
		}));
		return out;
	}

	## Returns a derived [BoolEmitter] emitting `current() && other:current()` whenever either emits.
	Function of BoolEmitter is and(BoolEmitter is other){
		local BoolEmitter is selfRef: :;
		local BoolEmitter is out: (initial: boolValue && other:current(), replay: replayCount);
		local Boolean is firstA: true;
		local Boolean is firstB: true;
		attach(collector: BoolCollector(onEmit: local Function(Boolean is a){
			if { firstA } then {
				firstA: false;
				return;
			}
			out:emit(value: a && other:current());
		}));
		other:attach(collector: BoolCollector(onEmit: local Function(Boolean is b){
			if { firstB } then {
				firstB: false;
				return;
			}
			out:emit(value: selfRef:current() && b);
		}));
		return out;
	}

	## Returns a derived [BoolEmitter] emitting `current() || other:current()` whenever either emits.
	Function of BoolEmitter is or(BoolEmitter is other){
		local BoolEmitter is selfRef: :;
		local BoolEmitter is out: (initial: boolValue || other:current(), replay: replayCount);
		local Boolean is firstA: true;
		local Boolean is firstB: true;
		attach(collector: BoolCollector(onEmit: local Function(Boolean is a){
			if { firstA } then {
				firstA: false;
				return;
			}
			out:emit(value: a || other:current());
		}));
		other:attach(collector: BoolCollector(onEmit: local Function(Boolean is b){
			if { firstB } then {
				firstB: false;
				return;
			}
			out:emit(value: selfRef:current() || b);
		}));
		return out;
	}

	## Returns a derived [TextEmitter] emitting [whenTrue] when `true` and [whenFalse] when `false`.
	Function of TextEmitter is mapText(String is whenTrue, String is whenFalse){
		local TextEmitter is out: (initial: if({ boolValue }, { whenTrue }, { whenFalse }), replay: replayCount);
		local Boolean is first: true;
		attach(collector: BoolCollector(onEmit: local Function(Boolean is v){
			if { first } then {
				first: false;
				return;
			}
			out:emit(value: if({ v }, { whenTrue }, { whenFalse }));
		}));
		return out;
	}
}
