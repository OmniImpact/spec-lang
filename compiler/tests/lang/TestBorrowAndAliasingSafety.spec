Class of SpecUnitTest is TestBorrowAndAliasingSafety{
	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'struct', Array],
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'safety'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function of Result[Int, String] is computeOk(Int is v){
		Result:Ok(value: v)
	}

	Function is testMustUseResultAcceptedForms(){
		local Int is counter: 0;
		local Result[Int, String] is r1: computeOk(v: 10);
		Assert:areEqualInt(expected: 10, actual: r1:unwrapOr(default: 0));
		# Explicit discard via 'as Void' must execute side effects cleanly.
		local Function of Result[Int, String] is bump: { () of Result[Int, String]
			counter++;
			return Result:Ok(value: counter);
		};
		bump() as Void;
		Assert:areEqualInt(expected: 1, actual: counter);
		# Trailing implicit return of Result from a value-yielding method works.
		local Int is v2: computeOk(v: 42):unwrapOr(default: 0);
		Assert:areEqualInt(expected: 42, actual: v2);
	}

	Function is testUnusedResultRejectedInVoidMethod(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'core', Result]
	];
	local Function of Result[Int, String] is getVal(){
		return Result:Ok(value: 1);
	}
	replace Function is init(Map of String is args){
		getVal();
	}
}
''',
			expect: "Unused 'Result[Int, String]' value must be handled"
		);
	}

	Function is testUnusedResultRejectedInIfBranch(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'core', Result],
		['base', 'sys', as Conditional()]
	];
	local Function of Result[Int, String] is getVal(){
		return Result:Ok(value: 1);
	}
	replace Function is init(Map of String is args){
		if { true } then {
			getVal();
		}
	}
}
''',
			expect: "Unused 'Result[Int, String]' value must be handled"
		);
	}

	Function is testUnusedResultRejectedBeforeReturn(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'core', Result]
	];
	local Function of Result[Int, String] is getVal(){
		return Result:Ok(value: 1);
	}
	local Function of Int is work(){
		getVal();
		return 1;
	}
	replace Function is init(Map of String is args){
		local Int is x: work();
	}
}
''',
			expect: "Unused 'Result[Int, String]' value must be handled"
		);
	}

	Function is testLockedWithRejectsEscapingReadOnlyView(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'struct', Array]
	];
	replace Function is init(Map of String is args){
		local ||Array of Int|| is shared: Array([1, 2, 3]);
		local <<Array of Int>> is leaked: shared:with(action: { (Array of Int is xs) of <<Array of Int>>
			local <<Array of Int>> is view: xs;
			return view;
		});
	}
}
''',
			expect: "Cannot return lock-borrowed value from '||"
		);
	}

	Function is testLockedWithAllowsReturningForm(){
		local ||Array of Int|| is shared: Array([7, 9]);
		local SafetyPoint is pt: shared:with(action: { (Array of Int is xs) of SafetyPoint
			return SafetyPoint(x: xs:get(index: 0, default: 0), y: xs:get(index: 1, default: 0));
		});
		Assert:areEqualInt(expected: 7, actual: pt:x);
		Assert:areEqualInt(expected: 9, actual: pt:y);
	}
}

Form is SafetyPoint{
	Int is x: 0;
	Int is y: 0;
}
