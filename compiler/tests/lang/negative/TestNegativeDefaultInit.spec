Class of SpecUnitTest is TestNegativeDefaultInit{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testMissingRequiredFieldInDefaultInit(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace Function is init(Map of String is args){
		local ReqBox is b: ReqBox(titel: 'typo');
	}
}

Class is ReqBox{
	String is title;
}
''',
			expect: 'has no default value and is not assigned'
		);
	}

	Function is testWrongTypeForRequiredFieldInDefaultInit(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace Function is init(Map of String is args){
		local ReqBox is b: ReqBox(title: 123);
	}
}

Class is ReqBox{
	String is title;
}
''',
			expect: 'has no default value and is not assigned'
		);
	}

	Function is testEmptyReplaceInitBlocksNamedArgs(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace Function is init(Map of String is args){
		local SealedBox is b: SealedBox(x: 1);
	}
}

Class is SealedBox{
	Int is x: 0;

	replace Function is init(){
	}
}
''',
			expect: 'No signature of'
		);
	}
}
