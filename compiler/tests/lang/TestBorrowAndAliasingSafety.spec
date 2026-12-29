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

	Function is testRejectsMutatingListInsideLoopsEach(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace Function is init(Map of String is args){
		local [Int] is xs: [1, 2, 3];
		each xs { (Int is v)
			xs:push(item: v + 1);
		}
	}
}
''',
			expect: "Cannot mutate 'xs' inside an 'each' loop iterating over 'xs'"
		);
	}

	Function is testRejectsMutatingTableInsideEachCallback(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace Function is init(Map of String is args){
		local [String: Int] is t: ['a': 1, 'b': 2];
		t:each(action: { (String is k, Int is _v)
			t:remove(key: k);
		});
	}
}
''',
			expect: "Cannot mutate 't' inside a callback passed to 't:each()'"
		);
	}

	Function is testRejectsMutatingTableInsideUpdateCallback(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace Function is init(Map of String is args){
		local [String: Int] is t: ['a': 1];
		t:update(key: 'a', default: 0, fn: { (Int is v) of Int
			t:clear();
			return v + 1;
		});
	}
}
''',
			expect: "Cannot mutate 't' inside a callback passed to 't:update()'"
		);
	}

	Function is testRejectsOverlappingReceiverAndMutatingArg(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace Function is init(Map of String is args){
		local [String: Int] is t: ['a': 1];
		t:merge(other: t);
	}
}
''',
			expect: "Cannot pass mutable 't' to mutating method 't:merge()'"
		);
	}

	Function is testRejectsOverlappingMutatedPairArgs(){
		Assert:compilerRejects(
			source: '''
Class is Box{
	Int is v: 0;
	Function is bump(){ v++; }
}
Class is App{
	local Function is copyInto(Box is src, Box is dst){
		dst:v: src:v;
	}
	replace Function is init(Map of String is args){
		local Box is b: ();
		copyInto(src: b, dst: b);
	}
}
''',
			expect: "Cannot pass mutable 'b' to overlapping arguments in 'copyInto()'"
		);
	}

	Function is testAllowsReadOnlyAccessInCallbackAndReadOnlyRepeatedArgs(){
		local [Int] is xs: [10, 20, 30];
		local Int is sumLen: 0;
		each xs { (Int is _v)
			sumLen: sumLen + xs:length();
		}
		Assert:areEqualInt(expected: 9, actual: sumLen);
		local SafetyBox is b: (v: 5);
		Assert:isTrue(b:sameAs(other: b));
	}

	local Function of Int is inspectReadOnly(<<Array of Int>> is xs){
		return xs:length();
	}

	Function is testReadOnlyPermanentBindMovesMutableLocal(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'struct', Array]
	];
	replace Function is init(Map of String is args){
		local Array of Int is xs: Array([1, 2, 3]);
		local <<Array of Int>> is ro: xs;
		xs:add(item: 4);
	}
}
''',
			expect: "Use of moved variable 'xs'"
		);
	}

	Function is testReadOnlyPermanentBindRejectsAliasedLocal(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'struct', Array]
	];
	replace Function is init(Map of String is args){
		local Array of Int is xs: Array([1, 2, 3]);
		local Array of Int is alias: xs;
		local <<Array of Int>> is ro: xs;
	}
}
''',
			expect: "Cannot transfer aliased mutable local 'xs'"
		);
	}

	Function is testReadOnlyNonEscapingParamAllowsTemporaryBorrow(){
		local Array of Int is xs: Array([1, 2, 3]);
		local Int is n1: inspectReadOnly(xs: xs);
		xs:add(item: 4);
		local Int is n2: inspectReadOnly(xs: xs);
		Assert:areEqualInt(expected: 3, actual: n1);
		Assert:areEqualInt(expected: 4, actual: n2);
	}

	Function is testReadOnlyEscapingParamMovesMutableLocal(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'struct', Array]
	];
	local Function of <<Array of Int>> is leak(<<Array of Int>> is xs){
		return xs;
	}
	replace Function is init(Map of String is args){
		local Array of Int is xs: Array([1, 2]);
		local <<Array of Int>> is escaped: leak(xs: xs);
		xs:add(item: 3);
	}
}
''',
			expect: "Use of moved variable 'xs'"
		);
	}

	Function is testReadOnlyTemporaryBorrowRejectsMutationInSiblingCallback(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'struct', Array]
	];
	local Function is inspectWithHook(<<Array of Int>> is xs, Function is hook){
		local Int is n: xs:length();
		hook();
	}
	replace Function is init(Map of String is args){
		local Array of Int is xs: Array([1, 2]);
		inspectWithHook(xs: xs, hook: {
			xs:add(item: 3);
		});
	}
}
''',
			expect: "Cannot mutate 'xs' while it is borrowed read-only by 'inspectWithHook()'"
		);
	}
}

Class is SafetyBox{
	Int is v: 0;
	Function of Boolean is sameAs(SafetyBox is other){
		return v == other:v;
	}
}

Form is SafetyPoint{
	Int is x: 0;
	Int is y: 0;
}
