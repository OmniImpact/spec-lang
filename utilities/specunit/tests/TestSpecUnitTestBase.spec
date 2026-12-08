#! The first SpecUnit tests of the framework itself: the base class's
#! reflective defaults. name() defaults to the declaring class's own
#! name; description() defaults to the user-facing summary with the
#! test count. The class has exactly two test methods, so the
#! description is assertable verbatim.

Class of SpecUnitTest is TestSpecUnitTestBase{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['utilities', 'specunit'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testDefaultName(){
		Assert:areEqualString('TestSpecUnitTestBase', :name());
	}

	Function is testDefaultDescription(){
		Assert:areEqualString('Unit test: TestSpecUnitTestBase has 3 tests', :description());
		Assert:areEqualInt(30, :timeout());
		Assert:areEqualInt(30000, :timeoutMs());
	}

	Function is testGroupAndScopeFields(){
		Assert:areEqualInt(2, testGroup:length());
		Assert:areEqualString('utilities', testGroup:get(index: 0));
		Assert:areEqualString('specunit', testGroup:get(index: 1));
		Assert:areEqualInt(0, testScope:ordinal());
		Assert:areEqualString('SURFACE', testScope:name());
	}
}
