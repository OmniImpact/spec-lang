#! End-to-end tests for `as Function` infix calls, dual parenthesized/infix syntax,
#! continuation labels (`else`, `else if`, `finally`, custom labels), and generalized
#! zero-closure structural inlining for cross-file `as Function` providers.

Class of SpecUnitTest, SpecLintOverrides is TestInfixFunctions{
	replace [String] is namespace: ['test', 'infix'];

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]],
		['base', 'struct', Array],
		['test', 'infix', as CustomInfixDsl()]
	];

	replace [Str] is testGroup: ['lang', 'syntax'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	replace [LintOverride] is lintOverrides: [
		LintOverride(rule: LintRuleId:ENCOURAGE_INFIX_NOTATION, targets: [LintTarget:Member(name: 'testIfExpressionAndDualSyntax')])
	];

	Function is testIfElseAndChainedElseIf(){
		local Int is a: 3;
		local Int is b: 7;
		local String is branch: '';

		if { a < b } {
			branch: 'less';
		} else {
			branch: 'ge';
		}
		Assert:areEqualString('less', branch);

		local Int is score: 75;
		local String is grade: '';
		if { score >= 90 } {
			grade: 'A';
		} else if { score >= 70 } {
			grade: 'B';
		} else {
			grade: 'C';
		}
		Assert:areEqualString('B', grade);

		local Int is finRan: 0;
		if { a > b } {
			finRan: 10;
		} else {
			finRan: 20;
		} finally {
			finRan: finRan + 5;
		}
		Assert:areEqualInt(25, finRan);
	}

	Function is testIfExpressionAndDualSyntax(){
		local Int is a: 10;
		local Int is b: 20;
		local Int is picked: if { a < b } { 100 } else { 200 };
		Assert:areEqualInt(100, picked);

		# Dual syntax: normal parenthesized calls remain valid alongside infix calls.
		local Int is dual: 0;
		if({ a < b }, { dual: dual + 1; });
		if { a < b } {
			dual: dual + 2;
		}
		Assert:areEqualInt(3, dual);
	}

	Function is testUnlessAndLoopInfixes(){
		local Int is u: 0;
		unless { false } {
			u: 42;
		} else {
			u: 99;
		}
		Assert:areEqualInt(42, u);

		local Int is w: 0;
		while { w < 4 } {
			w: w + 1;
		}
		Assert:areEqualInt(4, w);

		local Int is rep: 0;
		repeat 5 {
			rep: rep + 2;
		}
		Assert:areEqualInt(10, rep);

		local Int is tSum: 0;
		times 4 { (Int is i)
			if { i >= 0 } {
				tSum: tSum + i;
			}
		}
		Assert:areEqualInt(6, tSum);

		local Int is rSum: 0;
		range 2 5 { (Int is i)
			rSum: rSum + i;
		}
		Assert:areEqualInt(9, rSum);

		local Int is dSum: 0;
		downto 3 1 { (Int is i)
			dSum: dSum + i;
		}
		Assert:areEqualInt(6, dSum);

		# Block with typed parameter and explicit `of Ret` return type.
		local Function[Int, Boolean] is isEven: { (Int is n) of Boolean
			(n % 2) == 0
		};
		Assert:isTrue(isEven(4));
		Assert:isFalse(isEven(5));

		# Disambiguation: parenthesized expressions inside 0-param `{ ... }` stay expressions.
		local Int is x: 3;
		local Int is y: 3;
		local Function of Int is calc: { (x + y) * 2 };
		local Function of Boolean is eq: { (x is y) };
		Assert:areEqualInt(12, calc());
		Assert:isTrue(eq());
	}

	Function is testCustomAsFunctionInfixAndBlockInlining(){
		# Greedy infix with parenthesized arithmetic + dual normal call syntax.
		local Int is s1: addPair (10 - 3) 5;
		local Int is s2: addPair(a: 10, b: 20);
		Assert:areEqualInt(12, s1);
		Assert:areEqualInt(30, s2);

		# Generalized zero-closure structural inlining mutating an outer local.
		local Int is hits: 0;
		runTwice {
			hits: hits + 3;
		}
		Assert:areEqualInt(6, hits);

		# Custom continuation label (`fallback`) on a user-defined `as Function`.
		local String is out: '';
		withFallback false {
			out: 'primary';
		} fallback {
			out: 'fallback';
		}
		Assert:areEqualString('fallback', out);
	}

	Function is testInfixMatchAndExtendedLoops(){
		# Chained else-if with explicit `then`
		local Int is x: 2;
		local String is lbl: '';
		if { x == 1 } then {
			lbl: 'one';
		} else if { x == 2 } then {
			lbl: 'two';
		} else {
			lbl: 'other';
		}
		Assert:areEqualString('two', lbl);

		# Statement-position infix match with `when` (String subject)
		local String is color: 'green';
		local String is hit: '';
		match color when [
			'red': { hit: 'a'; },
			'green': { hit: 'b'; },
			else: { hit: 'c'; }
		]
		Assert:areEqualString('b', hit);

		# Expression-position infix match with `when` and `default`
		local String is res: match 'unknown' when [
			'red': { 'one' },
			'green': { 'two' }
		] default { 'fallback' };
		Assert:areEqualString('fallback', res);

		# Predicate infix match
		local String is pred: '';
		match [
			{ x > 10 }: { pred: 'big'; },
			{ x == 2 }: { pred: 'exact'; },
			else: { pred: 'other'; }
		]
		Assert:areEqualString('exact', pred);

		# Infix rangeStep
		local Int is rsSum: 0;
		rangeStep 0 10 2 { (Int is i)
			rsSum: rsSum + i;
		}
		Assert:areEqualInt(20, rsSum);

		# Infix each
		local [String] is words: ['a', 'b', 'c'];
		local Array of String is joinedParts: Array();
		each words { (String is w)
			joinedParts:add(item: w);
		}
		Assert:areEqualString('abc', joinedParts:join(separator: ''));

		# Infix forever
		local Int is fCount: 0;
		forever { () of Boolean
			fCount: fCount + 1;
			return fCount < 3;
		}
		Assert:areEqualInt(3, fCount);
	}
}
