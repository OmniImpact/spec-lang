#! Package base:sys
#! Lightweight atomic spinlock built over base:sys:Mem.

## A lightweight non-reentrant atomic spinlock for guarding concurrent
## mutations on shared runtime structures.
Class is SpinLock{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	local Int is state: 0;

	## Initializes a new [SpinLock] instance.
	replace Function is init(){
	}

	## Acquires the spinlock, spinning until the lock becomes available.
	Function is lock(){
		if { !Mem:isMultithreaded() } then { return; }
		local Int is slotAddr: Mem:objToAddr(obj: :) + 16;
		while { !Mem:atomicCasI64(addr: slotAddr, expected: 0, desired: 1) } {
		}
	}

	## Releases the spinlock.
	Function is unlock(){
		if { !Mem:isMultithreaded() } then { return; }
		Mem:atomicStoreI64(addr: Mem:objToAddr(obj: :) + 16, val: 0);
	}
}
