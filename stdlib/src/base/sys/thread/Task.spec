#! Package base:sys:thread
#! A concurrent task spawned within a [ThreadScope].
##
## Exposes the public task handle (`isDone()`, `isFailed()`, `await()`) while
## delegating OS thread and synchronization internals to the package-private
## `contained Class` [TaskCore].

Class is Task of T{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', TaskCore],
		['base', 'sys', as Mem()]
	];

	TaskCore is core;
	local T is resultVal;

	## Initializes a [Task] backed by package-private [core].
	replace Function is init(TaskCore is core){
		:core: core;
	}

	## Completes this task with [value] and wakes all waiting threads.
	## Requires the package-private [TaskCore] capability token.
	Function is complete(TaskCore is token, T is value){
		token:lock();
		resultVal: value;
		token:markDoneLocked();
		token:unlock();
	}

	## True when the task has completed (either normally or with an error).
	Function of Boolean is isDone(){
		return core:isDone();
	}

	## True when the task terminated with an unhandled error.
	Function of Boolean is isFailed(){
		return core:isFailed();
	}

	## Returns the raw address of any captured error object from the worker thread.
	Function of Int is getErrorAddr(){
		return core:getErrorAddr();
	}

	## Returns any captured error object from the worker thread.
	Function of Any is getError(){
		return core:getError();
	}

	## True when the task's error has already been consumed by `await()` or `joinAll()`.
	Function of Boolean is isErrorConsumed(){
		return core:isErrorConsumed();
	}

	## Waits for the task to finish and returns its result [T] (or re-raises its captured error).
	Function of T is await(){
		core:joinOnly();
		if { core:hasCapturedError() } then {
			core:markErrorConsumed();
			Mem:raisePendingErrorAddr(addr: core:getErrorAddr());
			return resultVal;
		}
		return resultVal;
	}
}
