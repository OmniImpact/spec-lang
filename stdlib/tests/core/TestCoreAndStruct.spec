#! specunit: suite
#! Unit tests for base:core and base:struct primitives (String, Result, Array, List, Map, Set).

Class of SpecUnitTest is TestCoreAndStruct{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', [Result, SpecError]],
		['base', 'struct', [Array, HashSet, Map]],
		['base', 'sys', [Conditional, as Mem()]]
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

	Function is testConditionalRuntimeSingleEval(){
		local Int is evalCount: 0;
		local Int is flag: 0;
		local Int is thenCount: 0;
		local Int is elseCount: 0;
		local Int is finallyCount: 0;

		local Function of Boolean is checkFn: local Function of Boolean(){
			evalCount++;
			return flag == 0;
		};
		local Function is thenFn: local Function(){
			thenCount++;
			flag: 1;
		};
		local Function is elseFn: local Function(){
			elseCount++;
		};
		local Function is finallyFn: local Function(){
			finallyCount++;
		};

		local Conditional is cond: ();
		cond:if(check: checkFn, then: thenFn, else: elseFn);
		Assert:areEqualInt(1, evalCount);
		Assert:areEqualInt(1, thenCount);
		Assert:areEqualInt(0, elseCount);

		flag: 0;
		cond:if(check: checkFn, then: thenFn, else: elseFn, finally: finallyFn);
		Assert:areEqualInt(2, evalCount);
		Assert:areEqualInt(2, thenCount);
		Assert:areEqualInt(0, elseCount);
		Assert:areEqualInt(1, finallyCount);
	}

	Function is testUnicodeCaseAndMemHelpers(){
		local String is mixed: 'ẞ Ÿ İ Ω Δ';
		Assert:areEqualString('ß ÿ i ω δ', mixed:toLower());
		local String is lower: 'ÿ ς δ';
		Assert:areEqualString('Ÿ Σ Δ', lower:toUpper());

		Assert:isTrue(Mem:isValidObj(obj: mixed));
		Assert:isFalse(Mem:isValidAddr(addr: 0));
		Assert:isFalse(Mem:isValidAddr(addr: 4095));
		Assert:isTrue(Mem:isValidAddr(addr: 4096));

		local Conditional is cond: ();
		Assert:isTrue(cond:noneOf(checks: Array([false, false, false])));
		Assert:isFalse(cond:noneOf(checks: Array([false, true, false])));

		local [Any: Any] is arms: ();
		local Int is hit: 0;
		arms:set(key: 'a', value: local Function(){ hit: 1; });
		arms:set(key: 'b', value: local Function(){ hit: 2; });
		arms:set(key: 'else', value: local Function(){ hit: 9; });
		cond:match(on: 'b', when: arms);
		Assert:areEqualInt(2, hit);
		cond:match(on: 'z', when: arms);
		Assert:areEqualInt(9, hit);
	}

	Function is testStrAndStringNumericCastsAndParsers(){
		# Inherited castable on String + direct on Str
		local String is sInt: '-42';
		local String is sFlt: '3.25';
		local String is sSci: '  -1.5e-2  ';
		local String is sSep: '1_234.5';
		local String is sBad: 'not-a-number';
		local Str is rawInt: '99';
		local Str is rawFlt: '6.5';

		Assert:areEqualInt(-42, sInt as Int);
		Assert:areEqualInt(99, rawInt as Int);
		Assert:areEqualInt(-42, sInt:toInt());
		Assert:areEqualInt(255, '0xff':toInt());

		Assert:areEqualFloat(3.25, sFlt as Float, 0.0001);
		Assert:areEqualFloat(6.5, rawFlt as Float, 0.0001);
		Assert:areEqualFloat(-0.015, sSci as Float, 0.00001);
		Assert:areEqualFloat(1234.5, sSep:toFloat(), 0.0001);
		Assert:areEqualFloat(-9.5, sBad:parseFloat(default: -9.5), 0.0001);
		Assert:areEqualFloat(0.0, sBad as Float, 0.0001);
	}
}
