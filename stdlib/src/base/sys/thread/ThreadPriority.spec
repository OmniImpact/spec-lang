#! Package base:sys:thread
#! Scheduling priority hints for spawned tasks, services, and thread pools.

Enum of Int is ThreadPriority {
	replace [String] is namespace: ['base', 'sys', 'thread'];

	LOW: -1,
	NORMAL: 0,
	HIGH: 1
}
