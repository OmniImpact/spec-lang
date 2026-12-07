#! Package base:compiler:ast
#! The root node of a parsed compilation: every top-level class in load
## order.

Class is ProgramNode{
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	replace [[String]] is using: [
		['base', 'compiler', 'ast', ClassInfo]
	];

	## Top-level classes, in load order.
	[ClassInfo] is classes: [];
}
