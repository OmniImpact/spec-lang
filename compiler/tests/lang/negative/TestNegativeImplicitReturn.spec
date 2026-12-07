Class of SpecUnitTest is TestNegativeImplicitReturn{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]]
	];

	Function is testImplicitReturnWrongType(){
		Assert:compilerRejects(
			source: '''
Class is BadImplicitReturn{
	Function of Int is wrongType(){
		'not an int';
	}

	replace Function is init(){
	}
}
''',
			expect: "Implicit return value in 'BadImplicitReturn:wrongType' has type 'String', expected 'Int'"
		);
	}
}
