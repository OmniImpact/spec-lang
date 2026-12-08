Class of SpecUnitTest is TestNegativeReceivers{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testOwnNameReceiverInsideClass(){
		Assert:compilerRejects(
			source: '''
Class is N1SelfRead{
	local Int is count: 5;
	Function of Int is bump(){ return :count + 1; }
	replace Function is init(Map of String is args){
		local Int is v: N1SelfRead:bump();
	}
}
''',
			expect: "through the class name inside 'N1SelfRead' itself; use :"
		);
	}

	Function is testUndefinedBareCall(){
		Assert:compilerRejects(
			source: '''
Class is N2UndefinedBare{
	replace Function is init(Map of String is args){
		nope();
	}
}
''',
			expect: "Undefined function 'nope' on class 'N2UndefinedBare'"
		);
	}

	Function is testAmbiguousBareCollision(){
		Assert:compilerRejects(
			source: '''
Class is N3Collision{
	replace [[String]] is using: [
		['base', 'math', as Math()]
	];
	Function of Int is round(){ return 1; }
	replace Function is init(Map of String is args){
		round();
	}
}
''',
			expect: 'provided by the enclosing class and Math; qualify the call'
		);
	}

	Function is testInitOnInstanceReceiver(){
		Assert:compilerRejects(
			source: '''
Class is N10InitOnInstance{
	replace Function is init(Map of String is args){
		local N10InitOnInstance is again: N10InitOnInstance:init();
		again:init();
	}
}
''',
			expect: "'init' is construct-only"
		);
	}

	Function is testFieldThroughClassPrefix(){
		Assert:compilerRejects(
			source: '''
Class is Target{
	Int is n: 5;
}
Class is N11PrefixField{
	replace Function is init(Map of String is args){
		local Int is x: Target:n;
	}
}
''',
			expect: 'Fields are not reachable through the class-name prefix'
		);
	}

	Function is testColonReceiverExcludesMergedScope(){
		Assert:compilerRejects(
			source: '''
Class is N12NoMergedOnColon{
	replace [[String]] is using: [
		['base', 'math', as Math()]
	];
	replace Function is init(Map of String is args){
		local Int is x: :round(value: 1.5);
	}
}
''',
			expect: "Undefined function 'round' on class 'N12NoMergedOnColon'"
		);
	}

	Function is testMagicSelfRemoved(){
		Assert:compilerRejects(
			source: '''
Class is N13NoMagicSelf{
	replace Function is init(Map of String is args){
		local N13NoMagicSelf is x: self;
	}
}
''',
			expect: "Undefined identifier 'self'"
		);
	}
}
