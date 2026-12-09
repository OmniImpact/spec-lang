#! Package base:sys:threadlegacy
#! Thread-safe per-thread stack of active [ThreadScope] addresses.

Class is ThreadScopeRegistry{
	replace [String] is namespace: ['base', 'sys', 'threadlegacy'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Thread()]
	];

	local Int is mutex: 0;
	local Array of Int is threadIds: Array();
	local Array of Int is scopeAddrs: Array();

	## Initializes a new [ThreadScopeRegistry] instance.
	replace Function is init(){
		mutex: Thread:mutexCreate();
		threadIds: Array();
		scopeAddrs: Array();
	}

	## Executes push with [tid], [scopeAddr].
	Function is push(Int is tid, Int is scopeAddr){
		Thread:mutexLock(handle: mutex);
		threadIds:add(item: tid);
		scopeAddrs:add(item: scopeAddr);
		Thread:mutexUnlock(handle: mutex);
	}

	## Executes pop with [tid].
	Function is pop(Int is tid){
		Thread:mutexLock(handle: mutex);
		local Int is i: threadIds:length() - 1;
		while { i >= 0 } {
			if { threadIds:get(index: i) == tid } then {
				threadIds:removeAt(index: i);
				scopeAddrs:removeAt(index: i);
				i: -1;
			} else {
				i: i - 1;
			}
		}
		Thread:mutexUnlock(handle: mutex);
	}

	## Computes/returns current (`Int`).
	Function of Int is current(){
		local Int is tid: Thread:currentId();
		local Int is found: 0;
		Thread:mutexLock(handle: mutex);
		local Int is i: threadIds:length() - 1;
		while { i >= 0 } {
			if { threadIds:get(index: i) == tid } then {
				found: scopeAddrs:get(index: i);
				i: -1;
			} else {
				i: i - 1;
			}
		}
		Thread:mutexUnlock(handle: mutex);
		return found;
	}
}
