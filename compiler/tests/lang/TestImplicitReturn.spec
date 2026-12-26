#! specunit: suite

Enum is ImpTri {
	ONE,
	TWO,
	THREE
}

Class of SpecUnitTest is TestImplicitReturn{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['lang', 'syntax'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function of Int is add(Int is a, Int is b){
		a + b;
	}

	Function of String is describe(Int is n){
		if { n > 0 } then { 'positive' } else { 'non-positive' }
	}

	## Match-as-sole-return subjects: three variants so the `else`-bearing
	## form stays non-exhaustive and the bare form stays exhaustive.
	Function of String is pickWithElse(ImpTri is t){
		match t when [
			ImpTri:ONE: { return 'one'; },
			ImpTri:TWO: { return 'two'; },
			else: { return 'three'; }
		]
	}

	## Exhaustive match without `else` as the sole return path — total by
	## coverage; the return-flow checker must accept it without a default.
	Function of String is pickExhaustive(ImpTri is t){
		match t when [
			ImpTri:ONE: { return 'one'; },
			ImpTri:TWO: { return 'two'; },
			ImpTri:THREE: { return 'three'; }
		]
	}

	Function of Int is withEarlierReturn(Int is n){
		if { n < 0 } then {
			return -1;
		}
		n * 2;
	}

	Function is voidTrailingExpr(){
		local Int is x: 1;
		x + 2;
	}

	Function is testMethodImplicitReturn(){
		Assert:areEqualInt(7, add(a: 3, b: 4));
		Assert:areEqualString('positive', describe(n: 5));
		Assert:areEqualString('non-positive', describe(n: 0));
		Assert:areEqualInt(-1, withEarlierReturn(n: -3));
		Assert:areEqualInt(10, withEarlierReturn(n: 5));
		voidTrailingExpr();
	}

	Function is testMatchImplicitReturn(){
		Assert:areEqualString('one', pickWithElse(t: ImpTri:ONE));
		Assert:areEqualString('three', pickWithElse(t: ImpTri:THREE));
		Assert:areEqualString('two', pickExhaustive(t: ImpTri:TWO));
		Assert:areEqualString('three', pickExhaustive(t: ImpTri:THREE));
	}

	Function is testClosureImplicitReturn(){
		local Function of Int is dbl: local Function of Int(Int is x){
			x * 2;
		};
		local Function of String is wrap: local Function of String(String is s){
			"[{{s}}]";
		};
		Assert:areEqualInt(12, dbl(6));
		Assert:areEqualString('[hi]', wrap('hi'));
	}
}
