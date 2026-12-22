#! Package base:sys
#! Same-name wrapper over the OS thread, mutex, and condition-variable floor (`base:sysinternal:Thread`).
##
## Raw thread creation (`threadSpawn` / `threadJoin`) is compiler-restricted to
## `base:sys:thread` ([ThreadScope] and [Task]); all user threads must run
## inside a `ThreadScope:open` block. For structured concurrency, channels, and
## shared state, see [ThreadScope], [Task], [Channel], [Shared], and
## [base:sys:thread](thread/DOCS.md).

Class is Thread{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sys', [as Mem(), Process]],
		['base', 'sysabi', 'macos', MacOsThreadAbi],
		['base', 'sysabi', 'windows', WindowsThreadAbi],
		['base', 'sysinternal', Thread]
	];

	held Int is rtHooks: Thread:initRtHooks();
	held MacOsThreadAbi is macAbi: ();
	held WindowsThreadAbi is winAbi: ();

	local held Function of Int is initRtHooks(){
		local Int is buf: Mem:alloc(bytes: 56);
		if { buf == 0 } then { return 0; }
		Mem:set(dst: buf, byteVal: 0, bytes: 56);
		base:sysinternal:Thread:thread_rt_hooks(out_addr: buf);
		return buf;
	}

	## Spawns an OS thread executing [task] and returns its thread handle (`0` if run inline).
	Function of Int is spawn(Function is task){
		if { Process:isMacOs } then {
			return Thread:macAbi:threadSpawn(closureAddr: Mem:objToAddr(obj: task), hooksAddr: Thread:rtHooks);
		}
		if { Process:isWindows } then {
			return Thread:winAbi:threadSpawn(closureAddr: Mem:objToAddr(obj: task), hooksAddr: Thread:rtHooks);
		}
		return base:sysinternal:Thread:thread_spawn(task: task);
	}

	## Waits for the OS thread [handle] to finish and frees its handle.
	Function is join(Int is handle){
		if { Process:isMacOs } then {
			Thread:macAbi:threadJoin(handle: handle);
		} else if { Process:isWindows } then {
			Thread:winAbi:threadJoin(handle: handle);
		} else {
			base:sysinternal:Thread:thread_join(handle: handle);
		}
	}

	## Allocates and initializes an OS mutex.
	Function of Int is mutexCreate(){
		if { Process:isMacOs } then { return Thread:macAbi:mutexCreate(); }
		if { Process:isWindows } then { return Thread:winAbi:mutexCreate(); }
		return base:sysinternal:Thread:mutex_create();
	}

	## Destroys and frees an OS mutex [handle].
	Function is mutexDestroy(Int is handle){
		if { Process:isMacOs } then {
			Thread:macAbi:mutexDestroy(handle: handle);
		} else if { Process:isWindows } then {
			Thread:winAbi:mutexDestroy(handle: handle);
		} else {
			base:sysinternal:Thread:mutex_destroy(handle: handle);
		}
	}

	## Acquires an OS mutex [handle].
	Function is mutexLock(Int is handle){
		if { Process:isMacOs } then {
			Thread:macAbi:mutexLock(handle: handle);
		} else if { Process:isWindows } then {
			Thread:winAbi:mutexLock(handle: handle);
		} else {
			base:sysinternal:Thread:mutex_lock(handle: handle);
		}
	}

	## Releases an OS mutex [handle].
	Function is mutexUnlock(Int is handle){
		if { Process:isMacOs } then {
			Thread:macAbi:mutexUnlock(handle: handle);
		} else if { Process:isWindows } then {
			Thread:winAbi:mutexUnlock(handle: handle);
		} else {
			base:sysinternal:Thread:mutex_unlock(handle: handle);
		}
	}

	## Returns a unique identifier for the calling OS thread.
	Function of Int is currentId(){
		if { Process:isMacOs } then { return Thread:macAbi:currentId(); }
		if { Process:isWindows } then { return Thread:winAbi:currentId(); }
		return base:sysinternal:Thread:thread_current_id();
	}

	## Hints the calling OS thread's scheduling priority (`-1` = LOW, `0` = NORMAL, `1` = HIGH).
	Function is setPriority(Int is level){
		if { Process:isMacOs } then {
			Thread:macAbi:setPriority(level: level);
		} else if { Process:isWindows } then {
			Thread:winAbi:setPriority(level: level);
		} else {
			base:sysinternal:Thread:thread_set_priority(level: level);
		}
	}

	## Yields execution of the calling OS thread to the OS scheduler.
	Function is yield(){
		if { Process:isMacOs } then {
			Thread:macAbi:yield();
		} else if { Process:isWindows } then {
			Thread:winAbi:yield();
		} else {
			base:sysinternal:Thread:thread_yield();
		}
	}

	## Allocates and initializes an OS condition variable.
	Function of Int is condCreate(){
		if { Process:isMacOs } then { return Thread:macAbi:condCreate(); }
		if { Process:isWindows } then { return Thread:winAbi:condCreate(); }
		return base:sysinternal:Thread:cond_create();
	}

	## Destroys and frees an OS condition variable [handle].
	Function is condDestroy(Int is handle){
		if { Process:isMacOs } then {
			Thread:macAbi:condDestroy(handle: handle);
		} else if { Process:isWindows } then {
			Thread:winAbi:condDestroy(handle: handle);
		} else {
			base:sysinternal:Thread:cond_destroy(handle: handle);
		}
	}

	## Atomically releases [mutex] and waits on condition variable [cond], re-acquiring [mutex] before returning.
	Function is condWait(Int is cond, Int is mutex){
		if { Process:isMacOs } then {
			Thread:macAbi:condWait(cond: cond, mutex: mutex);
		} else if { Process:isWindows } then {
			Thread:winAbi:condWait(cond: cond, mutex: mutex);
		} else {
			base:sysinternal:Thread:cond_wait(cond: cond, mutex: mutex);
		}
	}

	## Wakes one thread waiting on condition variable [cond].
	Function is condSignal(Int is cond){
		if { Process:isMacOs } then {
			Thread:macAbi:condSignal(cond: cond);
		} else if { Process:isWindows } then {
			Thread:winAbi:condSignal(cond: cond);
		} else {
			base:sysinternal:Thread:cond_signal(cond: cond);
		}
	}

	## Wakes all threads waiting on condition variable [cond].
	Function is condBroadcast(Int is cond){
		if { Process:isMacOs } then {
			Thread:macAbi:condBroadcast(cond: cond);
		} else if { Process:isWindows } then {
			Thread:winAbi:condBroadcast(cond: cond);
		} else {
			base:sysinternal:Thread:cond_broadcast(cond: cond);
		}
	}
}
