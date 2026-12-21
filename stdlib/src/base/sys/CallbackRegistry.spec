#! Package base:sys
#! Thread-safe generational handle table pinning Spec objects/closures for
#! C-ABI `userData` callbacks without use-after-free on stale handles.

Class is CallbackRegistry{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', 'thread', Mutex]
	];

	held Mutex is lock: ();
	held Array of Any is slots: Array();
	held Array of Int is gens: Array();
	held Array of Int is freeSlots: Array();

	local held Function of Int is packHandle(Int is slotIdx, Int is gen){
		return (gen << 32) | (slotIdx + 1);
	}

	local held Function of Int is unpackSlot(Int is handle){
		return (handle & 4294967295) - 1;
	}

	local held Function of Int is unpackGen(Int is handle){
		return (handle >> 32) & 2147483647;
	}

	## Pins [target] (keeping an ARC strong reference alive) and returns a non-zero
	## 64-bit generational handle suitable for passing as C `void* userData`.
	held Function of Int is register(Any is target){
		CallbackRegistry:lock:lock();
		local Int is idx: -1;
		local Int is gen: 1;
		local Int is freeCount: CallbackRegistry:freeSlots:length();
		if { freeCount > 0 } then {
			idx: CallbackRegistry:freeSlots:get(index: freeCount - 1);
			CallbackRegistry:freeSlots:removeAt(index: freeCount - 1);
			gen: CallbackRegistry:gens:get(index: idx);
			CallbackRegistry:slots:set(index: idx, item: target);
		} else {
			idx: CallbackRegistry:slots:length();
			CallbackRegistry:slots:add(item: target);
			CallbackRegistry:gens:add(item: 1);
			gen: 1;
		}
		local Int is handle: CallbackRegistry:packHandle(slotIdx: idx, gen: gen);
		CallbackRegistry:lock:unlock();
		return handle;
	}

	## Returns `true` when [handle] currently refers to a live pinned target.
	held Function of Boolean is isValid(Int is handle){
		if { handle <= 0 } then { return false; }
		local Int is idx: CallbackRegistry:unpackSlot(handle: handle);
		local Int is gen: CallbackRegistry:unpackGen(handle: handle);
		CallbackRegistry:lock:lock();
		local Boolean is ok: idx >= 0 && idx < CallbackRegistry:slots:length() && CallbackRegistry:gens:get(index: idx) == gen;
		CallbackRegistry:lock:unlock();
		return ok;
	}

	## Looks up the pinned target for [handle], returning [default] when unregistered or stale.
	held Function of Any is get(Int is handle, Any is default: 0){
		if { handle <= 0 } then { return default; }
		local Int is idx: CallbackRegistry:unpackSlot(handle: handle);
		local Int is gen: CallbackRegistry:unpackGen(handle: handle);
		CallbackRegistry:lock:lock();
		local Any is result: default;
		if { idx >= 0 && idx < CallbackRegistry:slots:length() && CallbackRegistry:gens:get(index: idx) == gen } then {
			result: CallbackRegistry:slots:get(index: idx);
		}
		CallbackRegistry:lock:unlock();
		return result;
	}

	## Unpins [handle], releasing its ARC reference and invalidating any stale copies.
	held Function of Boolean is unregister(Int is handle){
		if { handle <= 0 } then { return false; }
		local Int is idx: CallbackRegistry:unpackSlot(handle: handle);
		local Int is gen: CallbackRegistry:unpackGen(handle: handle);
		CallbackRegistry:lock:lock();
		local Boolean is removed: false;
		if { idx >= 0 && idx < CallbackRegistry:slots:length() && CallbackRegistry:gens:get(index: idx) == gen } then {
			local Int is nextGen: gen + 1;
			if { nextGen <= 0 || nextGen >= 2147483647 } then { nextGen: 1; }
			CallbackRegistry:gens:set(index: idx, item: nextGen);
			CallbackRegistry:slots:set(index: idx, item: 0);
			CallbackRegistry:freeSlots:add(item: idx);
			removed: true;
		}
		CallbackRegistry:lock:unlock();
		return removed;
	}
}
