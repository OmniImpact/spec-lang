#! specunit: suite

Class of SpecUnitTest is TestPhaseBFeatures {
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['compiler', 'lang'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	held Function of Int is sumEvenUpTo(Int is n){
		local Int is total: 0;
		local Int is i: 0;
		while { i <= n } {
			if { (i % 2) == 0 } then {
				total: total + i;
			}
			i: i + 1;
		}
		return total;
	}

	held Function of String is classifyNumber(Int is n){
		local Int is evenSum: TestPhaseBFeatures:sumEvenUpTo(n: n);
		return match [
			{ evenSum == 0 }: { 'zero' },
			{ evenSum < 10 }: { 'small' },
			else: { 'large' }
		];
	}

	## Verifies B1: held functions can use if/else, match, while, times, and sibling held calls.
	Function is testHeldControlFlow(){
		Assert:areEqualInt(30, TestPhaseBFeatures:sumEvenUpTo(n: 10));
		Assert:areEqualString('zero', TestPhaseBFeatures:classifyNumber(n: 0));
		Assert:areEqualString('small', TestPhaseBFeatures:classifyNumber(n: 4));
		Assert:areEqualString('large', TestPhaseBFeatures:classifyNumber(n: 10));
	}

	## Verifies B2: breakLoop() and continueLoop() in while, times, range, and nested loops.
	Function is testBreakAndContinueInLoops(){
		# while with continueLoop and breakLoop
		local Int is i: 0;
		local Int is sumWhile: 0;
		while { i < 20 } {
			i: i + 1;
			if { (i % 2) == 1 } then { continueLoop(); }
			if { i > 10 } then { breakLoop(); }
			sumWhile: sumWhile + i;
		}
		Assert:areEqualInt(30, sumWhile);

		# times with continueLoop (verifies idx still increments!) and breakLoop
		local Int is sumTimes: 0;
		times 10 { (Int is idx)
			if { idx == 2 || idx == 4 } then { continueLoop(); }
			if { idx == 6 } then { breakLoop(); }
			sumTimes: sumTimes + idx;
		}
		# 0 + 1 + 3 + 5 = 9
		Assert:areEqualInt(9, sumTimes);

		# range with continueLoop and breakLoop
		local Int is sumRange: 0;
		range 1 10 { (Int is r)
			if { r == 3 } then { continueLoop(); }
			if { r == 6 } then { breakLoop(); }
			sumRange: sumRange + r;
		}
		# 1 + 2 + 4 + 5 = 12
		Assert:areEqualInt(12, sumRange);

		# Nested loops: inner breakLoop only exits inner loop
		local Int is outerHits: 0;
		local Int is innerHits: 0;
		times 4 { (Int is o)
			outerHits: outerHits + 1;
			times 5 { (Int is j)
				if { j == 2 } then { breakLoop(); }
				innerHits: innerHits + 1;
			}
		}
		Assert:areEqualInt(4, outerHits);
		Assert:areEqualInt(8, innerHits);
	}
}
