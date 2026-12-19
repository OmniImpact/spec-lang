#! Package base:sys:thread
#! Package-private OS thread, state, and error coordination core owned by [Task].

contained Class is TaskCore{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'sys', as Thread()],
		['base', 'sys', as Mem()]
	];

	local Int is handle: 0;
	local |Int| is state: 0;
	local Int is mutex: 0;
	local Int is cond: 0;
	local Boolean is joined: false;
	local Int is errorAddr: 0;
	local Boolean is hasError: false;
	local Boolean is errorConsumed: false;

	replace Function is init(){
		mutex: base:sysinternal:Thread:mutex_create();
		cond: Thread:condCreate();
	}

	## Acquires this task's synchronization mutex.
	Function is lock(){
		base:sysinternal:Thread:mutex_lock(handle: mutex);
	}

	## Releases this task's synchronization mutex.
	Function is unlock(){
		base:sysinternal:Thread:mutex_unlock(handle: mutex);
	}

	## Spawns [worker] on an OS thread and records its handle under `:mutex`.
	Function is start(Function is worker){
		base:sysinternal:Thread:mutex_lock(handle: mutex);
		handle: base:sysinternal:Thread:thread_spawn(task: worker);
		if { handle == 0 } then {
			joined: true;
		}
		base:sysinternal:Thread:mutex_unlock(handle: mutex);
	}

	## Marks this task as running (`1`) if still pending (`0`).
	Function is markRunning(){
		state:cas(expected: 0, desired: 1);
	}

	## Marks this task completed (`2`) and broadcasts to waiters (caller must hold `:mutex`).
	Function is markDoneLocked(){
		state:set(value: 2);
		Thread:condBroadcast(cond: cond);
	}

	## Completes a void task and wakes all waiting threads.
	Function is completeVoid(){
		base:sysinternal:Thread:mutex_lock(handle: mutex);
		state:set(value: 2);
		Thread:condBroadcast(cond: cond);
		base:sysinternal:Thread:mutex_unlock(handle: mutex);
	}

	## Marks this task as failed with [errAddr] (retaining it) and wakes all waiting threads.
	Function is failAddr(Int is errAddr){
		base:sysinternal:Thread:mutex_lock(handle: mutex);
		if { errAddr != 0 } then {
			Mem:retainAddr(objAddr: errAddr);
		}
		if { errorAddr != 0 } then {
			Mem:releaseAddr(objAddr: errorAddr);
		}
		errorAddr: errAddr;
		hasError: true;
		state:set(value: 3);
		Thread:condBroadcast(cond: cond);
		base:sysinternal:Thread:mutex_unlock(handle: mutex);
	}

	## True when the task has completed (either normally or with an error).
	Function of Boolean is isDone(){
		return state:get() >= 2;
	}

	## True when the task terminated with an unhandled error.
	Function of Boolean is isFailed(){
		return state:get() == 3;
	}

	## True when a failure error was recorded on this task.
	Function of Boolean is hasCapturedError(){
		return hasError;
	}

	## Returns the raw address of any captured error object from the worker thread.
	Function of Int is getErrorAddr(){
		return errorAddr;
	}

	## Returns any captured error object from the worker thread.
	Function of Any is getError(){
		if { errorAddr == 0 } then { return SpecError(kind: '', description: ''); }
		return Mem:addrToObj(addr: errorAddr, default: Mem:scalarToAny(val: 0));
	}

	## True when the task's error has already been consumed by `await()` or `joinAll()`.
	Function of Boolean is isErrorConsumed(){
		return errorConsumed;
	}

	## Marks the task's error as consumed.
	Function is markErrorConsumed(){
		errorConsumed: true;
	}

	## Waits for the task to finish and joins the underlying OS thread once.
	Function is joinOnly(){
		base:sysinternal:Thread:mutex_lock(handle: mutex);
		while { state:get() < 2 } {
			Thread:condWait(cond: cond, mutex: mutex);
		}
		if { !joined } then {
			joined: true;
			if { handle != 0 } then {
				base:sysinternal:Thread:thread_join(handle: handle);
				handle: 0;
			}
		}
		base:sysinternal:Thread:mutex_unlock(handle: mutex);
	}

	## Destroys native OS handles owned by this task.
	replace Function is destroy(){
		if { !joined && handle != 0 } then {
			base:sysinternal:Thread:thread_join(handle: handle);
			handle: 0;
			joined: true;
		}
		if { errorAddr != 0 } then {
			Mem:releaseAddr(objAddr: errorAddr);
			errorAddr: 0;
		}
		if { cond != 0 } then {
			Thread:condDestroy(handle: cond);
			cond: 0;
		}
		if { mutex != 0 } then {
			base:sysinternal:Thread:mutex_destroy(handle: mutex);
			mutex: 0;
		}
	}
}
