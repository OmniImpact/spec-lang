#! Package base:core
#! Structural ordering contract.

Interface is Comparable of T{
	replace [String] is namespace: ['base', 'core'];

	## Returns `< 0` when less than [other], `0` when equal, or `> 0` when greater.
	Function of Int is compareTo(T is other);
}
