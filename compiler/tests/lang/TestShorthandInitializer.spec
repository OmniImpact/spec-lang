#! Unit tests for target-typed shorthand initializers `(...)`, primitive `init`,
#! and identity-return unwrapping in WrapperUnwrapPass.

Class of SpecUnitTest is TestShorthandInitializer{
	replace [String] is namespace: ['tests', 'lang'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'struct', Map],
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace List of Str is testGroup: ['lang', 'syntax'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	# Instance and held field initializers using shorthand.
	BoolEmitter is fieldEmitter: (true);
	Point2D is fieldPoint: (3, 4);
	Point2D is fieldDefault: ();
	held FlagBox is HELD_FLAG: (true);

	local Function of Int is identityInt(Int is v){
		return v;
	}

	local Function of FlagBox is makeFlag(Boolean is v){
		return (v);
	}

	local Function of Int is acceptPoint(Point2D is p: (7, 8)){
		return p:x + p:y;
	}

	Function is testSinglePositionalAndNamed(){
		local BoolEmitter is e1: (true);
		local BoolEmitter is e2: (initial: false);
		local BoolEmitter is e3: ();
		Assert:isTrue(e1:current());
		Assert:isFalse(e2:current());
		Assert:isFalse(e3:current());
		Assert:isTrue(fieldEmitter:current());
		Assert:isTrue(TestShorthandInitializer:HELD_FLAG:flag);
	}

	Function is testMultiPositionalAndZeroArg(){
		local Point2D is p1: (10, 20);
		local Point2D is p2: (y: 9, x: 2);
		local Point2D is p3: ();
		Assert:areEqualInt(30, p1:x + p1:y);
		Assert:areEqualInt(11, p2:x + p2:y);
		Assert:areEqualInt(0, p3:x + p3:y);
		Assert:areEqualInt(7, fieldPoint:x + fieldPoint:y);
		Assert:areEqualInt(0, fieldDefault:x + fieldDefault:y);
	}

	Function is testPrimitivesAndGrouping(){
		local Int is a: (1 + 2);
		local Int is b: ();
		local Int is c: (1 + 2);
		local Int is d: (1 + 2) * 3;
		local Int is e: ();
		local Boolean is f: (true);
		local Boolean is g: ();
		local Float is h: (2.5);
		Assert:areEqualInt(3, a);
		Assert:areEqualInt(0, b);
		Assert:areEqualInt(3, c);
		Assert:areEqualInt(9, d);
		Assert:areEqualInt(0, e);
		Assert:isTrue(f);
		Assert:isFalse(g);
		Assert:isTrue(h > 2.0 && h < 3.0);
		Assert:areEqualInt(42, identityInt(v: 42));
	}

	Function is testAssignReturnCallArgsAndCollections(){
		local FlagBox is fb: (false);
		Assert:isFalse(fb:flag);
		fb: (true);
		Assert:isTrue(fb:flag);

		# Return statement shorthand
		local FlagBox is fromRet: makeFlag(v: true);
		Assert:isTrue(fromRet:flag);

		# Parameter default and call argument shorthand
		Assert:areEqualInt(15, acceptPoint());
		Assert:areEqualInt(100, acceptPoint(p: (40, 60)));
		Assert:areEqualInt(25, acceptPoint(p: (x: 12, y: 13)));

		# Typed list and map literals
		local [FlagBox] is flags: [(true), (false)];
		Assert:isTrue(flags:get(index: 0):flag);
		Assert:isFalse(flags:get(index: 1):flag);

		local Map[String, FlagBox] is fmap: ['on': (true), 'off': (false)];
		Assert:isTrue(fmap:get(key: 'on', default: FlagBox()):flag);
		Assert:isFalse(fmap:get(key: 'off', default: FlagBox()):flag);
	}

	Function is testGenericsAndSameTypeGrouping(){
		local ValBox of Int is vb: (42);
		Assert:areEqualInt(42, vb:val);

		# Same-type parenthesized expression keeps the existing value
		local ValBox of Int is vb2: (vb);
		Assert:areEqualInt(42, vb2:val);

		local KeyVal[String, Int] is kv: ('port', 8080);
		Assert:areEqualString('port', kv:key);
		Assert:areEqualInt(8080, kv:val);
	}
}

Class is FlagBox{
	Boolean is flag: false;

	replace Function is init(Boolean is initial: false){
		flag: initial;
	}
}

Class of SpecLintOverrides is Point2D{
	merge [[String]] is using: [
		['base', 'lint', [LintOverride, LintRuleId, SpecLintOverrides]]
	];

	replace [LintOverride] is lintOverrides: [
		LintOverride(rule: LintRuleId:AUTO_INIT)
	];

	Int is x: 0;
	Int is y: 0;

	replace Function is init(Int is x: 0, Int is y: 0){
		:x: x;
		:y: y;
	}
}

Class is ValBox of T{
	T is val;

	replace Function is init(T is val){
		:val: val;
	}
}

Class is KeyVal[K, V]{
	K is key;
	V is val;

	replace Function is init(K is key, V is val){
		:key: key;
		:val: val;
	}
}
