#! Package base:sysabi:linux
#! Pure-Spec Linux [ThreadAbi] calling `libc.so.6` (`pthread_*`, `sched_*`) via `DynLib`.
#! Function pointers are resolved once into a lock-free immutable native table (`fnTable`).

Class of ThreadAbi is LinuxThreadAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', ThreadAbi],
		['base', 'sysabi', 'linux', LinuxThreadLayout]
	];

	# Native table slots (8 bytes each, 24 slots = 192 bytes):
	# 0: self, 1: getschedparam, 2: setschedparam, 3: sched_min, 4: sched_max, 5: sched_yield
	# 6: mutex_init, 7: mutex_destroy, 8: mutex_lock, 9: mutex_unlock
	# 10: cond_init, 11: cond_destroy, 12: cond_wait, 13: cond_signal, 14: cond_broadcast
	# 15: pthread_create, 16: pthread_join, 17: attr_init, 18: attr_destroy
	# 19: attr_getstacksize, 20: attr_setstacksize, 21: getrlimit, 22: getenv, 23: strtol
	held Int is fnTable: LinuxThreadAbi():buildTable();

	local Function of Int is resolveSym(Int is hLibc, Int is hPthread, String is name){
		local Int is f: DynLib:sym(handle: hLibc, name: name);
		if { f != 0 } then { return f; }
		if { hPthread != 0 } then { return DynLib:sym(handle: hPthread, name: name); }
		return 0;
	}

	## Allocates and populates the immutable `libc.so.6` / `libpthread.so.0` function-pointer table.
	Function of Int is buildTable(){
		local Int is hLibc: DynLib:open(path: 'libc.so.6');
		if { hLibc == 0 } then { return 0; }
		local Int is hPthread: DynLib:open(path: 'libpthread.so.0');
		local Int is t: Mem:alloc(bytes: 192);
		if { t == 0 } then {
			if { hPthread != 0 } then { DynLib:close(handle: hPthread); }
			DynLib:close(handle: hLibc);
			return 0;
		}
		Mem:storeI64(ptr: t, byteOffset: 0, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_SELF));
		Mem:storeI64(ptr: t, byteOffset: 8, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_GETSCHEDPARAM));
		Mem:storeI64(ptr: t, byteOffset: 16, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_SETSCHEDPARAM));
		Mem:storeI64(ptr: t, byteOffset: 24, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_SCHED_GET_PRIORITY_MIN));
		Mem:storeI64(ptr: t, byteOffset: 32, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_SCHED_GET_PRIORITY_MAX));
		Mem:storeI64(ptr: t, byteOffset: 40, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_SCHED_YIELD));
		Mem:storeI64(ptr: t, byteOffset: 48, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_MUTEX_INIT));
		Mem:storeI64(ptr: t, byteOffset: 56, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_MUTEX_DESTROY));
		Mem:storeI64(ptr: t, byteOffset: 64, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_MUTEX_LOCK));
		Mem:storeI64(ptr: t, byteOffset: 72, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_MUTEX_UNLOCK));
		Mem:storeI64(ptr: t, byteOffset: 80, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_COND_INIT));
		Mem:storeI64(ptr: t, byteOffset: 88, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_COND_DESTROY));
		Mem:storeI64(ptr: t, byteOffset: 96, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_COND_WAIT));
		Mem:storeI64(ptr: t, byteOffset: 104, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_COND_SIGNAL));
		Mem:storeI64(ptr: t, byteOffset: 112, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_COND_BROADCAST));
		Mem:storeI64(ptr: t, byteOffset: 120, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_CREATE));
		Mem:storeI64(ptr: t, byteOffset: 128, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_JOIN));
		Mem:storeI64(ptr: t, byteOffset: 136, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_ATTR_INIT));
		Mem:storeI64(ptr: t, byteOffset: 144, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_ATTR_DESTROY));
		Mem:storeI64(ptr: t, byteOffset: 152, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_ATTR_GETSTACKSIZE));
		Mem:storeI64(ptr: t, byteOffset: 160, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_PTHREAD_ATTR_SETSTACKSIZE));
		Mem:storeI64(ptr: t, byteOffset: 168, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_GETRLIMIT));
		Mem:storeI64(ptr: t, byteOffset: 176, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_GETENV));
		Mem:storeI64(ptr: t, byteOffset: 184, val: resolveSym(hLibc: hLibc, hPthread: hPthread, name: LinuxThreadLayout:SYM_STRTOL));
		return t;
	}

	## Flat C-ABI pthread entry trampoline executing a Spec task closure and tearing down thread ARC state.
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

	local Function of Int is fnAt(Int is slot){
		local Int is t: LinuxThreadAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Int is workerStackSize(Int is currentDefault){
		local Int is stackSz: 8388608;
		local Int is fRlimit: fnAt(slot: 21);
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
		local Int is fGetEnv: fnAt(slot: 22);
		local Int is fStrtol: fnAt(slot: 23);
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

	## Spawns a POSIX thread running [closureAddr] using runtime hook pointers at [hooksAddr].
	## Returns the heap-allocated `pthread_t` handle box, or `0` if executed inline on failure.
	Function of Int is threadSpawn(Int is closureAddr, Int is hooksAddr){
		if { closureAddr == 0 } then { return 0; }
		local Int is fCreate: fnAt(slot: 15);
		if { hooksAddr == 0 || fCreate == 0 } then {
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

		local Int is thBox: Mem:alloc(bytes: LinuxThreadLayout:SIZE_PTHREAD_T);
		local RawPtr is trampPtr: LinuxThreadAbi:threadTrampoline;
		local Int is rc: -1;
		if { thBox != 0 } then {
			local Int is fAttrInit: fnAt(slot: 17);
			local Int is fAttrDestroy: fnAt(slot: 18);
			local Int is fAttrGet: fnAt(slot: 19);
			local Int is fAttrSet: fnAt(slot: 20);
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

	## Joins the POSIX thread identified by [handle] and frees its handle box.
	Function is threadJoin(Int is handle){
		if { handle == 0 } then { return; }
		local Int is fJoin: fnAt(slot: 16);
		if { fJoin != 0 } then {
			local Int is tid: Mem:loadI64(ptr: handle, byteOffset: 0);
			DynLib:callI32(fJoin, tid, 0 as RawPtr);
		}
		Mem:free(ptr: handle);
	}

	replace Function of Int is currentId(){
		local Int is f: fnAt(slot: 0);
		if { f == 0 } then { return 0; }
		return DynLib:callI64(f);
	}

	replace Function is setPriority(Int is level){
		local Int is fSelf: fnAt(slot: 0);
		local Int is fGet: fnAt(slot: 1);
		local Int is fSet: fnAt(slot: 2);
		local Int is fMin: fnAt(slot: 3);
		local Int is fMax: fnAt(slot: 4);
		if { fSelf == 0 || fGet == 0 || fSet == 0 || fMin == 0 || fMax == 0 } then { return; }
		local Int is selfTid: DynLib:callI64(fSelf);
		local CStructBuf is polBox: (bytes: 8);
		local CStructBuf is spBox: (bytes: LinuxThreadLayout:SIZE_SCHED_PARAM);
		if { polBox:addr() != 0 && spBox:addr() != 0 &&
			DynLib:callI32(fGet, selfTid, polBox:addr() as RawPtr, spBox:addr() as RawPtr) == 0 } then {
			local Int is policy: polBox:getS32(offset: 0);
			local Int is lo: DynLib:callI32(fMin, policy);
			local Int is hi: DynLib:callI32(fMax, policy);
			if { hi > lo } then {
				local Int is mid: lo + (hi - lo) / 2;
				local Int is prio: if({ level < 0 }, { lo }, { if({ level > 0 }, { hi }, { mid }) });
				spBox:setI32(offset: LinuxThreadLayout:OFF_SCHED_PARAM_SCHED_PRIORITY, val: prio);
				DynLib:callI32(fSet, selfTid, policy, spBox:addr() as RawPtr);
			}
		}
		polBox:free();
		spBox:free();
	}

	replace Function is yield(){
		local Int is f: fnAt(slot: 5);
		if { f != 0 } then {
			DynLib:callI32(f);
		}
	}

	replace Function of Int is mutexCreate(){
		local Int is f: fnAt(slot: 6);
		if { f == 0 } then { return 0; }
		local Int is m: Mem:alloc(bytes: LinuxThreadLayout:SIZE_PTHREAD_MUTEX_T);
		if { m == 0 } then { return 0; }
		Mem:set(dst: m, byteVal: 0, bytes: LinuxThreadLayout:SIZE_PTHREAD_MUTEX_T);
		if { DynLib:callI32(f, m as RawPtr, 0 as RawPtr) != 0 } then {
			Mem:free(ptr: m);
			return 0;
		}
		return m;
	}

	replace Function is mutexDestroy(Int is handle){
		if { handle == 0 } then { return; }
		local Int is f: fnAt(slot: 7);
		if { f != 0 } then {
			DynLib:callI32(f, handle as RawPtr);
		}
		Mem:free(ptr: handle);
	}

	held Function is lockFast(Int is handle){
		if { handle == 0 } then { return; }
		local Int is t: LinuxThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 64);
		if { f != 0 } then { DynLib:callI32(f, handle as RawPtr); }
	}

	held Function is unlockFast(Int is handle){
		if { handle == 0 } then { return; }
		local Int is t: LinuxThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 72);
		if { f != 0 } then { DynLib:callI32(f, handle as RawPtr); }
	}

	held Function is waitFast(Int is cond, Int is mutex){
		if { cond == 0 || mutex == 0 } then { return; }
		local Int is t: LinuxThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 96);
		if { f != 0 } then { DynLib:callI32(f, cond as RawPtr, mutex as RawPtr); }
	}

	held Function is signalFast(Int is cond){
		if { cond == 0 } then { return; }
		local Int is t: LinuxThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 104);
		if { f != 0 } then { DynLib:callI32(f, cond as RawPtr); }
	}

	held Function is broadcastFast(Int is cond){
		if { cond == 0 } then { return; }
		local Int is t: LinuxThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 112);
		if { f != 0 } then { DynLib:callI32(f, cond as RawPtr); }
	}

	replace Function is mutexLock(Int is handle){
		LinuxThreadAbi:lockFast(handle: handle);
	}

	replace Function is mutexUnlock(Int is handle){
		LinuxThreadAbi:unlockFast(handle: handle);
	}

	replace Function of Int is condCreate(){
		local Int is f: fnAt(slot: 10);
		if { f == 0 } then { return 0; }
		local Int is c: Mem:alloc(bytes: LinuxThreadLayout:SIZE_PTHREAD_COND_T);
		if { c == 0 } then { return 0; }
		Mem:set(dst: c, byteVal: 0, bytes: LinuxThreadLayout:SIZE_PTHREAD_COND_T);
		if { DynLib:callI32(f, c as RawPtr, 0 as RawPtr) != 0 } then {
			Mem:free(ptr: c);
			return 0;
		}
		return c;
	}

	replace Function is condDestroy(Int is handle){
		if { handle == 0 } then { return; }
		local Int is f: fnAt(slot: 11);
		if { f != 0 } then {
			DynLib:callI32(f, handle as RawPtr);
		}
		Mem:free(ptr: handle);
	}

	replace Function is condWait(Int is cond, Int is mutex){
		LinuxThreadAbi:waitFast(cond: cond, mutex: mutex);
	}

	replace Function is condSignal(Int is cond){
		LinuxThreadAbi:signalFast(cond: cond);
	}

	replace Function is condBroadcast(Int is cond){
		LinuxThreadAbi:broadcastFast(cond: cond);
	}
}
