#! specunit: suite

Class of SpecUnitTest is TestPhaseDFeatures {
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['compiler', 'lang'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function of T is identity[T](T is value){
		return value;
	}

	Function of T is pickFirst[T](T is a, T is b, Boolean is useFirst){
		return if({ useFirst }, { a }, { b });
	}

	## Verifies D1: explicit method-level generics across primitives and reference types.
	Function is testMethodGenerics(){
		Assert:areEqualInt(42, identity(value: 42));
		Assert:areEqualString('hello', identity(value: 'hello'));
		local PhaseDItem is it: (label: 'widget', weight: 7);
		local PhaseDItem is out: identity(value: it);
		Assert:areEqualString('widget', out:label);
		Assert:areEqualInt(7, out:weight);

		Assert:areEqualInt(10, pickFirst(a: 10, b: 20, useFirst: true));
		Assert:areEqualString('second', pickFirst(a: 'first', b: 'second', useFirst: false));
	}

	## Verifies D2: generic Loops:each over [Int], [String], and [Class] with breakLoop/continueLoop.
	Function is testGenericLoopsEach(){
		local [Int] is nums: [1, 2, 3, 4, 5, 6];
		local Int is sum: 0;
		each nums { (Int is n)
			if { n == 2 } then { continueLoop(); }
			if { n == 5 } then { breakLoop(); }
			sum: sum + n;
		}
		# 1 + 3 + 4 = 8
		Assert:areEqualInt(8, sum);

		local [String] is words: ['a', 'b', 'c'];
		local Int is charCount: 0;
		each words { (String is w)
			charCount: charCount + w:length();
		}
		Assert:areEqualInt(3, charCount);

		local [PhaseDItem] is items: [
			PhaseDItem(label: 'x', weight: 3),
			PhaseDItem(label: 'y', weight: 4),
			PhaseDItem(label: 'z', weight: 5)
		];
		local Int is totalW: 0;
		each items { (PhaseDItem is item)
			totalW: totalW + item:weight;
		}
		Assert:areEqualInt(12, totalW);
	}
}

Class is PhaseDItem {
	String is label: '';
	Int is weight: 0;
}
