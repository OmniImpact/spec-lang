#! specunit: suite
#! Verifies untyped Function closure arity enforcement:
#! - Calling a 0-arg block `{ ... }` with extra args remains valid (Spec idiom).
#! - Calling a typed closure with matching args passes values intact.
#! - Calling an untyped `Function` with fewer args than declared panics cleanly
#!   instead of reading uninitialized CPU registers.

Class of SpecUnitTest is TestClosureArity{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['lang', 'closures'];
	replace TestScope is testScope: TestScope:DEEP;

	Function is invokeWithOne(Function is cb, Int is x){
		cb(x);
	}

	Function of Int is invokeWithTwo(Function is cb, Int is a, Int is b){
		return cb(a, b);
	}

	## Passing a 0-arg block to a caller that passes 1 arg must succeed.
	Function is testZeroArgBlockCalledWithArgsStillWorks(){
		local Int is hits: 0;
		:invokeWithOne(cb: { hits: hits + 1; }, x: 123);
		Assert:areEqualInt(1, hits);
	}

	## Matching arity passes all values cleanly.
	Function is testMatchingArityPassesValues(){
		local Int is sum: :invokeWithTwo(cb: local Function of Int(Int is a, Int is b){ return a + b; }, a: 10, b: 32);
		Assert:areEqualInt(42, sum);
	}

	## Calling an untyped `Function` with fewer args than its closure declared
	## must panic cleanly with a diagnostic instead of reading garbage registers.
	Function is testUnderArityPanicsCleanly(){
		Assert:runFails(
			source: '''
Class is UnderArityApp{
	replace Function is init(){
		:invokeZero(cb: local Function(Int is x){
			local Int is y: x + 1;
		});
	}
	Function is invokeZero(Function is cb){
		cb();
	}
}
''',
			expect: 'closure called with fewer arguments than declared'
		);
	}
}
