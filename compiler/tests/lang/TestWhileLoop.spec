#! SpecUnit sweep (from while_loop_test.spec): the constructed Loops
#! surface — scoped loop variables with named arguments, positional
#! function-block shorthand, mixed scope (reading outer locals, mutating
#! outer collections and Maps), nested scoped loops, outer-state-only
#! loops, and Map mutations from the iterate closure.

Class of SpecUnitTest is TestWhileLoop{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'iterator'],
		['base', 'sys', as Output()]
	];

	replace List of Str is testGroup: ['lang', 'syntax'];
	replace TestScope is testScope: TestScope:SURFACE;

	# Case 1: While loop with local variables and auto-return
	Function is testScopedVarsNamedArgs(){
		local Int is sum1: 0;
		local Int is i: 0;
		local Int is max: 10;
		while { i < max } {
			sum1: sum1 + i;
			i++;
		}
		Assert:areEqualInt(45, sum1);
	}

	# Case 2: Positional arguments with function block shorthand
	Function is testPositionalShorthand(){
		local Int is prod2: 1;
		local Int is n: 1;
		local Int is limit: 6;
		while { n < limit } {
			prod2: prod2 * n;
			n: n + 1;
		}
		Assert:areEqualInt(120, prod2);
	}

	# Case 3: Mixed scope - reading and mutating outer collections and variables
	Function is testMixedScopeCollection(){
		local Array of Int is collected: Array();
		local Int is outerMultiplier: 3;
		local Int is idx: 1;
		local Int is total: 5;
		while { idx <= total } {
			collected:add(item: idx * outerMultiplier);
			idx: idx + 1;
		}
		Assert:isTrue(collected:length() == 5 && collected:get(index: 0, default: 0) == 3 && collected:get(index: 4, default: 0) == 15);
	}

	# Case 4: Nested while loops
	# row 0: 0+1+2+3 = 6, row 1: 10+11+12+13 = 46, row 2: 20+21+22+23 = 86
	Function is testNestedScopedLoops(){
		local Int is gridSum: 0;
		local Int is row: 0;
		local Int is rowCount: 3;
		while { row < rowCount } {
			local Int is col: 0;
			local Int is colCount: 4;
			while { col < colCount } {
				gridSum: gridSum + (row * 10 + col);
				col: col + 1;
			}
			row: row + 1;
		}
		Assert:areEqualInt(138, gridSum);
	}

	# Case 5: While loop without extra locals (outer state only)
	Function is testOuterStateOnly(){
		local Int is countdown: 5;
		local Int is steps: 0;
		while { countdown > 0 } {
			countdown: countdown - 1;
			steps: steps + 1;
		}
		Assert:isTrue(countdown == 0 && steps == 5);
	}

	# Case 6: Mixed scope Map mutations
	Function is testMapMutations(){
		local Map of String is counts: Map();
		local Int is k: 0;
		local Int is kMax: 4;
		while { k < kMax } {
			local String is keyName: 'item_' . k;
			counts:set(key: keyName, value: '' . (k * 100));
			k: k + 1;
		}
		Assert:isTrue(counts:length() == 4 && counts:getInt(key: 'item_0', default: -1) == 0 && counts:getInt(key: 'item_3', default: -1) == 300);
	}
}
