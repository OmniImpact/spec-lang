Class of SpecUnitTest is TestNegativeNarrowingAndLoopExit{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Wraps [body] in an `init` with an `Animal` parameter `a` and a `Dog`-typed `d` fixture.
	local Function of String is app(String is body){
		return ```
Class is Animal{
	Function of String is kind(){ 'animal' }
}
Class of Animal is Dog{
	Function of String is bark(){ 'woof' }
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];
	replace Function is init(Map of String is args){
		local Animal is a: Dog();
		local Boolean is flag: args:length() == 0;
{{body}}
	}
}
```;
	}

	Function is testMemberOfSubclassWithoutNarrowing(){
		Assert:compilerRejects(
			source: app(body: '''
		local String is s: a:bark();
'''),
			expect: 'bark'
		);
	}

	Function is testNarrowingDoesNotLeakPastIf(){
		Assert:compilerRejects(
			source: app(body: '''
		if { a is Dog } then {
			local String is ok: a:bark();
		}
		local String is s: a:bark();
'''),
			expect: 'bark'
		);
	}

	Function is testNarrowingDoesNotApplyToElseBranch(){
		Assert:compilerRejects(
			source: app(body: '''
		if { a is Dog } then {
			local String is ok: a:bark();
		} else {
			local String is s: a:bark();
		}
'''),
			expect: 'bark'
		);
	}

	Function is testOrConditionDoesNotNarrow(){
		Assert:compilerRejects(
			source: app(body: '''
		if { a is Dog || flag } then {
			local String is s: a:bark();
		}
'''),
			expect: 'bark'
		);
	}

	Function is testNegatedConditionDoesNotNarrowThenBranch(){
		Assert:compilerRejects(
			source: app(body: '''
		if { !(a is Dog) } then {
			local String is s: a:bark();
		}
'''),
			expect: 'bark'
		);
	}

	Function is testNarrowingInvalidatedByReassignment(){
		Assert:compilerRejects(
			source: app(body: '''
		if { a is Dog } then {
			a: Animal();
			local String is s: a:bark();
		}
'''),
			expect: 'bark'
		);
	}

	Function is testBreakLoopOutsideLoop(){
		Assert:compilerRejects(
			source: app(body: '''
		breakLoop();
'''),
			expect: "Cannot call 'breakLoop()' outside of a loop."
		);
	}

	Function is testContinueLoopOutsideLoop(){
		Assert:compilerRejects(
			source: app(body: '''
		continueLoop();
'''),
			expect: "Cannot call 'continueLoop()' outside of a loop."
		);
	}

	Function is testBreakLoopInsideConditionalOnly(){
		Assert:compilerRejects(
			source: app(body: '''
		if { flag } then {
			breakLoop();
		}
'''),
			expect: "Cannot call 'breakLoop()' outside of a loop."
		);
	}
}
