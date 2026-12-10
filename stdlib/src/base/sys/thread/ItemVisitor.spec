#! Package base:sys:thread
#! Worker contract for data-parallel iteration via [ThreadPool:forEach].

Interface is ItemVisitor of T{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	## Visits read-only [item] at [index].
	Function is visit(Int is index, <<T>> is item);
}
