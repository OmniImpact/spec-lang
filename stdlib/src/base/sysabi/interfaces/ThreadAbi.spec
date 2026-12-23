#! Package base:sysabi:interfaces
#! Cross-platform OS mutex, condition variable, and thread ABI contract
#! implemented by per-OS `base:sysabi:{linux,macos,windows}` providers.

Interface is ThreadAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Returns a unique identifier for the calling OS thread.
	Function of Int is currentId();

	## Hints the calling OS thread's scheduling priority (`-1` = LOW, `0` = NORMAL, `1` = HIGH).
	Function is setPriority(Int is level);

	## Yields execution of the calling OS thread to the OS scheduler.
	Function is yield();

	## Allocates and initializes an OS mutex.
	Function of Int is mutexCreate();

	## Destroys and frees an OS mutex [handle].
	Function is mutexDestroy(Int is handle);

	## Acquires an OS mutex [handle].
	Function is mutexLock(Int is handle);

	## Releases an OS mutex [handle].
	Function is mutexUnlock(Int is handle);

	## Allocates and initializes an OS condition variable.
	Function of Int is condCreate();

	## Destroys and frees an OS condition variable [handle].
	Function is condDestroy(Int is handle);

	## Atomically releases [mutex] and waits on [cond], re-acquiring [mutex] before returning.
	Function is condWait(Int is cond, Int is mutex);

	## Wakes one thread waiting on [cond].
	Function is condSignal(Int is cond);

	## Wakes all threads waiting on [cond].
	Function is condBroadcast(Int is cond);

	## Returns the raw OS function pointer for hot-path sync operations:
	## 0=mutexLock, 1=mutexUnlock, 2=condWait, 3=condSignal, 4=condBroadcast.
	Function of Int is fastFn(Int is which);
}
