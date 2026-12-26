#! Package base:core
#! Structural value-equality contract.

Interface is Equatable of T{
	replace [String] is namespace: ['base', 'core'];

	## Returns `true` when this value equals [other].
	Function of Boolean is isEqual(T is other);
}
