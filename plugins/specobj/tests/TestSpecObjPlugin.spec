#! specunit: suite
#! Tests SpecObjPlugin: Interface, Partial, Class, and Enum declaration rules,
#! abstract method implementation enforcement, and instantiation restrictions.

Class of SpecUnitTest is TestSpecObjPlugin{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['plugins', 'specobj'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testInterfaceAndPartialDispatch(){
		local IPluginGreeter is g: PluginHelloGreeter();
		Assert:areEqualString('Hi, Spec', g:greet(who: 'Spec'));

		local Function of String(String) is greetRef: g:greet;
		Assert:areEqualString('Hi, Ref', greetRef('Ref'));

		local PluginPartialCounter is c: PluginStepCounter();
		c:advance();
		c:advance();
		Assert:areEqualInt(20, c:total);
	}

	Function is testInterfaceNegativeRules(){
		# Interface method cannot have a body
		Assert:compilerRejects(
			source: '''
Interface is BadIfaceBody{
	Function is ping(){ local Int is x: 1; }
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'cannot have a body'
		);

		# Interface cannot declare instance fields
		Assert:compilerRejects(
			source: '''
Interface is BadIfaceField{
	Int is count: 0;
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'cannot declare instance field'
		);

		# Cannot instantiate Interface directly
		Assert:compilerRejects(
			source: '''
Interface is IOnlyContract{
	Function is ping();
}
Class is MainApp{
	replace Function is init(){
		local IOnlyContract is c: IOnlyContract();
	}
}
''',
			expect: 'Cannot instantiate interface'
		);
	}

	Function is testPartialAndAbstractNegativeRules(){
		# Cannot instantiate Partial class directly
		Assert:compilerRejects(
			source: '''
Partial is PartBase{
	Int is x: 1;
	Function of Int is step();
}
Class is MainApp{
	replace Function is init(){
		local PartBase is p: PartBase();
	}
}
''',
			expect: 'Cannot instantiate partial class'
		);

		# Cannot reference Partial constructor via Partial:init
		Assert:compilerRejects(
			source: '''
Partial is PartBase{
	Function of Int is step();
}
Class is MainApp{
	replace Function is init(){
		local Function of PartBase() is f: PartBase:init;
	}
}
''',
			expect: "Cannot reference constructor 'init' on partial class"
		);

		# Concrete Class must implement abstract methods from Interface
		Assert:compilerRejects(
			source: '''
Interface is INeeded{
	Function of Int is compute();
}
Class of INeeded is MissingImpl{}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'must implement abstract method'
		);

		# Concrete Class must implement abstract methods from Partial
		Assert:compilerRejects(
			source: '''
Partial is PartialNeed{
	Function of Int is delta();
}
Class of PartialNeed is MissingPartialImpl{}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'must implement abstract method'
		);
	}

	Function is testStrictnessNegativeRules(){
		# Concrete Class cannot declare abstract ';' methods
		Assert:compilerRejects(
			source: '''
Class is ConcreteWithAbstract{
	Function of Int is step();
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'cannot declare abstract method'
		);

		# Interface cannot have an empty '{}' method body
		Assert:compilerRejects(
			source: '''
Interface is EmptyBodyIface{
	Function is ping(){}
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'cannot have a body'
		);

		# Interface cannot extend a concrete Class
		Assert:compilerRejects(
			source: '''
Class is ConcreteBase{}
Interface of ConcreteBase is BadChildIface{
	Function is ping();
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'interfaces may only extend other interfaces'
		);

		# Transitive Interface inheritance requires implementing grandparent abstract methods
		Assert:compilerRejects(
			source: '''
Interface is IGrandParent{
	Function of Int is rootVal();
}
Interface of IGrandParent is IChildIface{
	Function of Int is childVal();
}
Class of IChildIface is MissingGrandParentImpl{
	replace Function of Int is childVal(){ return 1; }
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: "must implement abstract method 'IGrandParent:rootVal'"
		);
	}
}

Interface is IPluginGreeter{
	Function of String is greet(String is who);
}

Class of IPluginGreeter is PluginHelloGreeter{
	replace Function of String is greet(String is who){
		return "Hi, {{who}}";
	}
}

Partial is PluginPartialCounter{
	Int is total: 0;

	Function of Int is stepSize();

	Function is advance(){
		total: total + stepSize();
	}
}

Class of PluginPartialCounter is PluginStepCounter{
	replace Function of Int is stepSize(){
		return 10;
	}
}
