#! Package base:sys:thread
#! Worker contract for a scoped task returning [R].

Interface is TaskWorker of R{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	## Executes the task body on a worker thread and returns its result.
	Function of R is run();
}
