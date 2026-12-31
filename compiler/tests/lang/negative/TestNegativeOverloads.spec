Class of SpecUnitTest is TestNegativeOverloads{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testIdenticalSignaturesDuplicate(){
		Assert:compilerRejects(
			source: '''
Class is N12Identical{
	Function of Int is f(Int is v){ return v; }
	Function of Int is f(Int is v){ return v + 1; }
	replace Function is init(Map of String is args){}
}
''',
			expect: 'declare identical signatures'
		);
	}

	Function is testAmbiguousPositionalCall(){
		Assert:compilerRejects(
			source: '''
Class is N13Ambiguous{
	Function of Int is f(Int is a){ return a; }
	Function of Int is f(Int is b){ return b; }
	replace Function is init(Map of String is args){
		local Int is x: f(1);
	}
}
''',
			expect: 'the arguments match multiple overloads; use named arguments'
		);
	}

	Function is testNoExactMatchForAny(){
		Assert:compilerRejects(
			source: '''
Class is N14NoExact{
	Function of Int is f(Int is v){ return v; }
	Function of Float is f(Float is v){ return v; }
	replace Function is init(Map of String is args){
		local Any is anything: 1;
		local Int is x: f(anything);
	}
}
''',
			expect: "No exact overload of 'N14NoExact.f' for (Any)"
		);
	}

	Function is testMixedArgsRejectsDefaults(){
		Assert:compilerRejects(
			source: '''
Class is N15MixedDefault{
	Function of Int is f(Int is a, Int is b, Int is c: 3){ return a + b + c; }
	replace Function is init(Map of String is args){
		local Int is x: f(1, b: 2);
	}
}
''',
			expect: 'matches the mixed arguments'
		);
	}

	Function is testMixedArgsRejectsWrongType(){
		Assert:compilerRejects(
			source: '''
Class is N15MixedType{
	Function of Int is f(Int is a, String is b){ return a; }
	replace Function is init(Map of String is args){
		local Int is x: f('nope', b: 'ok');
	}
}
''',
			expect: 'matches the mixed arguments'
		);
	}

	Function is testMixedArgsRejectsDuplicateNamed(){
		Assert:compilerRejects(
			source: '''
Class is N15MixedDup{
	Function of Int is f(Int is a, Int is b){ return a + b; }
	replace Function is init(Map of String is args){
		local Int is x: f(1, b: 2, b: 3);
	}
}
''',
			expect: 'Duplicate named argument'
		);
	}

	Function is testCannotReplaceOverloadedMethod(){
		Assert:compilerRejects(
			source: '''
Class is N16Parent{
	Function of Int is f(Int is v){ return v; }
	Function of String is f(String is v){ return v; }
	replace Function is init(Map of String is args){}
}
Class of N16Parent is N16Child{
	replace Function of Int is f(Int is v){ return v; }
	replace Function is init(Map of String is args){}
}
''',
			expect: 'Cannot replace or merge an overloaded method'
		);
	}

	Function is testMergeRequirements(){
		Assert:compilerRejects(
			source: '''
Class is MergeBase{
	replace Function of Int is signal(){ return 1; }
	local Int is count: 1;
}
Class of MergeBase is MergeChild{
	merge Function of Int is signal(){ return 2; }
	merge Int is count: 2;
	merge Function is orphan(){ (); }
}
Class is App{
	replace Function is init(Map of String is args){}
}
''',
			expect: 'must contain a forward statement'
		);
	}

	Function is testMergeFunctionValidation(){
		Assert:compilerRejects(
			source: '''
Class is FwdBase{
	replace Function of Int is double(Int is n){ return n * 2; }
}
Class of FwdBase is FwdChild{
	merge Function of Int is double(Int is n){
		(n: 'not-a-number');
	}
}
Class is App{
	replace Function is init(Map of String is args){}
}
''',
			expect: "cannot assign 'String' to 'Int'"
		);
	}
}
