#! SpecUnit sweep (from defaults_di_test.spec): Part IV IV.6 — the
#! declaration-side defaults are the dependency-injection surface. A
#! parameter with a default auto-instantiates when the caller omits
#! it, partially binds by name, or takes a full injection.

Class of SpecUnitTest is TestDefaultsDi{

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['dimath', Math2]
	];

	replace [Str] is testGroup: ['lang', 'oop'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	## Omitted arguments: both defaults auto-instantiate/apply.
	Function is testOmittedDefaults(){
		local DiService is a: ();
		Assert:areEqualInt(10, a:compute(10));
	}

	## Partial binding by name: only scale overridden.
	Function is testPartialBindingByName(){
		local DiService is b: (scale: 3);
		Assert:areEqualInt(15, b:compute(10));
	}

	## Full injection: the caller supplies the dependency.
	Function is testFullInjection(){
		local DiService is c: (m: Math2(), scale: 5);
		Assert:areEqualInt(25, c:compute(10));
	}
}

Class is DiService{
	replace [[String]] is using: [
		['dimath', Math2],
		['base', 'sys', as Output()]
	];

	Math2 is dep;
	Int is scale: 1;

	replace Function is init(Math2 is m : (), Int is scale : 2){
		dep: m;
		:scale: scale;
	}

	Function of Int is compute(Int is n){
		return dep:half(n) * scale;
	}
}
