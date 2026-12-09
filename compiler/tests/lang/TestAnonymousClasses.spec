#! specunit: suite
#! Tests for isolated, thread-safe anonymous classes (`Class of Parent { (Type is field: expr) ... }`).

Class of SpecUnitTest is TestAnonymousClasses{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'sys', as Introspection()],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['lang', 'oop'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testBasicInterfaceAnonClass(){
		local IGreeter is g1: Class of IGreeter {
			replace Function of String is greet(String is who){
				return "Hello, {{who}}!";
			}
		};
		Assert:areEqualString('Hello, Spec!', g1:greet(who: 'Spec'));

		local String is pfx: 'Welcome';
		local Int is timesN: 2;
		local IGreeter is g2: Class of IGreeter { (String is prefix: pfx, Int is count: timesN)
			replace Function of String is greet(String is who){
				return "{{prefix}} {{who}} x{{count}}";
			}
		};
		Assert:areEqualString('Welcome World x2', g2:greet(who: 'World'));
	}

	Function is testGenericParentAnonClass(){
		local <<JobConfig>> is myCfg: JobConfig(tag: 'build', weight: 7);
		local >>String<< is logs: ();
		local |Int| is hits: 0;

		local IWorker of Int is w: Class of IWorker of Int { (<<JobConfig>> is cfg: myCfg, >>String<< is out: logs, |Int| is counter: hits)
			replace Function of Int is run(){
				out:push(item: "running:{{cfg:tag}}");
				counter:add(delta: cfg:weight);
				return cfg:weight * 6;
			}
		};

		Assert:areEqualInt(42, w:run());
		Assert:areEqualInt(7, hits:get());
		Assert:areEqualString('running:build', logs:pop(default: ''));
	}

	Function is testMultiParamGenericParent(){
		local IMapper[String, Int] is mapper: Class of IMapper[String, Int] {
			replace Function of Int is map(Int is index, <<String>> is item){
				return index + item:length();
			}
		};
		Assert:areEqualInt(5, mapper:map(index: 1, item: 'spec'));
		Assert:areEqualInt(10, mapper:map(index: 4, item: 'thread'));
	}

	Function is testAnonClassHiddenFromReflection(){
		local IGreeter is g: Class of IGreeter {
			replace Function of String is greet(String is who){ return who; }
		};
		Assert:areEqualString('ok', g:greet(who: 'ok'));
		local Array of String is names: Introspection:classNames();
		local Boolean is foundAnon: false;
		times names:length() { (Int is i)
			if { names:get(index: i):contains(needle: '__Anon_') } then {
				foundAnon: true;
			}
		}
		Assert:isFalse(foundAnon);
	}

	Function is testNegativeIsolationAndThreadSafety(){
		# 1. Outer local variable is unreachable inside isolated anonymous class body
		Assert:compilerRejects(
			source: '''
Interface is IRun {
	Function of Int is run();
}
Class is Main {
	replace Function is init(){
		local Int is secret: 99;
		local IRun is r: Class of IRun {
			replace Function of Int is run(){
				return secret;
			}
		};
	}
}
''',
			expect: "Undefined identifier 'secret'"
		);

		# 2. Mutable non-thread-safe object rejected in anonymous class input header
		Assert:compilerRejects(
			source: '''
Class is MutableBox {
	Int is x: 1;
}
Interface is IRun {
	Function of Int is run();
}
Class is Main {
	replace Function is init(){
		local MutableBox is mb: MutableBox();
		local IRun is r: Class of IRun { (MutableBox is box: mb)
			replace Function of Int is run(){
				return box:x;
			}
		};
	}
}
''',
			expect: 'must be thread-safe'
		);

		# 3. Generic parent type mismatch rejected
		Assert:compilerRejects(
			source: '''
Interface is IWorker of R {
	Function of R is run();
}
Class is Main {
	replace Function is init(){
		local IWorker of Int is w: Class of IWorker of String {
			replace Function of String is run(){
				return 'wrong';
			}
		};
	}
}
''',
			expect: 'Type mismatch'
		);
	}
}

Interface is IGreeter{
	Function of String is greet(String is who);
}

Interface is IWorker of R{
	Function of R is run();
}

Interface is IMapper[T, R]{
	Function of R is map(Int is index, <<T>> is item);
}

Class is JobConfig{
	String is tag: '';
	Int is weight: 0;
}
