#! specunit: suite
#! Structural caller-return propagation via `base:sys:Control:returnCaller`:
#! verifies `Result:try()`, cross-type `Result[Int, E]` -> `Result[String, E]`
#! propagation, `Defer:push` cleanup on early exit, `Result` combinators, and
#! a custom user-defined generic enum (`CustomMaybe:bail`) proving zero
#! hardcoded function or enum names in the compiler.

Enum is PropErr {
	BAD_INPUT,
	OUT_OF_RANGE
}

Enum is CustomMaybe of T {
	[[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Control()]
	];

	Some(T is val),
	None,

	Function of T is bail(){
		return match(on: :, when: [
			CustomMaybe:Some: local Function of T(T is v){ return v; },
			CustomMaybe:None: { return returnCaller(value: CustomMaybe:None) as T; }
		]);
	}
}

Class of SpecUnitTest is TestCallerReturnPropagation{
	replace [String] is namespace: ['test', 'lang'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [as Defer(), as Control()]]
	];

	replace [Str] is testGroup: ['lang', 'closures'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Int is deferRanCount: 0;

	local Function of Result[Int, PropErr] is parsePositive(Int is n){
		if { n <= 0 } then {
			return Result:Err(error: SpecError(kind: PropErr:BAD_INPUT, description: 'non-positive'));
		}
		if { n > 100 } then {
			return Result:Err(error: SpecError(kind: PropErr:OUT_OF_RANGE, description: 'too large'));
		}
		return Result:Ok(value: n);
	}

	local Function of Result[String, PropErr] is formatDoubled(Int is n){
		push(action: { deferRanCount: deferRanCount + 1; });
		local Int is v: :parsePositive(n: n):try();
		return Result:Ok(value: "val={{v * 2}}");
	}

	local Function of CustomMaybe of String is formatCustomMaybe(CustomMaybe of Int is m){
		local Int is v: m:bail();
		return CustomMaybe:Some(val: "n={{v}}");
	}

	Function is testResultCombinators(){
		local Result[Int, PropErr] is ok: parsePositive(n: 21);
		local Result[Int, PropErr] is err: parsePositive(n: -5);

		Assert:isTrue(ok:isOk());
		Assert:isFalse(ok:isErr());
		Assert:areEqualInt(21, ok:unwrapOr(default: 0));

		Assert:isFalse(err:isOk());
		Assert:isTrue(err:isErr());
		Assert:areEqualInt(99, err:unwrapOr(default: 99));
	}

	Function is testResultTryHappyAndCrossTypePropagation(){
		deferRanCount: 0;
		local Result[String, PropErr] is okRes: formatDoubled(n: 21);
		Assert:isTrue(okRes:isOk());
		Assert:areEqualString('val=42', okRes:unwrapOr(default: ''));
		Assert:areEqualInt(1, deferRanCount);

		local Result[String, PropErr] is errRes: formatDoubled(n: -1);
		Assert:isTrue(errRes:isErr());
		Assert:areEqualInt(2, deferRanCount);

		local String is seenKind: '';
		local String is seenDesc: '';
		match errRes when [
			Result:Ok: local Function(String is _s){},
			Result:Err: local Function(SpecError of PropErr is e){
				seenKind: e:kindName;
				seenDesc: e:description;
			}
		]
		Assert:areEqualString('BAD_INPUT', seenKind);
		Assert:areEqualString('non-positive', seenDesc);
	}

	Function is testUnwrapOrRaiseBridgesToTryGuard(){
		local Result[Int, PropErr] is badRes: parsePositive(n: 200);
		local Int is recovered: try(
			body: local Function of Int(){
				return badRes:unwrapOrRaise();
			},
			guard: local Function of Int(SpecError of PropErr is e){
				if { e:kindName == 'OUT_OF_RANGE' } then { return 777; }
				return 0;
			}
		);
		Assert:areEqualInt(777, recovered);
	}

	Function is testCustomEnumStructuralCallerReturn(){
		local CustomMaybe of String is someRes: formatCustomMaybe(m: CustomMaybe:Some(val: 12));
		local String is s1: match(on: someRes, when: [
			CustomMaybe:Some: local Function of String(String is v){ return v; },
			CustomMaybe:None: { 'none' }
		]);
		Assert:areEqualString('n=12', s1);

		local CustomMaybe of Int is noneVal: CustomMaybe:None;
		local CustomMaybe of String is noneRes: formatCustomMaybe(m: noneVal);
		local String is s2: match(on: noneRes, when: [
			CustomMaybe:Some: local Function of String(String is v){ return v; },
			CustomMaybe:None: { 'none' }
		]);
		Assert:areEqualString('none', s2);
	}
}
