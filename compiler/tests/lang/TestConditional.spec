#! SpecUnit sweep (from conditional_test.spec): Conditional (Part II) —
#! every conditional shape: 2-arg, 3-arg, 4-arg finally, guard clauses,
#! nesting, bare calls, value-yielding branches, and the scoped region.

Class of SpecUnitTest, SpecLintOverrides is TestConditional{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]]
	];

	replace [Str] is testGroup: ['lang', 'syntax'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	replace [LintOverride] is lintOverrides: [
		LintOverride(rule: LintRuleId:ENCOURAGE_INFIX_NOTATION, targets: [LintTarget:Member(name: 'testScopedRegion')])
	];

	## A guard clause: the branch returns from the method.
	Function of String is guard(Int is v){
		if { v < 0; } then {
			return 'negative';
		}
		return 'non-negative';
	}

	Function is testTwoArgPrimitive(){
		local Int is hits: 0;
		if { 1 > 0; } then {
			hits: hits + 1;
		}
		if { 1 > 2; } then {
			hits: hits + 10;
		}
		Assert:areEqualInt(1, hits);
	}

	Function is testThreeArgComposed(){
		local String is which: '';
		if { 5 > 3; } then {
			which: 'then';
		} else {
			which: 'else';
		}
		if { 1 > 3; } then {
			which: which . '!';
		} else {
			which: which . '2';
		}
		Assert:areEqualString('then2', which);
	}

	Function is testFinally(){
		local String is order: '';
		if { true; } then {
			order: 't';
		} else {
			order: 'e';
		} finally {
			order: order . 'f';
		}
		Assert:areEqualString('tf', order);
	}

	Function is testGuardClause(){
		local String is g1: guard(5);
		local String is g2: guard(-1);
		Assert:areEqualString('non-negative', g1);
		Assert:areEqualString('negative', g2);
	}

	Function is testNesting(){
		local String is nest: '';
		if { 1 < 2; } then {
			if { 2 < 3; } then {
				nest: 'deep';
			}
		}
		Assert:areEqualString('deep', nest);
	}

	Function is testBareCalls(){
		local Int is bareHits: 0;
		if { true; } then {
			bareHits: bareHits + 1;
		}
		Assert:areEqualInt(1, bareHits);
	}

	Function is testValueYield(){
		local String is picked: if(check: { 3 > 2 }, then: { 'big' }, else: { 'small' });
		local String is picked2: if(check: { 3 > 9 }, then: { picked . '!' }, else: { 'tiny' });
		Assert:areEqualString('big', picked);
		Assert:areEqualString('tiny', picked2);
	}

	Function is testScopedRegion(){
		local Int is scopedHits: 0;
		as: if(check: { 2 > 1; });
			scopedHits: scopedHits + 1;
		Assert:areEqualInt(1, scopedHits);
	}
}
