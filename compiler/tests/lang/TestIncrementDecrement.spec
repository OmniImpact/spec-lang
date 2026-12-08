#! SpecUnit sweep (from increment_decrement_test.spec): increment and
#! decrement — postfix/prefix statements, expression return values,
#! while-loop iteration through Loops with ++/--, and field-access
#! increment and decrement.

Class of SpecUnitTest is TestIncrementDecrement{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'iterator']
	];

	replace [Str] is testGroup: ['lang', 'syntax'];
	replace TestScope is testScope: TestScope:SURFACE;

	local Int is count: 0;

	## Case 1: postfix and prefix statements modify the operand in place.
	Function is testPostfixPrefixStatements(){
		local Int is x: 10;
		x++;
		Assert:areEqualInt(11, x);
		x--;
		Assert:areEqualInt(10, x);
		++x;
		Assert:areEqualInt(11, x);
		--x;
		Assert:areEqualInt(10, x);
	}

	## Case 2: postfix returns the previous value; prefix returns the
	## updated value.
	Function is testExpressionSemantics(){
		local Int is y: 5;
		local Int is valPostInc: y++;
		Assert:areEqualInt(5, valPostInc);
		Assert:areEqualInt(6, y);

		local Int is valPreInc: ++y;
		Assert:areEqualInt(7, valPreInc);
		Assert:areEqualInt(7, y);

		local Int is valPostDec: y--;
		Assert:areEqualInt(7, valPostDec);
		Assert:areEqualInt(6, y);

		local Int is valPreDec: --y;
		Assert:areEqualInt(5, valPreDec);
		Assert:areEqualInt(5, y);
	}

	## Case 3: while-loop iteration with increment.
	Function is testWhileLoopWithIncrement(){
		local Int is sum: 0;
		local Int is i: 0;
		while { i < 5 } {
			sum: sum + i;
			i++;
		}
		Assert:areEqualInt(10, sum);
	}

	## Case 4: while loop with decrement.
	Function is testWhileLoopWithDecrement(){
		local Int is steps: 0;
		local Int is n: 5;
		while { n > 0 } {
			steps++;
			n--;
		}
		Assert:areEqualInt(5, steps);
	}

	## Case 5: field access increment and decrement.
	Function is testFieldIncrementDecrement(){
		count: 42;
		count++;
		Assert:areEqualInt(43, count);
		count--;
		Assert:areEqualInt(42, count);
	}
}
