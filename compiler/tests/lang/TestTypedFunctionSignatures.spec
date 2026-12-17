#! specunit: suite
#! Tests typed Function signatures: Function(), Function(A, B), Function of R(A, B),
#! variance (covariant return, contravariant params), compile-time call checking,
#! and negative diagnostics.

Class of SpecUnitTest is TestTypedFunctionSignatures{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['lang', 'closures'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function(Int) is fieldCb: local Function(Int is _x){};
	Function of Int(Int, Int) is fieldAdder: local Function of Int(Int is a, Int is b){ return a + b; };

	Function of Int is applyBinary(Function of Int(Int, Int) is op, Int is x, Int is y){
		return op(x, y);
	}

	Function is testTypedLocalFieldAndParamFunctions(){
		local Int is acc: 0;
		local Function() is bump: local Function(){ acc: acc + 1; };
		bump();
		bump();
		Assert:areEqualInt(2, acc);

		local Function of Boolean(String, Int) is lenIs: local Function of Boolean(String is s, Int is n){
			return s:length() == n;
		};
		Assert:isTrue(lenIs('spec', 4));
		Assert:isFalse(lenIs('spec', 3));

		fieldCb: local Function(Int is v){ acc: acc + v; };
		:fieldCb(10);
		Assert:areEqualInt(12, acc);
		Assert:areEqualInt(7, :fieldAdder(3, 4));
		Assert:areEqualInt(42, :applyBinary(op: local Function of Int(Int is a, Int is b){ return a * b; }, x: 6, y: 7));
	}

	Function is testHigherOrderAndGenericTypedFunctions(){
		local Function of Function of Int(Int)(Int) is makeAdder: local Function of Function of Int(Int)(Int is base){
			return local Function of Int(Int is x){ return base + x; };
		};
		local Function of Int(Int) is add10: makeAdder(10);
		Assert:areEqualInt(15, add10(5));

		local Array of Function of Int(Int) is ops: Array();
		ops:add(item: local Function of Int(Int is x){ return x + 1; });
		ops:add(item: local Function of Int(Int is x){ return x * 2; });
		local Function of Int(Int) is f0: ops:get(index: 0, default: local Function of Int(Int is x){ return x; });
		local Function of Int(Int) is f1: ops:get(index: 1, default: local Function of Int(Int is x){ return x; });
		Assert:areEqualInt(11, f0(10));
		Assert:areEqualInt(20, f1(10));
	}

	Function is testVarianceAndUntypedInterop(){
		# Covariant return: Function of TypedFnDog() assignable to Function of TypedFnAnimal()
		local Function of TypedFnAnimal() is makeAnimal: local Function of TypedFnDog(){
			return TypedFnDog();
		};
		Assert:areEqualString('dog', makeAnimal():label);

		# Contravariant param: Function of String(TypedFnAnimal) assignable to Function of String(TypedFnDog)
		local Function of String(TypedFnDog) is describeDog: local Function of String(TypedFnAnimal is a){
			return a:label;
		};
		Assert:areEqualString('dog', describeDog(TypedFnDog()));

		# Untyped Function interoperates with typed Function(Int)
		local Function is untyped: local Function(Int is _n){};
		local Function(Int) is typedFromUntyped: untyped;
		typedFromUntyped(1);
		local Function is untypedFromTyped: typedFromUntyped;
		untypedFromTyped(2);

		# Disambiguate anon fn returning bare Function vs typed Function
		local Function of Function() is retBare: local Function of Function(){
			return local Function(){};
		};
		local Function is inner: retBare();
		inner();
	}

	Function is testNegativeTypedFunctionErrors(){
		# Batch all 7 independent typed-Function negative diagnostics into one compile pass
		Assert:compilerRejectsAll(
			source: '''
Class is BaseA{}
Class of BaseA is SubB{}
Class is BadTypedFunctions{
	replace Function is init(){
		# Wrong arity calling typed Function
		local Function(Int, String) is cb1: local Function(Int is a, String is b){};
		cb1(1);

		# Wrong argument type calling typed Function
		local Function(Int) is cb2: local Function(Int is a){};
		cb2('oops');

		# Wrong param count in assignment
		local Function(Int, String) is cbArity: local Function(Int is a){};

		# Wrong param type in assignment
		local Function(Int) is cbParamType: local Function(String is s){};

		# Wrong return type in assignment
		local Function of Int(String) is cbRetType: local Function of String(String is s){ return s; };

		# Contravariant param violation: Function(Dog) is NOT assignable to Function(Animal)
		local Function(BaseA) is cbParamVar: local Function(SubB is b){};

		# Covariant return violation: Function of BaseA() is NOT assignable to Function of SubB()
		local Function of SubB() is cbRetVar: local Function of BaseA(){ return BaseA(); };
	}
}
''',
			expects: Array([
				'expects 2 argument(s), but got 1',
				"expects 'Int', but got 'String'",
				"cannot assign 'Function(Int)' to 'Function(Int, String)'",
				"cannot assign 'Function(String)' to 'Function(Int)'",
				"cannot assign 'Function of String(String)' to 'Function of Int(String)'",
				"cannot assign 'Function(SubB)' to 'Function(BaseA)'",
				"cannot assign 'Function of BaseA()' to 'Function of SubB()'"
			])
		);
	}
}

Class is TypedFnAnimal{
	String is label: 'animal';
}

Class of TypedFnAnimal is TypedFnDog{
	replace String is label: 'dog';
}
