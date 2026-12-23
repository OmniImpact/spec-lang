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
		['base', 'sys', [as Mem(), as DynLib(), Process]],
		['base', 'sysabi', 'linux', LinuxThreadAbi],
		['base', 'sysabi', 'macos', MacOsThreadAbi],
		['base', 'sysabi', 'windows', WindowsThreadAbi],
		['base', 'sysinternal', Thread]
	];

	held Int is rtHooks: Thread:initRtHooks();
	held LinuxThreadAbi is linAbi: ();
	held MacOsThreadAbi is macAbi: ();
	held WindowsThreadAbi is winAbi: ();
	held Int is fnMutexLock: Thread:resolveFastFn(which: 0);
	held Int is fnMutexUnlock: Thread:resolveFastFn(which: 1);
	held Int is fnCondWait: Thread:resolveFastFn(which: 2);
	held Int is fnCondSignal: Thread:resolveFastFn(which: 3);
	held Int is fnCondBroadcast: Thread:resolveFastFn(which: 4);

	local held Function of Int is resolveFastFn(Int is which){
		if { Process:isLinux } then { return Thread:linAbi:fastFn(which: which); }
		if { Process:isMacOs } then { return Thread:macAbi:fastFn(which: which); }
		return Thread:winAbi:fastFn(which: which);
	}

	local held Function of Int is initRtHooks(){
		local Int is buf: Mem:alloc(bytes: 56);
		if { buf == 0 } then { return 0; }
		Mem:set(dst: buf, byteVal: 0, bytes: 56);
		base:sysinternal:Thread:thread_rt_hooks(out_addr: buf);
		return buf;
	}

	## Spawns an OS thread executing [task] and returns its thread handle (`0` if run inline).
	Function of Int is spawn(Function is task){
		if { Process:isLinux } then {
			return Thread:linAbi:threadSpawn(closureAddr: Mem:objToAddr(obj: task), hooksAddr: Thread:rtHooks);
		}
		if { Process:isMacOs } then {
			return Thread:macAbi:threadSpawn(closureAddr: Mem:objToAddr(obj: task), hooksAddr: Thread:rtHooks);
		}
		return Thread:winAbi:threadSpawn(closureAddr: Mem:objToAddr(obj: task), hooksAddr: Thread:rtHooks);
	}

	## Waits for the OS thread [handle] to finish and frees its handle.
	Function is join(Int is handle){
		if { Process:isLinux } then {
			Thread:linAbi:threadJoin(handle: handle);
		} else if { Process:isMacOs } then {
			Thread:macAbi:threadJoin(handle: handle);
		} else {
			Thread:winAbi:threadJoin(handle: handle);
		}
	}

	## Allocates and initializes an OS mutex.
	Function of Int is mutexCreate(){
		if { Process:isLinux } then { return Thread:linAbi:mutexCreate(); }
		if { Process:isMacOs } then { return Thread:macAbi:mutexCreate(); }
		return Thread:winAbi:mutexCreate();
	}

	## Destroys and frees an OS mutex [handle].
	Function is mutexDestroy(Int is handle){
		if { Process:isLinux } then {
			Thread:linAbi:mutexDestroy(handle: handle);
		} else if { Process:isMacOs } then {
			Thread:macAbi:mutexDestroy(handle: handle);
		} else {
			Thread:winAbi:mutexDestroy(handle: handle);
		}
	}

	## Acquires an OS mutex [handle].
	Function is mutexLock(Int is handle){
		if { handle == 0 } then { return; }
		local Int is f: Thread:fnMutexLock;
		if { f == 0 } then { return; }
		if { Process:isWindows } then {
			DynLib:callVoid(f, handle as RawPtr);
		} else {
			DynLib:callI32(f, handle as RawPtr);
		}
	}

	## Releases an OS mutex [handle].
	Function is mutexUnlock(Int is handle){
		if { handle == 0 } then { return; }
		local Int is f: Thread:fnMutexUnlock;
		if { f == 0 } then { return; }
		if { Process:isWindows } then {
			DynLib:callVoid(f, handle as RawPtr);
		} else {
			DynLib:callI32(f, handle as RawPtr);
		}
	}

	## Returns a unique identifier for the calling OS thread.
	Function of Int is currentId(){
		if { Process:isLinux } then { return Thread:linAbi:currentId(); }
		if { Process:isMacOs } then { return Thread:macAbi:currentId(); }
		return Thread:winAbi:currentId();
	}

	## Hints the calling OS thread's scheduling priority (`-1` = LOW, `0` = NORMAL, `1` = HIGH).
	Function is setPriority(Int is level){
		if { Process:isLinux } then {
			Thread:linAbi:setPriority(level: level);
		} else if { Process:isMacOs } then {
			Thread:macAbi:setPriority(level: level);
		} else {
			Thread:winAbi:setPriority(level: level);
		}
	}

	## Yields execution of the calling OS thread to the OS scheduler.
	Function is yield(){
		if { Process:isLinux } then {
			Thread:linAbi:yield();
		} else if { Process:isMacOs } then {
			Thread:macAbi:yield();
		} else {
			Thread:winAbi:yield();
		}
	}

	## Allocates and initializes an OS condition variable.
	Function of Int is condCreate(){
		if { Process:isLinux } then { return Thread:linAbi:condCreate(); }
		if { Process:isMacOs } then { return Thread:macAbi:condCreate(); }
		return Thread:winAbi:condCreate();
	}

	## Destroys and frees an OS condition variable [handle].
	Function is condDestroy(Int is handle){
		if { Process:isLinux } then {
			Thread:linAbi:condDestroy(handle: handle);
		} else if { Process:isMacOs } then {
			Thread:macAbi:condDestroy(handle: handle);
		} else {
			Thread:winAbi:condDestroy(handle: handle);
		}
	}

	## Atomically releases [mutex] and waits on condition variable [cond], re-acquiring [mutex] before returning.
	Function is condWait(Int is cond, Int is mutex){
		if { cond == 0 || mutex == 0 } then { return; }
		local Int is f: Thread:fnCondWait;
		if { f == 0 } then { return; }
		if { Process:isWindows } then {
			DynLib:callI32(f, cond as RawPtr, mutex as RawPtr, (-1) as Int32);
		} else {
			DynLib:callI32(f, cond as RawPtr, mutex as RawPtr);
		}
	}

	## Wakes one thread waiting on condition variable [cond].
	Function is condSignal(Int is cond){
		if { cond == 0 } then { return; }
		local Int is f: Thread:fnCondSignal;
		if { f == 0 } then { return; }
		if { Process:isWindows } then {
			DynLib:callVoid(f, cond as RawPtr);
		} else {
			DynLib:callI32(f, cond as RawPtr);
		}
	}

	## Wakes all threads waiting on condition variable [cond].
	Function is condBroadcast(Int is cond){
		if { cond == 0 } then { return; }
		local Int is f: Thread:fnCondBroadcast;
		if { f == 0 } then { return; }
		if { Process:isWindows } then {
			DynLib:callVoid(f, cond as RawPtr);
		} else {
			DynLib:callI32(f, cond as RawPtr);
		}
	}
}
