#! SpecUnit sweep (from generic_function_test.spec): a Function-typed
#! parameter — a Function[String, Boolean] value (held in an
#! unassigned local, so possibly null) flows through a named-argument
#! call into a Function-typed parameter and the call still returns.

Class of SpecUnitTest is TestGenericFunction{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'sys', as Output()]
	];

	replace [Str] is testGroup: ['lang', 'closures'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function of Boolean is runPredicate(Function[String, Boolean] is predicate, String is input){
		return true;
	}

	Function is testFunctionTypeParameter(){
		local Function[String, Boolean] is myPred: local Function of Boolean(String is s){ return true; };
		local Boolean is result: :runPredicate(predicate: myPred, input: 'test');
		Assert:isTrue(result);
	}
}
