#! End-to-end tests for arbitrary-length bracketed generic type lists (`Type[T1, T2, ...]`),
#! fast-path default type parameters (`Map of V`, `Result of T`, custom `[K: String, V]`),
#! and backward-compatible `of ... to ...` coexistence.

Class of SpecUnitTest is TestBracketedGenerics{
	replace [String] is namespace: ['test'];

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Map],
		['base', 'core', [Result, SpecError]]
	];

	replace [Str] is testGroup: ['lang', 'types'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testMapFastPathDefaultAndOverride(){
		# Fast-path default: `Map of Int` == `Map[String, Int]`.
		local Map of Int is scores: Map();
		scores:set(key: 'alice', value: 95);
		scores:set(key: 'bob', value: 87);
		Assert:areEqualInt(95, scores:get(key: 'alice', default: 0));
		Assert:areEqualInt(2, scores:length());

		# Nested list shorthand with fast-path default: `Map of [String]`.
		local Map of [String] is tags: Map();
		tags:set(key: 'a', value: ['x', 'y']);
		Assert:areEqualInt(2, tags:get(key: 'a', default: []):length());

		# Explicit key override: `Map[Int, String]`.
		local Map[Int, String] is statuses: Map();
		statuses:set(key: 200, value: 'OK');
		statuses:set(key: 404, value: 'Not Found');
		Assert:areEqualString('OK', statuses:get(key: 200, default: ''));
		Assert:areEqualString('Not Found', statuses:get(key: 404, default: ''));

		# Coexistence with legacy `Map of Int` before Step 5 removal.
		local Map of Int is legacy: scores;
		Assert:areEqualInt(87, legacy:get(key: 'bob', default: 0));
	}

	Function is testResultDefaultAndExplicitError(){
		local Result of Int is ok1: Result:Ok(value: 42);
		local Int is v1: match(on: ok1, when: [
			Result:Ok: local Function of Int(Int is value){ return value; },
			Result:Err: local Function of Int(SpecError is error){ return -1; }
		]);
		Assert:areEqualInt(42, v1);

		local Result[String, String] is ok2: Result:Ok(value: 'good');
		local String is v2: match(on: ok2, when: [
			Result:Ok: local Function of String(String is value){ return value; },
			Result:Err: local Function of String(SpecError of String is error){ return 'bad'; }
		]);
		Assert:areEqualString('good', v2);
	}

	Function is testArbitraryArityTriple(){
		local Triple[Int, String, Boolean] is t1: (first: 7, second: 'seven', third: true);
		Assert:areEqualInt(7, t1:first);
		Assert:areEqualString('seven', t1:second);
		Assert:isTrue(t1:third);

		local Triple[String, Int, Int] is t2: (first: 'sum', second: 10, third: 25);
		Assert:areEqualString('sum', t2:first);
		Assert:areEqualInt(35, t2:second + t2:third);
	}

	Function is testCustomLeadingDefaultTypeParam(){
		local KeyedBox of Int is b1: (key: 'k', val: 123);
		Assert:areEqualString('k', b1:key);
		Assert:areEqualInt(123, b1:val);

		local KeyedBox[Int, String] is b2: (key: 9, val: 'nine');
		Assert:areEqualInt(9, b2:key);
		Assert:areEqualString('nine', b2:val);
	}

	Function is testFunctionBracketedType(){
		local Function[Int, Boolean] is isPos: local Function of Boolean(Int is n){
			return n > 0;
		};
		Assert:isTrue(isPos(5));
		Assert:isFalse(isPos(-2));
	}
}

Class is Triple[A, B, C]{
	replace [String] is namespace: ['test'];

	A is first;
	B is second;
	C is third;

	replace Function is init(A is first, B is second, C is third){
		:first: first;
		:second: second;
		:third: third;
	}
}

Class is KeyedBox[K: String, V]{
	replace [String] is namespace: ['test'];

	K is key;
	V is val;

	replace Function is init(K is key, V is val){
		:key: key;
		:val: val;
	}
}
