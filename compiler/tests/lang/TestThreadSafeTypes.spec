#! specunit: suite
#! Tests for language-level <<T>> (deep read-only), >>T<< (queued), and |Scalar| (atomic) types.

Class of SpecUnitTest is TestThreadSafeTypes{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'struct', Array],
		['base', 'core', SpecError]
	];

	replace [Str] is testGroup: ['lang', 'concurrency'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testReadOnlyPrimitivesAndObjects(){
		local <<Int>> is roNum: 42;
		Assert:areEqualInt(42, roNum);
		local Int is copied: roNum;
		Assert:areEqualInt(42, copied);

		local <<ConfigBox>> is cfg: ConfigBox(name: 'prod', level: 3);
		Assert:areEqualString('prod', cfg:name);
		Assert:areEqualInt(3, cfg:level);
		Assert:areEqualString('prod:3', cfg:describe());

		local <<Array of String>> is roArr: Array(['alpha', 'beta', 'gamma']);
		Assert:areEqualInt(3, roArr:length());
		Assert:areEqualString('beta', roArr:get(index: 1));
	}

	Function is testQueueObjectsAndScalars(){
		local >>String<< is q: ();
		Assert:isTrue(q:isEmpty());
		Assert:areEqualInt(0, q:length());
		Assert:isFalse(q:isClosed());
		Assert:areEqualString('none', q:pop(default: 'none'));

		q:push(item: 'first');
		q:push(item: 'second');
		q:push(item: 'third');
		Assert:areEqualInt(3, q:length());
		Assert:isFalse(q:isEmpty());
		Assert:areEqualString('first', q:pop(default: ''));

		local Array of String is drained: Array();
		q:drain(onItem: local Function(<<String>> is s){
			drained:add(item: s);
		});
		Assert:areEqualInt(2, drained:length());
		Assert:areEqualString('second', drained:get(index: 0));
		Assert:areEqualString('third', drained:get(index: 1));
		Assert:isTrue(q:isEmpty());

		q:close();
		Assert:isTrue(q:isClosed());
		Assert:areEqualString('eof', q:take(default: 'eof'));

		# Scalar queues (Int, Float, Boolean) — zero ARC corruption
		local >>Int<< is iq: ();
		iq:push(item: 10);
		iq:push(item: 20);
		iq:push(item: 30);
		Assert:areEqualInt(10, iq:pop(default: -1));
		local Int is sum: 0;
		iq:drain(onItem: local Function(Int is v){
			sum: sum + v;
		});
		Assert:areEqualInt(50, sum);

		local >>Float<< is fq: ();
		fq:push(item: 1.5);
		fq:push(item: 2.25);
		Assert:areClose(1.5, fq:pop(default: 0.0), 0.0001);
		Assert:areClose(2.25, fq:take(default: 0.0), 0.0001);

		local >>Boolean<< is bq: ();
		bq:push(item: true);
		bq:push(item: false);
		Assert:isTrue(bq:pop(default: false));
		Assert:isFalse(bq:pop(default: true));
	}

	Function is testQueueMethodRef(){
		local >>String<< is q: ();
		local Function(String) is sink: q:push;
		sink('hello');
		sink('world');
		Assert:areEqualInt(2, q:length());
		Assert:areEqualString('hello', q:pop(default: ''));
		Assert:areEqualString('world', q:pop(default: ''));
	}

	Function is testAtomicScalars(){
		local |Int| is counter: 10;
		Assert:areEqualInt(10, counter:get());
		counter:set(value: 25);
		Assert:areEqualInt(25, counter:get());
		local Int is prevAdd: counter:add(delta: 5);
		Assert:areEqualInt(25, prevAdd);
		Assert:areEqualInt(30, counter:get());
		local Int is prevSub: counter:sub(delta: 7);
		Assert:areEqualInt(30, prevSub);
		Assert:areEqualInt(23, counter:get());
		Assert:isFalse(counter:cas(expected: 99, desired: 100));
		Assert:areEqualInt(23, counter:get());
		Assert:isTrue(counter:cas(expected: 23, desired: 100));
		Assert:areEqualInt(100, counter:get());

		local |Boolean| is flag: false;
		Assert:isFalse(flag:get());
		flag:set(value: true);
		Assert:isTrue(flag:get());
		Assert:isTrue(flag:cas(expected: true, desired: false));
		Assert:isFalse(flag:get());

		local |Float| is metric: 3.25;
		Assert:areClose(3.25, metric:get(), 0.0001);
		metric:set(value: 6.5);
		Assert:areClose(6.5, metric:get(), 0.0001);
		Assert:isTrue(metric:cas(expected: 6.5, desired: 9.75));
		Assert:areClose(9.75, metric:get(), 0.0001);
	}

	Function is testCrossThreadAtomicsAndQueue(){
		local |Int| is total: 0;
		local |Boolean| is done: false;
		local >>Int<< is q: ();
		local <<ConfigBox>> is roCfg: ConfigBox(name: 'worker', level: 4);

		ThreadScope:open(onError: local Function of Boolean(SpecError is err){ return false; }, body: { (ThreadScope is scope)
			local Array of Task of Int is tasks: Array();
			times 4 { (Int is w)
				tasks:add(item: scope:spawn(task: local Function of Int(){
					times 2000 { (Int is i)
						total:add(delta: 1);
					}
					q:push(item: roCfg:level);
					return 1;
				}));
			}
			times tasks:length() { (Int is ti)
				tasks:get(index: ti):await();
			}
			done:set(value: true);
			q:close();
		});

		Assert:isTrue(done:get());
		Assert:areEqualInt(8000, total:get());
		local Int is qSum: 0;
		local Int is qCount: 0;
		q:drain(onItem: local Function(Int is v){
			qSum: qSum + v;
			qCount++;
		});
		Assert:areEqualInt(4, qCount);
		Assert:areEqualInt(16, qSum);
	}

	Function is testQueueShorthandAndTryConsume(){
		# 1. Shorthand initializer with initial ARC and scalar items
		local >>String<< is sq: ('one', 'two');
		Assert:areEqualInt(2, sq:length());
		local Array of String is got: Array();
		Assert:isTrue(sq:tryPop(action: local Function(String is s){ got:add(item: s); }));
		Assert:isTrue(sq:tryPop(action: local Function(String is s){ got:add(item: s); }));
		Assert:isFalse(sq:tryPop(action: local Function(String is s){ got:add(item: s); }));
		Assert:areEqualInt(2, got:length());
		Assert:areEqualString('one', got:get(index: 0));
		Assert:areEqualString('two', got:get(index: 1));

		# 2. Shorthand scalar queue + blocking tryTake across threads
		local >>Int<< is iq: (10, 20);
		local Int is sum: 0;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			scope:spawn(task: local Function(){
				iq:push(item: 30);
				iq:close();
			});
			while { iq:tryTake(action: local Function(Int is n){ sum: sum + n; }) } {}
		});
		Assert:areEqualInt(60, sum);
	}

	Function is testMultiParamGenericMethods(){
		local PairMapper is pm: ();
		local <<Array of String>> is words: Array(['a', 'bb', 'ccc']);
		local Array of Int is lens: pm:mapWithFn(
			items: words,
			fn: local Function of Int(Int is idx, <<String>> is s){
				return idx * 10 + s:length();
			}
		);
		Assert:areEqualInt(3, lens:length());
		Assert:areEqualInt(1, lens:get(index: 0));
		Assert:areEqualInt(12, lens:get(index: 1));
		Assert:areEqualInt(23, lens:get(index: 2));
	}

	Function is testNegativeDiagnostics(){
		Assert:compilerRejects(
			source: '''
Class is Box {
	Int is x: 1;
	Function is bump(){ x++; }
}
Class is Main {
	replace Function is init(){
		local <<Box>> is b: Box();
		b:x: 2;
	}
}
''',
			expect: 'Cannot mutate field'
		);

		Assert:compilerRejects(
			source: '''
Class is Box {
	Int is x: 1;
	Function is bump(){ x++; }
}
Class is Main {
	replace Function is init(){
		local <<Box>> is b: Box();
		b:bump();
	}
}
''',
			expect: 'Cannot call mutating method'
		);

		Assert:compilerRejects(
			source: '''
Class is Box {
	Int is x: 1;
}
Class is Main {
	replace Function is init(){
		local <<Box>> is ro: Box();
		local Box is mut: ro;
	}
}
''',
			expect: 'Type mismatch'
		);

		Assert:compilerRejects(
			source: '''
Class is Main {
	replace Function is init(){
		local |String| is bad: 'nope';
	}
}
''',
			expect: 'only supports primitive scalar types'
		);

		Assert:compilerRejects(
			source: '''
Class is Main {
	replace Function is init(){
		local |Boolean| is b: false;
		b:add(delta: true);
	}
}
''',
			expect: 'only supported on integer atomics'
		);

		Assert:compilerRejects(
			source: '''
Class is Mapper {
	merge [[String]] is using: [['base', 'struct', Array]];
	Function of Array of R is mapItems(Array of T is items, Function of R(T) is fn){
		local Array of R is out: Array();
		return out;
	}
}
Class is Main {
	merge [[String]] is using: [['base', 'struct', Array]];
	replace Function is init(){
		local Mapper is m: ();
		local Array of String is xs: Array(['hi']);
		local Array of Int is ys: m:mapItems(items: xs, fn: local Function of Int(Int is n){ return n; });
	}
}
''',
			expect: "Argument 'fn' in 'Mapper:mapItems' expects 'Function of Int(String)', got 'Function of Int(Int)'"
		);

		Assert:compilerRejects(
			source: '''
Class is Main {
	replace Function is init(){
		local |Int| is n: 0;
		n: 5;
	}
}
''',
			expect: 'Cannot assign scalar directly to atomic'
		);
	}
}

Class is ConfigBox{
	String is name: '';
	Int is level: 0;

	Function of String is describe(){
		return "{{name}}:{{level}}";
	}

	Function is bump(){
		level++;
	}
}

Class is PairMapper{
	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	Function of Array of R is mapWithFn(<<Array of T>> is items, Function of R(Int, <<T>>) is fn){
		local Array of R is out: Array();
		times items:length() { (Int is i)
			out:add(item: fn(i, items:get(index: i)));
		}
		return out;
	}
}
