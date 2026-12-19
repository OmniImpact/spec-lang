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

	## Acquires the spinlock, spinning briefly then yielding under contention.
	Function is lock(){
		local Int is slotAddr: Mem:objToAddr(obj: :) + Mem:LOCK_FIELD_OFFSET;
		local Int is spins: 0;
		while { !Mem:atomicCasI64(addr: slotAddr, expected: 0, desired: 1) } {
			spins++;
			if { spins >= 64 } then {
				Thread:yield();
				spins: 0;
			}
		}
	}

	## Releases the spinlock.
	Function is unlock(){
		Mem:atomicStoreI64(addr: Mem:objToAddr(obj: :) + Mem:LOCK_FIELD_OFFSET, val: 0);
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
