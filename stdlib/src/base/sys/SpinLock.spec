#! Package base:sys
#! Lightweight atomic spinlock built over base:sys:Mem.

## A lightweight non-reentrant atomic spinlock for guarding concurrent
## mutations on shared runtime structures.
Class is SpinLock{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sys', as Defer()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Thread()],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	local Int is state: 0;

	## Initializes a new [SpinLock] instance.
	replace Function is init(){
	}

	## Acquires the lock with bounded spinning followed by OS-kernel parking
	## up to [maxWaitMs] milliseconds (panicking on timeout to prevent silent hangs).
	Function is lock(Int is maxWaitMs: 10000){
		local Int is slotAddr: Mem:objToAddr(obj: :) + Mem:LOCK_FIELD_OFFSET;
		if { Mem:atomicCasI64(addr: slotAddr, expected: 0, desired: 1) } then { return; }
		local Int is spins: 0;
		while { spins < 64 } {
			if { Mem:atomicLoadI64(addr: slotAddr) == 0 && Mem:atomicCasI64(addr: slotAddr, expected: 0, desired: 1) } then {
				return;
			}
			spins++;
		}
		local Int is maxWaits: if({ maxWaitMs > 0 }, { (maxWaitMs + 9) / 10 }, { 1000 });
		local Int is maxTotal: maxWaits * 100;
		local Int is waits: 0;
		local Int is total: 0;
		while { waits < maxWaits && total < maxTotal } {
			local Int is cur: Mem:atomicLoadI64(addr: slotAddr);
			if { cur == 0 } then {
				if { Mem:atomicCasI64(addr: slotAddr, expected: 0, desired: 2) } then { return; }
				waits: 0;
			} else {
				if { cur == 1 } then {
					Mem:atomicCasI64(addr: slotAddr, expected: 1, desired: 2);
				}
				Mem:waitWord(addr: slotAddr, expected: 2, timeoutMs: 10);
				if { Mem:atomicLoadI64(addr: slotAddr) == 0 } then {
					waits: 0;
				} else {
					waits++;
				}
			}
			total++;
		}
		Mem:panic(msg: "lock timeout (>{{maxWaitMs}}ms): SpinLock");
	}

	## Releases the lock and wakes any parked waiters.
	Function is unlock(){
		local Int is slotAddr: Mem:objToAddr(obj: :) + Mem:LOCK_FIELD_OFFSET;
		if { Mem:atomicCasI64(addr: slotAddr, expected: 1, desired: 0) } then { return; }
		if { Mem:atomicLoadI64(addr: slotAddr) != 0 } then {
			Mem:atomicStoreI64(addr: slotAddr, val: 0);
			Mem:wakeWord(addr: slotAddr);
		}
	}

	## Acquires the spinlock, invokes [body], and guarantees release on exit or unwind.
	##
	## @param body: Critical section to execute while holding the spinlock.
	Function is withLock(Function is body){
		:lock();
		Defer:push(action: local Function(){
			:unlock();
		});
		body();
	}
}
