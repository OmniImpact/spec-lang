#! SpecUnit sweep: verifies lean Table[K, V] container, [K: V] type shorthand,
#! bracket indexing, literal initialization, keys/each/update/merge/clear, and growth.

Class of SpecUnitTest is TestTable{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', [Array, Map, Table]]
	];

	replace [Str] is testGroup: ['lang', 'types'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testStringTableShorthandAndLiteral(){
		local [String: Int] is scores: ['alice': 10, 'bob': 20];
		Assert:areEqualInt(2, scores:length());
		Assert:isFalse(scores:isEmpty());
		Assert:areEqualInt(10, scores:get(key: 'alice', default: 0));
		Assert:areEqualInt(20, scores['bob']);
		Assert:areEqualInt(-1, scores:get(key: 'missing', default: -1));

		scores['charlie']: 30;
		Assert:areEqualInt(30, scores['charlie']);
		Assert:isTrue(scores:has(key: 'charlie'));
		Assert:isTrue(scores:remove(key: 'bob'));
		Assert:isFalse(scores:has(key: 'bob'));
		Assert:areEqualInt(2, scores:length());

		local [String] is ks: scores:keys();
		Assert:areEqualInt(2, ks:length());

		local Int is sum: 0;
		scores:each(action: local Function(String is _k, Int is v){
			sum: sum + v;
		});
		Assert:areEqualInt(40, sum);
	}

	Function is testEmptyTableIntKeysAndMerge(){
		local [Int: String] is names: ();
		Assert:isTrue(names:isEmpty());
		names[1]: 'one';
		names[2]: 'two';
		Assert:areEqualString('one', names[1]);
		Assert:areEqualString('two', names:getChecked(key: 2));

		local [Int: String] is extra: [2: 'TWO', 3: 'three'];
		names:merge(other: extra);
		Assert:areEqualInt(3, names:length());
		Assert:areEqualString('TWO', names[2]);
		Assert:areEqualString('three', names[3]);

		local String is updated: names:update(key: 4, default: 'four', fn: { (String is cur) of String return cur . '!'; });
		Assert:areEqualString('four!', updated);
		Assert:areEqualString('four!', names[4]);

		names:clear();
		Assert:isTrue(names:isEmpty());
	}

	Function is testMapTableInteropAndRichApis(){
		local [String: Int] is raw: ['c': 3, 'a': 1, 'b': 2];
		local Map[String, Int] is m: (table: raw);
		Assert:areEqualInt(3, m:length());
		Assert:areEqualInt(1, m:get(key: 'a', default: 0));
		Assert:areEqualInt(3, m:get(key: 'c', default: 0));

		local Int is fallbackCalls: 0;
		local Int is existing: m:getOrPut(key: 'b', fallback: { () of Int
			fallbackCalls: fallbackCalls + 1;
			return 99;
		});
		Assert:areEqualInt(2, existing);
		Assert:areEqualInt(0, fallbackCalls);

		local Int is inserted: m:getOrPut(key: 'd', fallback: { () of Int
			fallbackCalls: fallbackCalls + 1;
			return 4;
		});
		Assert:areEqualInt(4, inserted);
		Assert:areEqualInt(1, fallbackCalls);
		Assert:areEqualInt(4, m:length());

		local Map[String, Int] is doubled: m:mapValues(transform: { (Int is v) of Int return v * 2; });
		Assert:areEqualInt(2, doubled:get(key: 'a', default: 0));
		Assert:areEqualInt(8, doubled:get(key: 'd', default: 0));

		local Function of Int is cmpStr: { (String is x, String is y) of Int
			if { x < y } then { return -1; }
			if { x > y } then { return 1; }
			return 0;
		};
		local Array of String is ks: m:sortedKeys(compare: cmpStr);
		Assert:areEqualInt(4, ks:length());
		Assert:areEqualString('a', ks:get(index: 0));
		Assert:areEqualString('b', ks:get(index: 1));
		Assert:areEqualString('c', ks:get(index: 2));
		Assert:areEqualString('d', ks:get(index: 3));

		local [String] is order: [];
		m:eachSorted(
			compare: cmpStr,
			action: local Function(String is k, Int is v){
				order:push(item: "{{k}}={{v}}");
			}
		);
		Assert:areEqualInt(4, order:length());
		Assert:areEqualString('a=1', order:get(index: 0));
		Assert:areEqualString('d=4', order:get(index: 3));

		local [String: Int] is back: m:toTable();
		Assert:areEqualInt(4, back:length());
		Assert:areEqualInt(4, back['d']);
	}
}
