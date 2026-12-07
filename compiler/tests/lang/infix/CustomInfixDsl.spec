#! Helper `as Function` infix provider for `TestInfixFunctions`.

Class is CustomInfixDsl{
	replace [String] is namespace: ['test', 'infix'];

	as Function of Int is addPair(Int is a, Int is b){
		return a + b;
	}

	as Function is runTwice(Function is action){
		action();
		action();
	}

	as Function is withFallback(Boolean is ok, Function is primary, Function is fallback){
		if { ok } {
			primary();
		} else {
			fallback();
		}
	}
}
