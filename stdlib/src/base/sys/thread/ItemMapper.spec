#! Package base:sys:thread
#! Worker contract for data-parallel mapping via [ThreadPool:map].

Interface is ItemMapper[T, R]{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	## Maps read-only [item] at [index] into a result of type [R].
	Function of R is map(Int is index, <<T>> is item);
}
