## Minimal greeting application demonstrating CLI arguments and utility delegation.
Class is HelloWorld{

	local Str is greeting: 'Hello';

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'struct', Map],
		['base', 'sys', as Output()],
		[Greeter]
	];

	## Entry point; reads optional [args] `'name'` and prints the formatted greeting.
	replace Function is init(Map of String to String is args){
		local Cli is cli: Cli():parseOrExit();
		local String is name: cli:getString(name: 'name', default: 'User');
		local Greeter is greeter: Greeter();
		line(greeter:greet(greeting: greeting, name: name));
	}

}
