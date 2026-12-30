#! Minimal core Spec program — uses only `Any`, multiple inheritance, bare abstract
#! methods, and `init()` with zero `specobj` and zero `specstruct`, while still
#! interoperating with `stdlib`'s `Output` provider.

Any is Greeter{
	Function of String is greet();
}

Any is Banner{
	Function of String is prefix(){
		return '[core] ';
	}
}

Any of Greeter, Banner is HelloWorldCore{
	List of List of String is using: List(
		List('base', 'sys', as Output())
	);

	replace Function of String is greet(){
		return 'Hello from core Spec!';
	}

	Function is init(){
		line(prefix() . greet());
	}
}
