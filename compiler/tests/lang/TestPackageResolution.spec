#! SpecUnit sweep (from package_resolution_test.spec): array-form using
#! with a bare class terminator discovered against the input-directory
#! scan root.

Class of SpecUnitTest is TestPackageResolution{

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['pkgres', 'widget', Widget]
	];

	replace List of Str is testGroup: ['lang', 'packages'];
	replace TestScope is testScope: TestScope:SURFACE;

	## The array-form using resolved the class from the package tree:
	## construct it and dispatch into the imported file's method.
	Function is testArrayFormUsingResolution(){
		local Widget is w: ();
		local String is msg: w:speak();
		Assert:areEqualString('widget online', msg);
	}
}
