Class of SpecUnitTest is TestTransitiveUse{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'packages'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testTransitiveImportDoesNotLeakOutput(){
		Assert:compilerRejects(
			source: '''
Class is TransitiveUse{
	replace [String] is namespace: ['transitive', 'use'];

	replace [[String]] is using: [
		['transitive', 'dep', as TransitiveLib()]
	];

	replace Function is init(Map of String is args){
		local Int is t: triplify(4);
		Output:line(t as String);
	}
}
''',
			expect: "Members of 'Output' are callable only through an instance"
		);
	}
}
