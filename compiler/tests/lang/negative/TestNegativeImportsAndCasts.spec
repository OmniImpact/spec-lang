Class of SpecUnitTest is TestNegativeImportsAndCasts{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testTypeImportNonInitMember(){
		Assert:compilerRejects(
			source: '''
Class is N4{
	replace [[String]] is using: [
		['base', 'math', Math]
	];
	replace Function is init(Map of String is args){
		Math:abs(-1);
	}
}
''',
			expect: "Members of 'Math' are callable only through an instance"
		);
	}

	Function is testDuplicateAsImport(){
		Assert:compilerRejects(
			source: '''
Class is N5{
	replace [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'math', as Math()]
	];
	replace Function is init(Map of String is args){}
}
''',
			expect: "instance-imports 'Math' more than once"
		);
	}

	Function is testNonLiteralAsArgument(){
		Assert:compilerRejects(
			source: '''
Class is N7{
	local Int is seed: 3;
	replace [[String]] is using: [
		['base', 'math', as Math(seed)]
	];
	replace Function is init(Map of String is args){}
}
''',
			expect: 'must be direct literal values'
		);
	}

	Function is testCannotAsImportEnum(){
		Assert:compilerRejects(
			source: '''
Class is N8{
	replace [[String]] is using: [
		['base', 'compiler', 'ast', as MemberKind()]
	];
	replace Function is init(Map of String is args){}
}
''',
			expect: "Cannot instance-import enum 'MemberKind'"
		);
	}

	Function is testInnerImportDoesNotLeak(){
		Assert:compilerRejects(
			source: '''
Class is N27{
	Class is Inner{
		replace [[String]] is using: [
			['base', 'math', as Math()]
		];
		replace Function is init(){}
	}
	replace Function is init(Map of String is args){
		floor(value: 2.7);
	}
}
''',
			expect: "Undefined function 'floor' on class 'N27'"
		);
	}

	Function is testCastBetweenUnrelatedClasses(){
		Assert:compilerRejects(
			source: '''
Class is Dog{}
Class is Cat{}
Class is App{
	replace Function is init(Map of String is args){
		local Cat is c: Cat:init();
		local Dog is d: c as Dog;
	}
}
''',
			expect: "Cannot cast 'Cat' to unrelated class 'Dog'"
		);
	}

	Function is testChainedAsCastsRejected(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace Function is init(Map of String is args){
		local Float is f: 4 as Int as Float;
	}
}
''',
			expect: "Chained 'as' casts are not supported"
		);
	}
}
