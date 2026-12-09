#! Package helloworld
#! Minimal CLI entry point for HelloWorld.

## Minimal greeting application demonstrating CLI arguments and package namespaces.
Class is HelloWorld{
	replace [String] is namespace: ['helloworld'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'struct', Map],
		['base', 'sys', as Output()],
		['helloworld', Greeter]
	];

	local Str is greeting: 'Hello';

	## Parses CLI flags (`--name`) and prints the formatted greeting.
	##
	## @param args: Raw process argument map (parsed via [Cli]).
	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();
		local String is name: cli:getString(name: 'name', default: 'User');
		local Greeter is greeter: ();
		line(greeter:greet(greeting: greeting, name: name));
	}
}
