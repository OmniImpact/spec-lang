#! Package base:sysabi:linux
#! Pure-Spec Linux [ThreadAbi] using direct Linux syscalls (`SYS_futex`, `SYS_gettid`,
#! `SYS_sched_yield`, `SYS_setpriority`) for synchronization and thread identity/scheduling.
#! Thread spawn/join uses native runtime `SYS_clone` hooks when provided (`specnative`),
#! falling back to `pthread_create`/`pthread_join` via `DynLib` when glibc owns `fs:0` (`specllvm`).

Class of ThreadAbi is LinuxThreadAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Syscall()]],
		['base', 'sysabi', 'interfaces', ThreadAbi],
		['base', 'sysabi', 'linux', LinuxThreadLayout]
	];

	held Int is SYS_SCHED_YIELD: 24;
	held Int is SYS_SETPRIORITY: 141;
	held Int is SYS_GETTID: 186;
	held Int is SYS_FUTEX: 202;
	held Int is FUTEX_WAIT_PRIVATE: 128;
	held Int is FUTEX_WAKE_PRIVATE: 129;
	held Int is PRIO_PROCESS: 0;

	# Pthread-spawn fallback table (9 slots = 72 bytes, used only when native clone hooks are absent):
	# 0: pthread_create, 1: pthread_join, 2: attr_init, 3: attr_destroy
	# 4: attr_getstacksize, 5: attr_setstacksize, 6: getrlimit, 7: getenv, 8: strtol
	held Int is fnTable: LinuxThreadAbi():buildTable();

	local Function of Int is resolveSym(Int is hLibc, Int is hPthread, String is name){
		local Int is f: DynLib:sym(handle: hLibc, name: name);
		if { f != 0 } then { return f; }
		if { hPthread != 0 } then { return DynLib:sym(handle: hPthread, name: name); }
		return 0;
	}

	## Allocates and populates the immutable `libc.so.6` / `libpthread.so.0` spawn fallback table.
	Function of Int is buildTable(){
		local Int is hLibc: DynLib:open(path: 'libc.so.6');
		if { hLibc == 0 } then { return 0; }
		local Int is hPthread: DynLib:open(path: 'libpthread.so.0');
		local Int is t: Mem:alloc(bytes: 72);
		if { t == 0 } then {
			if { hPthread != 0 } then { DynLib:close(handle: hPthread); }
			DynLib:close(handle: hLibc);
			return 0;
		}
		Mem:storeI64(ptr: t, byteOffset: 0, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_CREATE));
		Mem:storeI64(ptr: t, byteOffset: 8, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_JOIN));
		Mem:storeI64(ptr: t, byteOffset: 16, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_ATTR_INIT));
		Mem:storeI64(ptr: t, byteOffset: 24, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_ATTR_DESTROY));
		Mem:storeI64(ptr: t, byteOffset: 32, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_ATTR_GETSTACKSIZE));
		Mem:storeI64(ptr: t, byteOffset: 40, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_ATTR_SETSTACKSIZE));
		Mem:storeI64(ptr: t, byteOffset: 48, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_GETRLIMIT));
		Mem:storeI64(ptr: t, byteOffset: 56, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_GETENV));
		Mem:storeI64(ptr: t, byteOffset: 64, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_STRTOL));
		return t;
	}

	## Flat C-ABI thread entry trampoline executing a Spec task closure and tearing down thread ARC state.
	held Function of RawPtr is threadTrampoline(RawPtr is ctxPtr){
		local Int is ctx: ctxPtr as Int;
		if { ctx == 0 } then { return 0 as RawPtr; }
		local Int is fnSeed: Mem:loadI64(ptr: ctx, byteOffset: 32);
		if { fnSeed != 0 } then {
			DynLib:callVoid(fnSeed, Mem:loadI64(ptr: ctx, byteOffset: 24));
		}
		local Int is clsFn: Mem:loadI64(ptr: ctx, byteOffset: 0);
		if { clsFn != 0 } then {
			DynLib:callVoid(clsFn, Mem:loadI64(ptr: ctx, byteOffset: 8) as RawPtr);
		}
		local Int is closureAddr: Mem:loadI64(ptr: ctx, byteOffset: 16);
		local Int is fnRelease: Mem:loadI64(ptr: ctx, byteOffset: 40);
		if { closureAddr != 0 && fnRelease != 0 } then {
			DynLib:callVoid(fnRelease, 0 as RawPtr, closureAddr);
		}
		local Int is fnPoolCleanup: Mem:loadI64(ptr: ctx, byteOffset: 48);
		if { fnPoolCleanup != 0 } then {
			DynLib:callVoid(fnPoolCleanup);
		}
		local Int is fnLeave: Mem:loadI64(ptr: ctx, byteOffset: 56);
		if { fnLeave != 0 } then {
			DynLib:callVoid(fnLeave);
		}
		Mem:free(ptr: ctx);
		return 0 as RawPtr;
	}

	## Flat C-ABI 3-state futex mutex lock (0 = unlocked, 1 = locked, 2 = contended).
	held Function of Int is futexMutexLock(RawPtr is mPtr){
		local Int is addr: mPtr as Int;
		if { addr == 0 } then { return 0; }
		if { Mem:atomicCasI64(addr: addr, expected: 0, desired: 1) } then { return 0; }
		while { true } {
			local Int is cur: Mem:atomicLoadI64(addr: addr);
			if { cur == 0 } then {
				if { Mem:atomicCasI64(addr: addr, expected: 0, desired: 2) } then {
					return 0;
				}
			} else {
				if { cur == 1 } then {
					Mem:atomicCasI64(addr: addr, expected: 1, desired: 2);
				}
				if { Mem:atomicLoadI64(addr: addr) == 2 } then {
					Syscall:call5(
						nr: LinuxThreadAbi:SYS_FUTEX,
						a1: addr,
						a2: LinuxThreadAbi:FUTEX_WAIT_PRIVATE,
						a3: 2,
						a4: 0,
						a5: 0
					);
				}
			}
		}
		return 0;
	}

	## Flat C-ABI 3-state futex mutex unlock.
	held Function of Int is futexMutexUnlock(RawPtr is mPtr){
		local Int is addr: mPtr as Int;
		if { addr == 0 } then { return 0; }
		if { Mem:atomicCasI64(addr: addr, expected: 1, desired: 0) } then { return 0; }
		Mem:atomicStoreI64(addr: addr, val: 0);
		Syscall:call5(
			nr: LinuxThreadAbi:SYS_FUTEX,
			a1: addr,
			a2: LinuxThreadAbi:FUTEX_WAKE_PRIVATE,
			a3: 1,
			a4: 0,
			a5: 0
		);
		return 0;
	}

	## Flat C-ABI sequence-counter futex condition variable wait.
	held Function of Int is futexCondWait(RawPtr is cPtr, RawPtr is mPtr){
		local Int is cAddr: cPtr as Int;
		local Int is mAddr: mPtr as Int;
		if { cAddr == 0 || mAddr == 0 } then { return 0; }
		local Int is seq: Mem:atomicLoadI32(addr: cAddr);
		LinuxThreadAbi:futexMutexUnlock(mPtr: mPtr);
		Syscall:call5(
			nr: LinuxThreadAbi:SYS_FUTEX,
			a1: cAddr,
			a2: LinuxThreadAbi:FUTEX_WAIT_PRIVATE,
			a3: seq,
			a4: 0,
			a5: 0
		);
		LinuxThreadAbi:futexMutexLock(mPtr: mPtr);
		return 0;
	}

	## Flat C-ABI sequence-counter futex condition variable signal (wakes one waiter).
	held Function of Int is futexCondSignal(RawPtr is cPtr){
		local Int is cAddr: cPtr as Int;
		if { cAddr == 0 } then { return 0; }
		Mem:atomicAddI32(addr: cAddr, delta: 1);
		Syscall:call5(
			nr: LinuxThreadAbi:SYS_FUTEX,
			a1: cAddr,
			a2: LinuxThreadAbi:FUTEX_WAKE_PRIVATE,
			a3: 1,
			a4: 0,
			a5: 0
		);
		return 0;
	}

	## Flat C-ABI sequence-counter futex condition variable broadcast (wakes all waiters).
	held Function of Int is futexCondBroadcast(RawPtr is cPtr){
		local Int is cAddr: cPtr as Int;
		if { cAddr == 0 } then { return 0; }
		Mem:atomicAddI32(addr: cAddr, delta: 1);
		Syscall:call5(
			nr: LinuxThreadAbi:SYS_FUTEX,
			a1: cAddr,
			a2: LinuxThreadAbi:FUTEX_WAKE_PRIVATE,
			a3: 2147483647,
			a4: 0,
			a5: 0
		);
		return 0;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: LinuxThreadAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Int is workerStackSize(Int is currentDefault){
		local Int is stackSz: 8388608;
		local Int is fRlimit: fnAt(slot: 6);
		if { fRlimit != 0 } then {
			local CStructBuf is rlBox: (bytes: LinuxThreadLayout:SIZE_RLIMIT);
			if { rlBox:addr() != 0 && DynLib:callI32(fRlimit, LinuxThreadLayout:RLIMIT_STACK, rlBox:addr() as RawPtr) == 0 } then {
				local Int is rlim: rlBox:getI64(offset: LinuxThreadLayout:OFF_RLIMIT_RLIM_CUR);
				if { rlim > 0 && rlim != -1 } then {
					if { rlim > 67108864 } then { rlim: 67108864; }
					if { rlim >= 2097152 } then { stackSz: rlim; }
				}
			}
			rlBox:free();
		}
		local Boolean is hasEnv: false;
		local Int is fGetEnv: fnAt(slot: 7);
		local Int is fStrtol: fnAt(slot: 8);
		if { fGetEnv != 0 && fStrtol != 0 } then {
			local Int is envKey: CStructBuf:allocCStr(s: 'SPEC_THREAD_STACK_KB');
			if { envKey != 0 } then {
				local Int is envVal: DynLib:callPtr(fGetEnv, envKey as RawPtr) as Int;
				Mem:free(ptr: envKey);
				if { envVal != 0 && Mem:loadByte(ptr: envVal, byteOffset: 0) != 0 } then {
					hasEnv: true;
					local Int is kb: DynLib:callI64(fStrtol, envVal as RawPtr, 0 as RawPtr, 10);
					if { kb > 0 } then {
						if { kb > 65536 } then { kb: 65536; }
						stackSz: kb * 1024;
					}
				}
			}
		}
		if { stackSz < 16384 } then { stackSz: 16384; }
		stackSz: ((stackSz + 4095) / 4096) * 4096;
		if { currentDefault > stackSz && !hasEnv } then { return currentDefault; }
		return stackSz;
	}

	local Function is runClosureInline(Int is closureAddr){
		if { closureAddr == 0 } then { return; }
		local Int is clsFn: Mem:loadI64(ptr: closureAddr, byteOffset: 0);
		if { clsFn != 0 } then {
			DynLib:callVoid(clsFn, Mem:loadI64(ptr: closureAddr, byteOffset: 8) as RawPtr);
		}
	}

	local Function of Int is spawnPthread(Int is thBox, RawPtr is trampPtr, Int is ctx){
		local Int is fCreate: fnAt(slot: 0);
		local Int is fAttrInit: fnAt(slot: 2);
		local Int is fAttrDestroy: fnAt(slot: 3);
		local Int is fAttrGet: fnAt(slot: 4);
		local Int is fAttrSet: fnAt(slot: 5);
		local Int is rc: -1;
		local CStructBuf is attr: (bytes: LinuxThreadLayout:SIZE_PTHREAD_ATTR_T);
		if { fAttrInit != 0 && fAttrDestroy != 0 && attr:addr() != 0 &&
			DynLib:callI32(fAttrInit, attr:addr() as RawPtr) == 0 } then {
			local Int is defSz: 0;
			if { fAttrGet != 0 } then {
				local CStructBuf is szBox: (bytes: 8);
				if { szBox:addr() != 0 && DynLib:callI32(fAttrGet, attr:addr() as RawPtr, szBox:addr() as RawPtr) == 0 } then {
					defSz: szBox:getI64(offset: 0);
				}
				szBox:free();
			}
			local Int is targetSz: workerStackSize(currentDefault: defSz);
			if { targetSz != defSz && fAttrSet != 0 } then {
				DynLib:callI32(fAttrSet, attr:addr() as RawPtr, targetSz);
			}
			rc: DynLib:callI32(fCreate, thBox as RawPtr, attr:addr() as RawPtr, trampPtr, ctx as RawPtr);
			DynLib:callI32(fAttrDestroy, attr:addr() as RawPtr);
		} else {
			rc: DynLib:callI32(fCreate, thBox as RawPtr, 0 as RawPtr, trampPtr, ctx as RawPtr);
		}
		attr:free();
		return rc;
	}

	## Spawns an OS thread running [closureAddr] using runtime hook pointers at [hooksAddr].
	## Uses native `SYS_clone` hooks when available, otherwise `pthread_create`.
	## Returns a 16-byte handle box `[rawHandle, nativeJoinFn]`, or `0` if executed inline on failure.
	Function of Int is threadSpawn(Int is closureAddr, Int is hooksAddr){
		if { closureAddr == 0 } then { return 0; }
		local Int is fnNativeSpawn: if({ hooksAddr != 0 }, { Mem:loadI64(ptr: hooksAddr, byteOffset: 56) }, { 0 });
		local Int is fnNativeJoin: if({ hooksAddr != 0 }, { Mem:loadI64(ptr: hooksAddr, byteOffset: 64) }, { 0 });
		local Int is fCreate: fnAt(slot: 0);
		if { hooksAddr == 0 || (fnNativeSpawn == 0 && fCreate == 0) } then {
			runClosureInline(closureAddr: closureAddr);
			return 0;
		}
		local Int is fnSeed: Mem:loadI64(ptr: hooksAddr, byteOffset: 0);
		local Int is fnRetain: Mem:loadI64(ptr: hooksAddr, byteOffset: 8);
		local Int is fnRelease: Mem:loadI64(ptr: hooksAddr, byteOffset: 16);
		local Int is fnPoolCleanup: Mem:loadI64(ptr: hooksAddr, byteOffset: 24);
		local Int is fnEnter: Mem:loadI64(ptr: hooksAddr, byteOffset: 32);
		local Int is fnLeave: Mem:loadI64(ptr: hooksAddr, byteOffset: 40);
		local Int is fnNextSeq: Mem:loadI64(ptr: hooksAddr, byteOffset: 48);

		local Int is ctx: Mem:alloc(bytes: 64);
		if { ctx == 0 } then {
			runClosureInline(closureAddr: closureAddr);
			return 0;
		}
		local Int is seq: if({ fnNextSeq != 0 }, { DynLib:callI64(fnNextSeq) }, { 1 });
		Mem:storeI64(ptr: ctx, byteOffset: 0, val: Mem:loadI64(ptr: closureAddr, byteOffset: 0));
		Mem:storeI64(ptr: ctx, byteOffset: 8, val: Mem:loadI64(ptr: closureAddr, byteOffset: 8));
		Mem:storeI64(ptr: ctx, byteOffset: 16, val: closureAddr);
		Mem:storeI64(ptr: ctx, byteOffset: 24, val: seq);
		Mem:storeI64(ptr: ctx, byteOffset: 32, val: fnSeed);
		Mem:storeI64(ptr: ctx, byteOffset: 40, val: fnRelease);
		Mem:storeI64(ptr: ctx, byteOffset: 48, val: fnPoolCleanup);
		Mem:storeI64(ptr: ctx, byteOffset: 56, val: fnLeave);

		if { fnRetain != 0 } then { DynLib:callI64(fnRetain, 0 as RawPtr, closureAddr); }
		if { fnEnter != 0 } then { DynLib:callVoid(fnEnter); }

		local Int is thBox: Mem:alloc(bytes: 16);
		local RawPtr is trampPtr: LinuxThreadAbi:threadTrampoline;
		local Int is rc: -1;
		if { thBox != 0 } then {
			if { fnNativeSpawn != 0 } then {
				local Int is stackSz: workerStackSize(currentDefault: 0);
				local Int is rawHandle: DynLib:callI64(fnNativeSpawn, trampPtr, ctx as RawPtr, stackSz);
				if { rawHandle != 0 } then {
					Mem:storeI64(ptr: thBox, byteOffset: 0, val: rawHandle);
					Mem:storeI64(ptr: thBox, byteOffset: 8, val: fnNativeJoin);
					rc: 0;
				}
			} else {
				Mem:storeI64(ptr: thBox, byteOffset: 8, val: 0);
				rc: spawnPthread(thBox: thBox, trampPtr: trampPtr, ctx: ctx);
			}
		}
		if { rc != 0 } then {
			if { thBox != 0 } then { Mem:free(ptr: thBox); }
			runClosureInline(closureAddr: closureAddr);
			if { fnRelease != 0 } then { DynLib:callVoid(fnRelease, 0 as RawPtr, closureAddr); }
			if { fnLeave != 0 } then { DynLib:callVoid(fnLeave); }
			Mem:free(ptr: ctx);
			return 0;
		}
		return thBox;
	}

	## Joins the OS thread identified by [handle] and frees its handle box.
	Function is threadJoin(Int is handle){
		if { handle == 0 } then { return; }
		local Int is raw: Mem:loadI64(ptr: handle, byteOffset: 0);
		local Int is fnNativeJoin: Mem:loadI64(ptr: handle, byteOffset: 8);
		if { fnNativeJoin != 0 } then {
			DynLib:callVoid(fnNativeJoin, raw);
		} else {
			local Int is fJoin: fnAt(slot: 1);
			if { fJoin != 0 } then {
				DynLib:callI32(fJoin, raw, 0 as RawPtr);
			}
		}
		Mem:free(ptr: handle);
	}

	replace Function of Int is currentId(){
		return Syscall:call5(nr: LinuxThreadAbi:SYS_GETTID);
	}

	replace Function is setPriority(Int is level){
		local Int is niceVal: if({ level < 0 }, { 10 }, { if({ level > 0 }, { -5 }, { 0 }) });
		Syscall:call5(nr: LinuxThreadAbi:SYS_SETPRIORITY, a1: LinuxThreadAbi:PRIO_PROCESS, a2: 0, a3: niceVal);
	}

	replace Function is yield(){
		Syscall:call5(nr: LinuxThreadAbi:SYS_SCHED_YIELD);
	}

	replace Function of Int is mutexCreate(){
		local Int is m: Mem:alloc(bytes: 8);
		if { m == 0 } then { return 0; }
		Mem:atomicStoreI64(addr: m, val: 0);
		return m;
	}

	replace Function is mutexDestroy(Int is handle){
		if { handle == 0 } then { return; }
		Mem:free(ptr: handle);
	}

	replace Function of Int is fastFn(Int is which){
		if { which == 0 } then { return LinuxThreadAbi:futexMutexLock as Int; }
		if { which == 1 } then { return LinuxThreadAbi:futexMutexUnlock as Int; }
		if { which == 2 } then { return LinuxThreadAbi:futexCondWait as Int; }
		if { which == 3 } then { return LinuxThreadAbi:futexCondSignal as Int; }
		if { which == 4 } then { return LinuxThreadAbi:futexCondBroadcast as Int; }
		return 0;
	}

	replace Function is mutexLock(Int is handle){
		LinuxThreadAbi:futexMutexLock(mPtr: handle as RawPtr);
	}

	replace Function is mutexUnlock(Int is handle){
		LinuxThreadAbi:futexMutexUnlock(mPtr: handle as RawPtr);
	}

	replace Function of Int is condCreate(){
		local Int is c: Mem:alloc(bytes: 8);
		if { c == 0 } then { return 0; }
		Mem:atomicStoreI64(addr: c, val: 0);
		return c;
	}

	replace Function is condDestroy(Int is handle){
		if { handle == 0 } then { return; }
		Mem:free(ptr: handle);
	}

	replace Function is condWait(Int is cond, Int is mutex){
		LinuxThreadAbi:futexCondWait(cPtr: cond as RawPtr, mPtr: mutex as RawPtr);
	}

	replace Function is condSignal(Int is cond){
		LinuxThreadAbi:futexCondSignal(cPtr: cond as RawPtr);
	}

	replace Function is condBroadcast(Int is cond){
		LinuxThreadAbi:futexCondBroadcast(cPtr: cond as RawPtr);
	}
}
