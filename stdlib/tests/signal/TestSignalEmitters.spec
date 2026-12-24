#! specunit: suite

Class of SpecUnitTest is TestSignalEmitters{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'signal', [TextEmitter, TextCollector, IntEmitter, IntCollector, FloatEmitter, BoolEmitter, BoolCollector, EnumEmitter, EnumCollector, ListEmitter, ValueCollector, SignalBag]],
		['base', 'suit', 'layout', Axis]
	];

	replace [Str] is testGroup: ['stdlib', 'signal'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testTextEmitterReplayAndEmit(){
		local TextEmitter is e: (initial: 'init', replay: 2);
		e:emit(value: 'one');
		e:emit(value: 'two');

		local Array of String is seen: Array();
		local TextCollector is c: e:collect(onEmit: local Function(String is v){
			seen:add(item: v);
		});
		Assert:areEqualInt(2, seen:length());
		Assert:areEqualString('one', seen:get(index: 0));
		Assert:areEqualString('two', seen:get(index: 1));

		e:emit(value: 'three');
		Assert:areEqualInt(3, seen:length());
		Assert:areEqualString('three', seen:get(index: 2));

		e:detach(collector: c);
		e:emit(value: 'four');
		Assert:areEqualInt(3, seen:length());
		Assert:areEqualString('four', e:current());
	}

	Function is testIntMapAndCombineAndZip(){
		local IntEmitter is count: (initial: 0);
		local TextEmitter is label: count:mapText(prefix: 'Count: ');
		Assert:areEqualString('Count: 0', label:current());
		count:emit(value: 5);
		Assert:areEqualString('Count: 5', label:current());

		local TextEmitter is a: (initial: 'A');
		local TextEmitter is b: (initial: '1');
		local TextEmitter is combined: a:combineText(other: b, transform: local Function of String(String is x, String is y){
			"{{x}}-{{y}}";
		});
		Assert:areEqualString('A-1', combined:current());
		a:emit(value: 'B');
		Assert:areEqualString('B-1', combined:current());
		b:emit(value: '2');
		Assert:areEqualString('B-2', combined:current());

		local TextEmitter is z1: (initial: 'z0');
		local TextEmitter is z2: (initial: 'w0');
		local TextEmitter is zipped: z1:zipText(other: z2, combine: local Function of String(String is x, String is y){
			"{{x}}:{{y}}";
		});
		z1:emit(value: 'hello');
		Assert:areEqualString('', zipped:current());
		z2:emit(value: 'world');
		Assert:areEqualString('hello:world', zipped:current());
	}

	Function is testBoolEmitter(){
		local BoolEmitter is flag: (initial: false);
		local Boolean is latest: false;
		local BoolCollector is c: flag:collect(onEmit: {
			latest: flag:current();
		});
		Assert:isFalse(latest);
		flag:emit(value: true);
		Assert:isTrue(latest);
		flag:detach(collector: c);
	}

	Function is testBoolCollectorPassesValue(){
		local BoolEmitter is flag: (initial: false);
		local Array of Boolean is seen: Array();
		local BoolCollector is c: flag:collect(onEmit: local Function(Boolean is next){
			seen:add(item: next);
		});
		flag:emit(value: true);
		flag:emit(value: false);
		Assert:areEqualInt(3, seen:length());
		Assert:isFalse(seen:get(index: 0));
		Assert:isTrue(seen:get(index: 1));
		Assert:isFalse(seen:get(index: 2));
		flag:detach(collector: c);
	}

	Function is testIntCollectorPassesValue(){
		local IntEmitter is counter: (initial: 10);
		local Array of Int is seen: Array();
		local IntCollector is c: counter:collect(onEmit: local Function(Int is next){
			seen:add(item: next);
		});
		counter:emit(value: 42);
		counter:emit(value: -7);
		Assert:areEqualInt(3, seen:length());
		Assert:areEqualInt(10, seen:get(index: 0));
		Assert:areEqualInt(42, seen:get(index: 1));
		Assert:areEqualInt(-7, seen:get(index: 2));
		counter:detach(collector: c);
	}

	Function is testListEmitter(){
		local ListEmitter of String is items: (initial: ['a', 'b']);
		local Int is count: 0;
		local ValueCollector is c: items:collect(onEmit: {
			count: items:current():length();
		});
		Assert:areEqualInt(2, count);
		items:emit(value: ['x', 'y', 'z']);
		Assert:areEqualInt(3, count);
		Assert:areEqualString('y', items:current():get(index: 1));
		items:detach(collector: c);
	}

	Function is testSignalBagRebindAndClear(){
		local TextEmitter is e1: (initial: 'a');
		local TextEmitter is e2: (initial: 'b');
		local SignalBag is bag: ();
		local Int is hits1: 0;
		local Int is hits2: 0;
		bag:track(slot: 'v', emitter: e1, collector: e1:collect(onEmit: local Function(String is _s){ hits1: hits1 + 1; }));
		Assert:areEqualInt(1, bag:count());
		Assert:areEqualInt(1, hits1);

		# Rebinding the same slot detaches e1's collector automatically
		bag:track(slot: 'v', emitter: e2, collector: e2:collect(onEmit: local Function(String is _s){ hits2: hits2 + 1; }));
		Assert:areEqualInt(1, bag:count());
		e1:emit(value: 'a2');
		Assert:areEqualInt(1, hits1);
		e2:emit(value: 'b2');
		Assert:areEqualInt(2, hits2);

		bag:clear();
		Assert:areEqualInt(0, bag:count());
		e2:emit(value: 'b3');
		Assert:areEqualInt(2, hits2);
	}

	Function is testFloatEmitter(){
		local FloatEmitter is fe: (initial: 0.25);
		Assert:isTrue(fe:current() > 0.24 && fe:current() < 0.26);

		local Array of Float is seen: Array();
		fe:collect(onEmit: local Function(Float is v){
			seen:add(item: v);
		});
		Assert:areEqualInt(1, seen:length());
		Assert:isTrue(seen:get(index: 0) > 0.24 && seen:get(index: 0) < 0.26);

		fe:emit(value: 0.75);
		Assert:isTrue(fe:current() > 0.74 && fe:current() < 0.76);
		Assert:areEqualInt(2, seen:length());
		Assert:isTrue(seen:get(index: 1) > 0.74 && seen:get(index: 1) < 0.76);
	}

	Function is testEnumEmitter(){
		local EnumEmitter of Axis is ax: (initial: Axis:HORIZONTAL);
		Assert:isTrue(ax:current() == Axis:HORIZONTAL);

		local Array of Axis is seen: Array();
		local EnumCollector of Axis is c: ax:collect(onEmit: local Function(Axis is next){
			seen:add(item: next);
		});
		Assert:areEqualInt(1, seen:length());
		Assert:isTrue(seen:get(index: 0) == Axis:HORIZONTAL);

		ax:emit(value: Axis:VERTICAL);
		Assert:isTrue(ax:current() == Axis:VERTICAL);
		Assert:areEqualInt(2, seen:length());
		Assert:isTrue(seen:get(index: 1) == Axis:VERTICAL);

		ax:detach(collector: c);
		ax:emit(value: Axis:HORIZONTAL);
		Assert:areEqualInt(2, seen:length());
	}

	Function is testBoolEmitterCombinators(){
		local BoolEmitter is a: (initial: false);
		local BoolEmitter is b: (initial: true);

		local BoolEmitter is neg: a:not();
		local BoolEmitter is both: a:and(other: b);
		local BoolEmitter is either: a:or(other: b);
		local TextEmitter is lbl: a:mapText(whenTrue: 'GPU', whenFalse: 'GPU (Total)');

		Assert:isTrue(neg:current());
		Assert:isFalse(both:current());
		Assert:isTrue(either:current());
		Assert:areEqualString('GPU (Total)', lbl:current());

		a:emit(value: true);
		Assert:isFalse(neg:current());
		Assert:isTrue(both:current());
		Assert:isTrue(either:current());
		Assert:areEqualString('GPU', lbl:current());

		b:emit(value: false);
		Assert:isFalse(both:current());
		Assert:isTrue(either:current());

		a:emit(value: false);
		Assert:isTrue(neg:current());
		Assert:isFalse(both:current());
		Assert:isFalse(either:current());
		Assert:areEqualString('GPU (Total)', lbl:current());
	}
}
