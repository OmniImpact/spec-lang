#! Package base:sys
#! Thread-safe mutex-guarded container backing the language-level `||T||` type.

## Holds an ARC-managed non-scalar object behind an OS mutex, exposing scoped
## `with(action:)` access (with guaranteed `Defer` unlock) and atomic `set(value:)`.
Class is Locked{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', [as Defer(), as Mem()]],
		['base', 'sysinternal', Thread]
	];

	local Int is mtx: 0;
	local Int is valAddr: 0;

	## Initializes a new [Locked] guard wrapping [value].
	replace Function is init(Any is value){
		mtx: base:sysinternal:Thread:mutex_create();
		local Int is addr: Mem:objToAddr(obj: value);
		if { Mem:isValidAddr(addr: addr) } then {
			Mem:retainAddr(objAddr: addr);
			valAddr: addr;
		}
	}

	## Acquires the internal OS mutex (used by compiler-lowered `||T||:with`).
	Function is lock(){
		if { mtx != 0 } then {
			base:sysinternal:Thread:mutex_lock(handle: mtx);
		}
	}

	## Releases the internal OS mutex (used by compiler-lowered `||T||:with`).
	Function is unlock(){
		if { mtx != 0 } then {
			base:sysinternal:Thread:mutex_unlock(handle: mtx);
		}
	}

	## Returns the guarded object reference while the mutex is held (used by compiler-lowered `||T||:with`).
	Function of Any is borrow(){
		return Mem:addrToObj(addr: valAddr, default: Mem:scalarToAny(val: 0));
	}

	## Acquires the lock, invokes [action] with the guarded object, and guarantees unlock on exit or unwind.
	Function is with(Function is action){
		local Int is h: mtx;
		base:sysinternal:Thread:mutex_lock(handle: h);
		Defer:push(action: local Function(){
			base:sysinternal:Thread:mutex_unlock(handle: h);
		});
		local Any is obj: Mem:addrToObj(addr: valAddr, default: Mem:scalarToAny(val: 0));
		action(obj);
	}

	## Replaces the guarded object with [value] under lock, releasing the previous reference.
	Function is set(Any is value){
		local Int is h: mtx;
		local Int is nextAddr: Mem:objToAddr(obj: value);
		if { Mem:isValidAddr(addr: nextAddr) } then {
			Mem:retainAddr(objAddr: nextAddr);
		}
		base:sysinternal:Thread:mutex_lock(handle: h);
		local Int is prevAddr: valAddr;
		valAddr: if({ Mem:isValidAddr(addr: nextAddr) }, { nextAddr }, { 0 });
		base:sysinternal:Thread:mutex_unlock(handle: h);
		if { Mem:isValidAddr(addr: prevAddr) } then {
			Mem:releaseAddr(objAddr: prevAddr);
		}
	}

	## Visits the guarded object during ARC cycle pruning.
	Function is visitArc(Int is cb){
		local Int is h: mtx;
		if { h != 0 } then {
			base:sysinternal:Thread:mutex_lock(handle: h);
		}
		local Int is addr: valAddr;
		if { Mem:isValidAddr(addr: addr) } then {
			Mem:callVisitCb(cbPtr: cb, childAddr: addr);
		}
		if { h != 0 } then {
			base:sysinternal:Thread:mutex_unlock(handle: h);
		}
	}

	## Releases the guarded object and destroys the underlying OS mutex.
	replace Function is destroy(){
		local Int is addr: valAddr;
		valAddr: 0;
		if { Mem:isValidAddr(addr: addr) } then {
			Mem:releaseAddr(objAddr: addr);
		}
		if { mtx != 0 } then {
			base:sysinternal:Thread:mutex_destroy(handle: mtx);
			mtx: 0;
		}
	}
}
