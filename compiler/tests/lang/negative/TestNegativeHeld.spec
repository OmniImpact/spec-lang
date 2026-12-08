Class of SpecUnitTest is TestNegativeHeld{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testHeldMembersReadOnly(){
		Assert:compilerRejects(
			source: '''
Class is N30Walls{
	held String is label: 'wall';
	replace Function is init(){
		N30Walls:label: 'mutated';
	}
}
''',
			expect: 'is read-only: held members are class-scoped single copies'
		);
	}

	Function is testHeldCannotBeReplaced(){
		Assert:compilerRejects(
			source: '''
Class is N30Base{
	held String is label: 'base';
}
Class of N30Base is N30Child{
	held replace String is label: 'sub';
}
Class is App{ replace Function is init(Map of String is args){} }
''',
			expect: "combines 'held' with 'replace'/'merge'"
		);
	}

	Function is testSelfInsideHeldInitializer(){
		Assert:compilerRejects(
			source: '''
Class is N30Self{
	held String is label: 'seed';
	held String is fromSelf: :label;
	replace Function is init(Map of String is args){}
}
''',
			expect: "':' is not available"
		);
	}

	Function is testSameClassHeldCycle(){
		Assert:compilerRejects(
			source: '''
Class is N30Cycle{
	held String is a: N30Cycle:b . '!';
	held String is b: 'seed';
	replace Function is init(Map of String is args){}
}
''',
			expect: 'of the same class; the once-guards would deadlock'
		);
	}

	Function is testHeldInstanceReceiverStrictness(){
		Assert:compilerRejects(
			source: '''
Class is Target{
	held String is label: 'target';
}
Class is Probe{
	replace Function is init(Target is t){
		local String is s: t:label;
	}
}
''',
			expect: 'reach it through the class name, not an instance'
		);
	}

	Function is testHeldFunctionsDoNotOverload(){
		Assert:compilerRejects(
			source: '''
Class is N31Fn{
	held Function of Int is twice(Int is a){ return a * 2; }
	held Function of Int is twice(Int is a, Int is b){ return a + b; }
	replace Function is init(Map of String is args){}
}
''',
			expect: 'held functions do not overload'
		);
	}

	Function is testHeldFunctionNoSelf(){
		Assert:compilerRejects(
			source: '''
Class is N31NoSelf{
	held Int is scale: 2;
	held Function of Int is usesSelf(){
		return :scale;
	}
	replace Function is init(Map of String is args){}
}
''',
			expect: "A held member body has no instance: ':' is not available"
		);
	}

	Function is testHeldResolverSignature(){
		Assert:compilerRejects(
			source: '''
Class is N32Bad{
	held Function of Int is resolveHeld(String is name, Function of String is missing){
		return 1;
	}
	replace Function is init(Map of String is args){}
}
''',
			expect: "must be declared exactly 'held Function of <T> is resolveHeld(String is name, Function of <T> is missing)'"
		);
	}

	Function is testHeldResolverSelfLoop(){
		Assert:compilerRejects(
			source: '''
Class is N32Loop{
	held Function of Int is resolveHeld(String is name, Function of Int is missing){
		return N32Loop:neverDeclared;
	}
	replace Function is init(Map of String is args){}
}
''',
			expect: 'The resolution hook cannot resolve through its own class prefix'
		);
	}
}
