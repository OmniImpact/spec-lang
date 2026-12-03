#! Package base:sys:thread
#! Thread-safe mutex-guarded container (`Shared of T`) with scoped, reentrant,
#! Defer-protected access so locks are never leaked on early return or error unwind.

Class is Shared of T{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', as Thread()],
		['base', 'sys', as Defer()],
		['base', 'sys', as Mem()]
	];

	local T is value;
	local Int is mutex: 0;
	local Int is ownerTid: 0;
	local Int is lockDepth: 0;

	## Initializes a new [Shared] instance with [value].
	replace Function is init(T is value){
		:value: value;
		:mutex: Thread:mutexCreate();
		:ownerTid: 0;
		:lockDepth: 0;
	}

	## Destroys native/backing storage owned by this instance.
	Function is destroy(){
		if({ :mutex != 0 }, {
			Thread:mutexDestroy(handle: :mutex);
			:mutex: 0;
		});
	}

	local Function is invokeAction(Function is action, T is val){
		action(val);
	}

	local Function of T is invokeUpdate(Function is action, T is val){
		return action(val);
	}

	## Acquires the lock (reentrantly on the same thread), invokes [action] with the
	## guarded value, and guarantees unlock via [Defer] on normal or error exit.
	Function is with(Function is action){
		local Int is tid: Thread:currentId();
		if({ :ownerTid == tid }, {
			:lockDepth: :lockDepth + 1;
			Defer:push(action: local Function(){
				:lockDepth: :lockDepth - 1;
			});
			:invokeAction(action: action, val: :value);
			return;
		});
		Thread:mutexLock(handle: :mutex);
		:ownerTid: tid;
		:lockDepth: 1;
		Defer:push(action: local Function(){
			:ownerTid: 0;
			:lockDepth: 0;
			Thread:mutexUnlock(handle: :mutex);
		});
		:invokeAction(action: action, val: :value);
	}

	## Returns the currently stored value under the lock.
	Function of T is get(){
		local Int is tid: Thread:currentId();
		if({ :ownerTid == tid }, {
			return :value;
		});
		Thread:mutexLock(handle: :mutex);
		local T is out: :value;
		Thread:mutexUnlock(handle: :mutex);
		return out;
	}

	## Replaces the stored value under the lock.
	Function is set(T is value){
		local Int is tid: Thread:currentId();
		if({ :ownerTid == tid }, {
			:value: value;
			return;
		});
		Thread:mutexLock(handle: :mutex);
		:value: value;
		Thread:mutexUnlock(handle: :mutex);
	}

	## Atomically transforms the stored value under the lock: `value = action(value)`.
	Function is update(Function is action){
		local Int is tid: Thread:currentId();
		if({ :ownerTid == tid }, {
			:lockDepth: :lockDepth + 1;
			Defer:push(action: local Function(){
				:lockDepth: :lockDepth - 1;
			});
			:value: :invokeUpdate(action: action, val: :value);
			return;
		});
		Thread:mutexLock(handle: :mutex);
		:ownerTid: tid;
		:lockDepth: 1;
		Defer:push(action: local Function(){
			:ownerTid: 0;
			:lockDepth: 0;
			Thread:mutexUnlock(handle: :mutex);
		});
		:value: :invokeUpdate(action: action, val: :value);
	}
}
