#! SpecUnit sweep: verifies lean Table[K, V] container, [K: V] type shorthand,
#! bracket indexing, literal initialization, keys/each/update/merge/clear, and growth.

Class of SpecUnitTest is TestTable{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Table]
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
}
