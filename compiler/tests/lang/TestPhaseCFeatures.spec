#! specunit: suite

Class of SpecUnitTest is TestPhaseCFeatures {
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['compiler', 'lang'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function of String is describeAnimal(PhaseCAnimal is a){
		if { a is PhaseCDog } then {
			return a:bark();
		}
		if { a is PhaseCCat } then {
			return a:meow();
		}
		return a:kind();
	}

	local Function of String is guardEarlyReturn(PhaseCAnimal is a){
		if { !(a is PhaseCDog) } then {
			return 'not-dog';
		}
		return a:bark();
	}

	local Function of String is unlessBranchNarrow(PhaseCAnimal is a){
		local String is out: '';
		unless { a is PhaseCCat } then {
			out: 'not-cat';
		} else {
			out: a:meow();
		}
		return out;
	}

	## Verifies C1: runtime `x is ClassName`, flow-sensitive narrowing in if/unless/&&/early-return.
	Function is testIsNarrowing(){
		local PhaseCAnimal is dog: PhaseCDog(name: 'Rex');
		local PhaseCAnimal is cat: PhaseCCat(name: 'Mittens');
		local PhaseCAnimal is base: ();

		Assert:areEqualString('woof:Rex', describeAnimal(a: dog));
		Assert:areEqualString('meow:Mittens', describeAnimal(a: cat));
		Assert:areEqualString('animal', describeAnimal(a: base));

		Assert:areEqualString('woof:Rex', guardEarlyReturn(a: dog));
		Assert:areEqualString('not-dog', guardEarlyReturn(a: cat));

		Assert:areEqualString('meow:Mittens', unlessBranchNarrow(a: cat));
		Assert:areEqualString('not-cat', unlessBranchNarrow(a: dog));

		# Compound && narrowing
		local Boolean is isRex: dog is PhaseCDog && dog:name == 'Rex';
		Assert:areEqualInt(1, if({ isRex }, { 1 }, { 0 }));
		local Boolean is isCatDog: cat is PhaseCDog && cat:name == 'Mittens';
		Assert:areEqualInt(0, if({ isCatDog }, { 1 }, { 0 }));

		# Subclass also matches base class
		Assert:areEqualInt(1, if({ dog is PhaseCAnimal }, { 1 }, { 0 }));
		Assert:areEqualInt(0, if({ base is PhaseCDog }, { 1 }, { 0 }));
	}
}

Class is PhaseCAnimal {
	Function of String is kind(){
		return 'animal';
	}
}

Class of PhaseCAnimal is PhaseCDog {
	String is name: '';

	Function of String is bark(){
		return "woof:{{name}}";
	}
}

Class of PhaseCAnimal is PhaseCCat {
	String is name: '';

	Function of String is meow(){
		return "meow:{{name}}";
	}
}
