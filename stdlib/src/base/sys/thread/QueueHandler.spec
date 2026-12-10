#! Package base:sys:thread
#! Worker contract for consuming items from a `>>T<<` queue.

Interface is QueueHandler of T{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	## Handles one dequeued read-only [item].
	Function is handle(<<T>> is item);
}
