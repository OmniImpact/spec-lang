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

		# Interface field cannot have an initializer
		Assert:compilerRejects(
			source: '''
Interface is BadIfaceField{
	Int is count: 0;
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'cannot have an initializer'
		);

		# Interface field cannot be local
		Assert:compilerRejects(
			source: '''
Interface is BadLocalIfaceField{
	local Int is count;
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'cannot declare local field'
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

	local Function of String is readAlpha(IPluginAlpha is a){
		return "{{a:label}}={{a:code}}";
	}

	local Function of String is readBeta(IPluginBeta is b){
		return "{{b:tag}}#{{b:weight}}";
	}

	Function is testInterfaceReadOnlyFields(){
		local IPluginAlpha is a1: PluginAlphaBeta();
		local IPluginBeta is b1: PluginAlphaBeta();
		local IPluginAlpha is a2: PluginBetaAlpha();
		local IPluginBeta is b2: PluginBetaAlpha();

		Assert:areEqualString('alpha-ab=11', readAlpha(a: a1));
		Assert:areEqualString('beta-ab#22', readBeta(b: b1));
		Assert:areEqualString('alpha-ba=33', readAlpha(a: a2));
		Assert:areEqualString('beta-ba#44', readBeta(b: b2));

		local IPluginSubAlpha is sub: PluginSubAlpha();
		Assert:areEqualString('sub-a=77', readAlpha(a: sub));
		Assert:areEqualString('extra-sub', sub:extra);
	}

	Function is testInterfaceFieldNegativeRules(){
		# Missing interface field on concrete Class
		Assert:compilerRejects(
			source: '''
Interface is IHasTitle{
	String is title;
}
Class of IHasTitle is MissingTitle{}
Class is MainApp{ replace Function is init(){} }
''',
			expect: "must implement interface field 'IHasTitle:title'"
		);

		# Interface field is read-only through Interface receiver
		Assert:compilerRejects(
			source: '''
Interface is IHasTitle{
	String is title;
}
Class of IHasTitle is GoodTitle{
	replace String is title: 'ok';
}
Class is MainApp{
	Function is mutate(IHasTitle is h){
		h:title: 'nope';
	}
	replace Function is init(){}
}
''',
			expect: 'Cannot assign to read-only interface field'
		);

		# Local field cannot satisfy interface field
		Assert:compilerRejects(
			source: '''
Interface is IHasTitle{
	String is title;
}
Class of IHasTitle is LocalTitle{
	local replace String is title: 'secret';
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'cannot satisfy interface field'
		);

		# Wrong field type on concrete Class
		Assert:compilerRejects(
			source: '''
Interface is IHasTitle{
	String is title;
}
Class of IHasTitle is WrongTypeTitle{
	replace Int is title: 42;
}
Class is MainApp{ replace Function is init(){} }
''',
			expect: 'does not match ancestor field type'
		);
	}
}

Interface is IPluginAlpha{
	String is label;
	Int is code;
}

Interface is IPluginBeta{
	String is tag;
	Int is weight;
}

Interface of IPluginAlpha is IPluginSubAlpha{
	String is extra;
}

Class of IPluginAlpha, IPluginBeta is PluginAlphaBeta{
	Int is pad0: 999;
	replace String is label: 'alpha-ab';
	replace Int is code: 11;
	replace String is tag: 'beta-ab';
	replace Int is weight: 22;
}

Class of IPluginBeta, IPluginAlpha is PluginBetaAlpha{
	String is padLead: 'lead';
	replace String is tag: 'beta-ba';
	replace Int is weight: 44;
	Int is padMid: 555;
	replace String is label: 'alpha-ba';
	replace Int is code: 33;
}

Class of IPluginSubAlpha is PluginSubAlpha{
	replace String is extra: 'extra-sub';
	replace String is label: 'sub-a';
	replace Int is code: 77;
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
