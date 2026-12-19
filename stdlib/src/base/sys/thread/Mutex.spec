#! Package base:sys:thread
#! Safe ARC-managed OS mutex with scoped `withLock` support.

## A non-reentrant mutual exclusion lock backed by an OS mutex.
## Automatically destroys its native handle when released by ARC, and
## provides [withLock] to guarantee unlock on normal return or error unwind.
Class is Mutex{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', as Defer()],
		['base', 'sysinternal', Thread]
	];

	local Int is handle: 0;

	## Allocates and initializes a new OS mutex.
	replace Function is init(){
		handle: base:sysinternal:Thread:mutex_create();
	}

	## Acquires the mutex, blocking until it becomes available.
	Function is lock(){
		if { handle != 0 } then {
			base:sysinternal:Thread:mutex_lock(handle: handle);
		}
	}

	## Releases the mutex.
	Function is unlock(){
		if { handle != 0 } then {
			base:sysinternal:Thread:mutex_unlock(handle: handle);
		}
	}

	## Acquires the mutex, invokes [body], and guarantees release on exit or unwind.
	##
	## @param body: Critical section to execute while holding the lock.
	Function is withLock(Function is body){
		local Int is h: handle;
		if { h != 0 } then {
			base:sysinternal:Thread:mutex_lock(handle: h);
			Defer:push(action: local Function(){
				base:sysinternal:Thread:mutex_unlock(handle: h);
			});
		}
		body();
	}

	## Returns the underlying native mutex handle for low-level `condWait` integration.
	Function of Int is rawHandle(){
		return handle;
	}

	## Destroys the underlying OS mutex handle.
	replace Function is destroy(){
		if { handle != 0 } then {
			base:sysinternal:Thread:mutex_destroy(handle: handle);
			handle: 0;
		}
	}
}
