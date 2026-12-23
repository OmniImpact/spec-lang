#! Package base:sysabi:windows
#! Pure-Spec Windows [ThreadAbi] calling `kernel32.dll` (`CRITICAL_SECTION`, `CONDITION_VARIABLE`, `CreateThread`) via `DynLib`.
#! Function pointers are resolved once into a lock-free immutable native table (`fnTable`).

Class of ThreadAbi is WindowsThreadAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', ThreadAbi],
		['base', 'sysabi', 'windows', WindowsThreadLayout]
	];

	# Native table slots (8 bytes each, 16 slots = 128 bytes):
	# 0: GetCurrentThreadId, 1: GetCurrentThread, 2: SetThreadPriority, 3: SwitchToThread
	# 4: InitializeCriticalSection, 5: DeleteCriticalSection, 6: EnterCriticalSection, 7: LeaveCriticalSection
	# 8: InitializeConditionVariable, 9: SleepConditionVariableCS, 10: WakeConditionVariable, 11: WakeAllConditionVariable
	# 12: CreateThread, 13: WaitForSingleObject, 14: CloseHandle, 15: GetEnvironmentVariableA
	held Int is fnTable: WindowsThreadAbi():buildTable();

	## Allocates and populates the immutable `kernel32.dll` function-pointer table.
	Function of Int is buildTable(){
		local Int is h: DynLib:open(path: 'kernel32.dll');
		if { h == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 128);
		if { t == 0 } then {
			DynLib:close(handle: h);
			return 0;
		}
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_GETCURRENTTHREADID));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_GETCURRENTTHREAD));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_SETTHREADPRIORITY));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_SWITCHTOTHREAD));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_INITIALIZECRITICALSECTION));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_DELETECRITICALSECTION));
		Mem:storeI64(ptr: t, byteOffset: 48, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_ENTERCRITICALSECTION));
		Mem:storeI64(ptr: t, byteOffset: 56, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_LEAVECRITICALSECTION));
		Mem:storeI64(ptr: t, byteOffset: 64, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_INITIALIZECONDITIONVARIABLE));
		Mem:storeI64(ptr: t, byteOffset: 72, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_SLEEPCONDITIONVARIABLECS));
		Mem:storeI64(ptr: t, byteOffset: 80, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_WAKECONDITIONVARIABLE));
		Mem:storeI64(ptr: t, byteOffset: 88, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_WAKEALLCONDITIONVARIABLE));
		Mem:storeI64(ptr: t, byteOffset: 96, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_CREATETHREAD));
		Mem:storeI64(ptr: t, byteOffset: 104, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_WAITFORSINGLEOBJECT));
		Mem:storeI64(ptr: t, byteOffset: 112, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_CLOSEHANDLE));
		Mem:storeI64(ptr: t, byteOffset: 120, val: DynLib:sym(handle: h, name: WindowsThreadLayout:SYM_GETENVIRONMENTVARIABLEA));
		return t;
	}

	## Flat C-ABI Win32 thread entry trampoline (`LPTHREAD_START_ROUTINE`).
	held Function of Int32 is threadTrampoline(RawPtr is ctxPtr){
		local Int is ctx: ctxPtr as Int;
		if { ctx == 0 } then { return 0 as Int32; }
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
		return 0 as Int32;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsThreadAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Int is parsePositiveInt(Int is buf, Int is n){
		local Int is v: 0;
		local Int is i: 0;
		while { i < n } {
			local Int is b: Mem:loadByte(ptr: buf, byteOffset: i) & 255;
			if { b < 48 || b > 57 } then { return v; }
			v: v * 10 + (b - 48);
			i++;
		}
		return v;
	}

	local Function of Int is workerStackSize(){
		# Default 8 MiB worker stack (matching Linux/macOS).
		local Int is stackSz: 8388608;
		local Int is fGetEnv: fnAt(slot: 15);
		if { fGetEnv != 0 } then {
			local Int is envKey: CStructBuf:allocCStr(s: 'SPEC_THREAD_STACK_KB');
			local Int is valBuf: Mem:alloc(bytes: 64);
			if { envKey != 0 && valBuf != 0 } then {
				local Int is n: DynLib:callU32(fGetEnv, envKey as RawPtr, valBuf as RawPtr, 64 as Int32) & 4294967295;
				if { n > 0 && n < 64 } then {
					local Int is kb: parsePositiveInt(buf: valBuf, n: n);
					if { kb > 0 } then {
						if { kb > 65536 } then { kb: 65536; }
						stackSz: kb * 1024;
					}
				}
			}
			if { envKey != 0 } then { Mem:free(ptr: envKey); }
			if { valBuf != 0 } then { Mem:free(ptr: valBuf); }
		}
		if { stackSz < 65536 } then { stackSz: 65536; }
		return ((stackSz + 4095) / 4096) * 4096;
	}

	local Function is runClosureInline(Int is closureAddr){
		if { closureAddr == 0 } then { return; }
		local Int is clsFn: Mem:loadI64(ptr: closureAddr, byteOffset: 0);
		if { clsFn != 0 } then {
			DynLib:callVoid(clsFn, Mem:loadI64(ptr: closureAddr, byteOffset: 8) as RawPtr);
		}
	}

	## Spawns a Win32 thread running [closureAddr] using runtime hook pointers at [hooksAddr].
	## Returns the Win32 thread `HANDLE`, or `0` if executed inline on failure.
	Function of Int is threadSpawn(Int is closureAddr, Int is hooksAddr){
		if { closureAddr == 0 } then { return 0; }
		local Int is fCreate: fnAt(slot: 12);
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

		local Int is stackSz: workerStackSize();
		local RawPtr is trampPtr: WindowsThreadAbi:threadTrampoline;
		local Int is hThread: DynLib:callPtr(
			fCreate,
			0 as RawPtr,
			stackSz,
			trampPtr,
			ctx as RawPtr,
			0 as Int32,
			0 as RawPtr
		) as Int;
		if { hThread == 0 } then {
			# Run inline WITHOUT fnPoolCleanup so the caller's TLS pool/slab stays intact.
			runClosureInline(closureAddr: closureAddr);
			if { fnRelease != 0 } then { DynLib:callVoid(fnRelease, 0 as RawPtr, closureAddr); }
			if { fnLeave != 0 } then { DynLib:callVoid(fnLeave); }
			Mem:free(ptr: ctx);
			return 0;
		}
		return hThread;
	}

	## Joins the Win32 thread identified by [handle] and closes its `HANDLE`.
	Function is threadJoin(Int is handle){
		if { handle == 0 } then { return; }
		local Int is fWait: fnAt(slot: 13);
		local Int is fClose: fnAt(slot: 14);
		if { fWait != 0 } then {
			DynLib:callU32(fWait, handle as RawPtr, WindowsThreadLayout:INFINITE as Int32);
		}
		if { fClose != 0 } then {
			DynLib:callI32(fClose, handle as RawPtr);
		}
	}

	replace Function of Int is currentId(){
		local Int is f: fnAt(slot: 0);
		if { f == 0 } then { return 0; }
		return DynLib:callU32(f) & 4294967295;
	}

	replace Function is setPriority(Int is level){
		local Int is fCur: fnAt(slot: 1);
		local Int is fSet: fnAt(slot: 2);
		if { fCur == 0 || fSet == 0 } then { return; }
		local RawPtr is hCur: DynLib:callPtr(fCur);
		if { level < 0 } then {
			DynLib:callI32(fSet, hCur, WindowsThreadLayout:THREAD_PRIORITY_BELOW_NORMAL & 4294967295);
		} else if { level > 0 } then {
			DynLib:callI32(fSet, hCur, WindowsThreadLayout:THREAD_PRIORITY_ABOVE_NORMAL & 4294967295);
		} else {
			DynLib:callI32(fSet, hCur, WindowsThreadLayout:THREAD_PRIORITY_NORMAL & 4294967295);
		}
	}

	replace Function is yield(){
		local Int is f: fnAt(slot: 3);
		if { f != 0 } then {
			DynLib:callI32(f);
		}
	}

	replace Function of Int is mutexCreate(){
		local Int is f: fnAt(slot: 4);
		if { f == 0 } then { return 0; }
		local Int is m: Mem:alloc(bytes: WindowsThreadLayout:SIZE_CRITICAL_SECTION);
		if { m == 0 } then { return 0; }
		Mem:set(dst: m, byteVal: 0, bytes: WindowsThreadLayout:SIZE_CRITICAL_SECTION);
		DynLib:callVoid(f, m as RawPtr);
		return m;
	}

	replace Function is mutexDestroy(Int is handle){
		if { handle == 0 } then { return; }
		local Int is f: fnAt(slot: 5);
		if { f != 0 } then {
			DynLib:callVoid(f, handle as RawPtr);
		}
		Mem:free(ptr: handle);
	}

	held Function is lockFast(Int is handle){
		if { handle == 0 } then { return; }
		local Int is t: WindowsThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 48);
		if { f != 0 } then { DynLib:callVoid(f, handle as RawPtr); }
	}

	held Function is unlockFast(Int is handle){
		if { handle == 0 } then { return; }
		local Int is t: WindowsThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 56);
		if { f != 0 } then { DynLib:callVoid(f, handle as RawPtr); }
	}

	held Function is waitFast(Int is cond, Int is mutex){
		if { cond == 0 || mutex == 0 } then { return; }
		local Int is t: WindowsThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 72);
		if { f != 0 } then { DynLib:callI32(f, cond as RawPtr, mutex as RawPtr, WindowsThreadLayout:INFINITE as Int32); }
	}

	held Function is signalFast(Int is cond){
		if { cond == 0 } then { return; }
		local Int is t: WindowsThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 80);
		if { f != 0 } then { DynLib:callVoid(f, cond as RawPtr); }
	}

	held Function is broadcastFast(Int is cond){
		if { cond == 0 } then { return; }
		local Int is t: WindowsThreadAbi:fnTable;
		if { t == 0 } then { return; }
		local Int is f: Mem:loadI64(ptr: t, byteOffset: 88);
		if { f != 0 } then { DynLib:callVoid(f, cond as RawPtr); }
	}

	replace Function is mutexLock(Int is handle){
		WindowsThreadAbi:lockFast(handle: handle);
	}

	replace Function is mutexUnlock(Int is handle){
		WindowsThreadAbi:unlockFast(handle: handle);
	}

	replace Function of Int is condCreate(){
		local Int is f: fnAt(slot: 8);
		if { f == 0 } then { return 0; }
		local Int is c: Mem:alloc(bytes: WindowsThreadLayout:SIZE_CONDITION_VARIABLE);
		if { c == 0 } then { return 0; }
		Mem:set(dst: c, byteVal: 0, bytes: WindowsThreadLayout:SIZE_CONDITION_VARIABLE);
		DynLib:callVoid(f, c as RawPtr);
		return c;
	}

	replace Function is condDestroy(Int is handle){
		if { handle == 0 } then { return; }
		Mem:free(ptr: handle);
	}

	replace Function is condWait(Int is cond, Int is mutex){
		WindowsThreadAbi:waitFast(cond: cond, mutex: mutex);
	}

	replace Function is condSignal(Int is cond){
		WindowsThreadAbi:signalFast(cond: cond);
	}

	replace Function is condBroadcast(Int is cond){
		WindowsThreadAbi:broadcastFast(cond: cond);
	}
}
