#! Package base:sys:thread
#! Failure kinds for structured concurrency operations.

Enum is ThreadError {
	replace [String] is namespace: ['base', 'sys', 'thread'];

	SPAWN_FAILED,
	CANCELLED,
	TASK_FAILED,
	POOL_SHUTDOWN
}
