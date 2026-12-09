#! Package base:core
#! Root of partially implemented (abstract) class declarations.
#! A `Partial` may mix concrete state/methods with bodyless abstract methods
#! and cannot be instantiated directly; concrete `Class` subclasses must
#! implement all remaining abstract methods.

Object is Partial{
	replace [String] is namespace: ['base', 'core'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];
}
