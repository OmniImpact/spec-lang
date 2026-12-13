#! specunit: suite
#! Unit tests for base:core and base:struct primitives (String, Result, Array, List, Map, Set).

Class of SpecUnitTest is TestCoreAndStruct{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', [Result, SpecError]],
		['base', 'struct', [Array, HashSet, Map]]
	];

	replace [Str] is testGroup: ['stdlib', 'core'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testStringAndResult(){
		local String is s: '  hello,spec,world  ';
		Assert:areEqualString('hello,spec,world', s:trim());
		local Array of String is parts: s:trim():split(delimiter: ',');
		Assert:areEqualInt(3, parts:length());
		Assert:areEqualString('spec', parts:get(index: 1, default: ''));

		local Result[Int, String] is okR: Result:Ok(value: 42);
		Assert:isTrue(okR:isOk());
		Assert:areEqualInt(42, okR:unwrapOr(default: 0));

		local Result[Int, String] is errR: Result:Err(error: SpecError(kind: 'bad', description: 'failed'));
		Assert:isTrue(errR:isErr());
		Assert:areEqualInt(-1, errR:unwrapOr(default: -1));
	}

	Function is testArrayListMapAndSet(){
		local [Int] is nums: [3, 1, 2];
		nums:push(item: 4);
		Assert:areEqualInt(4, nums:length());
		Assert:areEqualInt(4, nums:get(index: 3));

		local Map of Int is m: Map();
		m:set(key: 'a', value: 10);
		m:set(key: 'b', value: 20);
		Assert:isTrue(m:has(key: 'a'));
		Assert:areEqualInt(20, m:get(key: 'b', default: 0));
		Assert:areEqualInt(2, m:keys():length());

		local HashSet of String is st: ();
		st:add(item: 'x');
		st:add(item: 'x');
		st:add(item: 'y');
		Assert:areEqualInt(2, st:length());
		Assert:isTrue(st:has(item: 'y'));
	}

	Function is testEachOverArray(){
		local Array of String is words: Array(['alpha', 'beta', 'gamma']);
		local [String] is seen: [];
		each words { (String is w)
			seen:push(item: w);
		}
		Assert:areEqualInt(3, seen:length());
		Assert:areEqualString('alpha', seen:get(index: 0));
		Assert:areEqualString('beta', seen:get(index: 1));
		Assert:areEqualString('gamma', seen:get(index: 2));

		local Array of Int is nums: Array([10, 20, 30]);
		local Int is sum: 0;
		each nums { (Int is n)
			sum: sum + n;
		}
		Assert:areEqualInt(60, sum);
	}
}
