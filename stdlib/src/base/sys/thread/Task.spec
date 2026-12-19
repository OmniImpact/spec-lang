#! Package base:sys:thread
#! A concurrent task spawned within a [ThreadScope].
##
## Holds the OS thread handle, atomic completion state (`0 = PENDING`,
## `1 = RUNNING`, `2 = DONE`, `3 = FAILED`), synchronization primitives
## (`mutex` + `cond`) for non-spinning multi-waiter `await()`, any captured
## error value, and the monomorphized result slot `T`.

Class is Task of T{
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
	local T is resultVal;

	## Initializes a new [Task] instance.
	replace Function is init(){
		mutex: Thread:mutexCreate();
		cond: Thread:condCreate();
	}

	## Spawns [worker] on an OS thread and records its handle under `:mutex`.
	Function is start(Function is worker){
		Thread:mutexLock(handle: mutex);
		handle: Thread:threadSpawn(task: worker);
		if { handle == 0 } then {
			joined: true;
		}
		Thread:mutexUnlock(handle: mutex);
	}

	## Marks this task as running (`1`) if still pending (`0`).
	Function is markRunning(){
		state:cas(expected: 0, desired: 1);
	}

	## Completes a void task and wakes all waiting threads.
	Function is completeVoid(){
		Thread:mutexLock(handle: mutex);
		state:set(value: 2);
		Thread:condBroadcast(cond: cond);
		Thread:mutexUnlock(handle: mutex);
	}

	## Completes this task with [value] and wakes all waiting threads.
	Function is complete(T is value){
		Thread:mutexLock(handle: mutex);
		resultVal: value;
		state:set(value: 2);
		Thread:condBroadcast(cond: cond);
		Thread:mutexUnlock(handle: mutex);
	}

	## Marks this task as failed with [err] and wakes all waiting threads.
	Function is fail(Any is err){
		failAddr(errAddr: Mem:objToAddr(obj: err));
	}

	## Marks this task as failed with [errAddr] (retaining it) and wakes all waiting threads.
	Function is failAddr(Int is errAddr){
		Thread:mutexLock(handle: mutex);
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
		Thread:mutexUnlock(handle: mutex);
	}

	## True when the task has completed (either normally or with an error).
	Function of Boolean is isDone(){
		return state:get() >= 2;
	}

	## True when the task terminated with an unhandled error.
	Function of Boolean is isFailed(){
		return state:get() == 3;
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
		Thread:mutexLock(handle: mutex);
		while { state:get() < 2 } {
			Thread:condWait(cond: cond, mutex: mutex);
		}
		if { !joined } then {
			joined: true;
			if { handle != 0 } then {
				Thread:threadJoin(handle: handle);
				handle: 0;
			}
		}
		Thread:mutexUnlock(handle: mutex);
	}

	## Waits for the task to finish and returns its result [T] (or re-raises its captured error).
	Function of T is await(){
		joinOnly();
		if { hasError } then {
			errorConsumed: true;
			Mem:raisePendingErrorAddr(addr: errorAddr);
			return resultVal;
		}
		return resultVal;
	}

	## Destroys native OS handles owned by this task.
	replace Function is destroy(){
		if { !joined && handle != 0 } then {
			Thread:threadJoin(handle: handle);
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
			Thread:mutexDestroy(handle: mutex);
			mutex: 0;
		}
	}
}
