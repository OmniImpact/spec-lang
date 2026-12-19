#! Package base:sys:thread
#! Thread-safe registry mapping OS thread IDs to active ThreadScope addresses.

contained Class is ThreadScopeRegistry{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', as Thread()],
		['base', 'struct', Array]
	];

	local Int is mutex: 0;
	local Array of Int is tids: Array();
	local Array of Int is addrs: Array();

	replace Function is init(){
		mutex: base:sysinternal:Thread:mutex_create();
	}

	## Pushes an active [scopeAddr] for thread [tid].
	Function is push(Int is tid, Int is scopeAddr){
		base:sysinternal:Thread:mutex_lock(handle: mutex);
		tids:add(item: tid);
		addrs:add(item: scopeAddr);
		base:sysinternal:Thread:mutex_unlock(handle: mutex);
	}

	## Pops the most recently pushed scope for thread [tid].
	Function is pop(Int is tid){
		base:sysinternal:Thread:mutex_lock(handle: mutex);
		local Int is i: tids:length() - 1;
		while { i >= 0 } {
			if { tids:get(index: i) == tid } then {
				tids:removeAt(index: i);
				addrs:removeAt(index: i);
				i: -1;
			} else {
				i: i - 1;
			}
		}
		base:sysinternal:Thread:mutex_unlock(handle: mutex);
	}

	## Returns the innermost active scope address for the calling thread, or `0`.
	Function of Int is current(){
		local Int is tid: Thread:currentId();
		base:sysinternal:Thread:mutex_lock(handle: mutex);
		local Int is res: 0;
		local Int is i: tids:length() - 1;
		while { i >= 0 && res == 0 } {
			if { tids:get(index: i) == tid } then {
				res: addrs:get(index: i);
			}
			i: i - 1;
		}
		base:sysinternal:Thread:mutex_unlock(handle: mutex);
		return res;
	}

	replace Function is destroy(){
		if { mutex != 0 } then {
			base:sysinternal:Thread:mutex_destroy(handle: mutex);
			mutex: 0;
		}
	}
}
