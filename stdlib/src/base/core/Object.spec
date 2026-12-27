#! Package base:core
#! The standard OOP root: carries package metadata (`namespace`, `using`, `castable`)
#! and the [Stringable] contract shared by [Class], [Partial], [Interface], and [Enum].

Any of Stringable is Object{
	replace [String] is namespace: ['base', 'core'];

	replace [[String]] is using: [];

	replace Map[Any, Function] is castable: Map();
}
