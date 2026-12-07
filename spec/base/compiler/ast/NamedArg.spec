#! Package base:compiler:ast
#! One call argument: a name (empty when positional) and its value.

Class is NamedArg{
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	replace [[String]] is using: [
		['base', 'compiler', 'ast', Expression]
	];

	## Argument key; empty for positional arguments.
	String is name: '';

	## The argument's value expression.
	Expression is value;

	## Initializes a named argument pair.
	replace Function is init(String is name, Expression is value){
		:name: name;
		:value: value;
	}
}
