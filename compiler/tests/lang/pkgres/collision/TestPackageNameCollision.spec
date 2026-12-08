#! specunit: suite

Class of SpecUnitTest is TestPackageNameCollision{
	replace [String] is namespace: ['test', 'lang', 'pkgres', 'collision'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Introspection()],
		['test', 'lang', 'pkgres', 'collision', 'alpha', [AlphaUser, SharedWidget as AlphaWidget]],
		['test', 'lang', 'pkgres', 'collision', 'beta', [BetaUser, SharedWidgetUser, SharedWidget as BetaWidget]]
	];

	replace [Str] is testGroup: ['lang', 'packages'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testSameShortNameInDifferentPackages(){
		local AlphaUser is au: ();
		local BetaUser is bu: ();
		Assert:areEqualInt(42, au:run());
		Assert:areEqualString('second', bu:run());
	}

	Function is testCrossNamespaceSameNameInheritance(){
		local SharedWidgetUser is su: ();
		Assert:areEqualString('alpha:stitch:7', su:runSummary());
		Assert:areEqualString('beta', su:runTag());
	}

	Function is testUsingTypeAliasesAndReflectionDisambiguation(){
		local AlphaWidget is aw: (label: 'hi');
		local BetaWidget is bw: (label: 'stitch', count: 7);
		Assert:areEqualString('alpha:hi', aw:greet());
		Assert:areEqualString('base', aw:tag());
		Assert:areEqualString('alpha:stitch:7', bw:summary());
		Assert:areEqualString('beta', bw:tag());
		Assert:areEqualString('SharedWidget', Introspection:typeIdentity(obj: aw));
		Assert:areEqualString('SharedWidget', Introspection:typeIdentity(obj: bw));
		Assert:areEqualString('test:lang:pkgres:collision:alpha:SharedWidget', Introspection:fullTypeName(obj: aw));
		Assert:areEqualString('test:lang:pkgres:collision:beta:SharedWidget', Introspection:fullTypeName(obj: bw));
		Assert:isTrue(Introspection:hasField(obj: bw, name: 'count'));
		Assert:isFalse(Introspection:hasField(obj: aw, name: 'count'));
		Assert:isTrue(Introspection:extendsClass(
			className: 'test:lang:pkgres:collision:beta:SharedWidget',
			baseName: 'test:lang:pkgres:collision:alpha:SharedWidget'
		));
		Assert:isFalse(Introspection:extendsClass(
			className: 'test:lang:pkgres:collision:alpha:SharedWidget',
			baseName: 'test:lang:pkgres:collision:beta:SharedWidget'
		));
	}
}
