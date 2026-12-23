#! Package base:sys
#! Thread-safe FIFO queue backing the language-level `>>T<<` type.

Class is SyncQueue{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Thread()]
	];

	local Int is mtx: 0;
	local Int is cv: 0;
	local Array of Any is buf: Array();
	local Array of Int is bitsBuf: Array();
	local Int is head: 0;
	local Boolean is closed: false;

	replace Function is init(){
		mtx: Thread:mutexCreate();
		cv: Thread:condCreate();
	}

	## Enqueues an ARC object [item] if open and wakes one waiting consumer.
	Function is push(Any is item){
		Thread:mutexLock(handle: mtx);
		if { !closed } then {
			buf:add(item: item);
			Thread:condSignal(cond: cv);
		}
		Thread:mutexUnlock(handle: mtx);
	}

	## Enqueues raw 64-bit scalar [bits] if open and wakes one waiting consumer.
	Function is pushBits(Int is bits){
		Thread:mutexLock(handle: mtx);
		if { !closed } then {
			bitsBuf:add(item: bits);
			Thread:condSignal(cond: cv);
		}
		Thread:mutexUnlock(handle: mtx);
	}

	## Non-blocking dequeue of an ARC object; returns [default] when empty.
	Function of Any is pop(Any is default){
		Thread:mutexLock(handle: mtx);
		if { head < buf:length() } then {
			local Any is item: buf:get(index: head);
			head++;
			compactObjIfNeeded();
			Thread:mutexUnlock(handle: mtx);
			return item;
		}
		Thread:mutexUnlock(handle: mtx);
		return default;
	}

	## Non-blocking dequeue of a 64-bit scalar; returns [default] when empty.
	Function of Int is popBits(Int is default){
		Thread:mutexLock(handle: mtx);
		if { head < bitsBuf:length() } then {
			local Int is item: bitsBuf:get(index: head);
			head++;
			compactBitsIfNeeded();
			Thread:mutexUnlock(handle: mtx);
			return item;
		}
		Thread:mutexUnlock(handle: mtx);
		return default;
	}

	## Blocking dequeue of an ARC object; returns [default] when closed and empty.
	Function of Any is take(Any is default){
		Thread:mutexLock(handle: mtx);
		while { head >= buf:length() && !closed } {
			Thread:condWait(cond: cv, mutex: mtx);
		}
		if { head < buf:length() } then {
			local Any is item: buf:get(index: head);
			head++;
			compactObjIfNeeded();
			Thread:mutexUnlock(handle: mtx);
			return item;
		}
		Thread:mutexUnlock(handle: mtx);
		return default;
	}

	## Blocking dequeue of a 64-bit scalar; returns [default] when closed and empty.
	Function of Int is takeBits(Int is default){
		Thread:mutexLock(handle: mtx);
		while { head >= bitsBuf:length() && !closed } {
			Thread:condWait(cond: cv, mutex: mtx);
		}
		if { head < bitsBuf:length() } then {
			local Int is item: bitsBuf:get(index: head);
			head++;
			compactBitsIfNeeded();
			Thread:mutexUnlock(handle: mtx);
			return item;
		}
		Thread:mutexUnlock(handle: mtx);
		return default;
	}

	## Atomically detaches all currently queued ARC objects for lock-free draining.
	Function of Array of Any is drainBatch(){
		Thread:mutexLock(handle: mtx);
		local Array of Any is out: Array();
		local Int is len: buf:length();
		if { head < len } then {
			if { head == 0 } then {
				out: buf;
				buf: Array();
			} else {
				range head len { (Int is i)
					out:add(item: buf:get(index: i));
				}
				buf: Array();
				head: 0;
			}
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Atomically detaches all currently queued scalar bits for lock-free draining.
	Function of Array of Int is drainBitsBatch(){
		Thread:mutexLock(handle: mtx);
		local Array of Int is out: Array();
		local Int is len: bitsBuf:length();
		if { head < len } then {
			if { head == 0 } then {
				out: bitsBuf;
				bitsBuf: Array();
			} else {
				range head len { (Int is i)
					out:add(item: bitsBuf:get(index: i));
				}
				bitsBuf: Array();
				head: 0;
			}
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Marks the queue closed and wakes all blocked consumers.
	Function is close(){
		Thread:mutexLock(handle: mtx);
		closed: true;
		Thread:condBroadcast(cond: cv);
		Thread:mutexUnlock(handle: mtx);
	}

	## True after [close] has been called.
	Function of Boolean is isClosed(){
		Thread:mutexLock(handle: mtx);
		local Boolean is res: closed;
		Thread:mutexUnlock(handle: mtx);
		return res;
	}

	## Returns the number of currently buffered items.
	Function of Int is length(){
		Thread:mutexLock(handle: mtx);
		local Int is total: if({ buf:length() > 0 }, { buf:length() }, { bitsBuf:length() });
		local Int is res: total - head;
		if { res < 0 } then { res: 0; }
		Thread:mutexUnlock(handle: mtx);
		return res;
	}

	## True when no items are currently buffered.
	Function of Boolean is isEmpty(){
		return length() == 0;
	}

	## Helper for compiler-lowered `drain` over an object batch.
	Function of Int is batchLength(Array of Any is batch){
		return batch:length();
	}

	## Helper for compiler-lowered `drain` over an object batch.
	Function of Any is batchGet(Array of Any is batch, Int is index){
		return batch:get(index: index);
	}

	## Helper for compiler-lowered `drain` over a scalar-bits batch.
	Function of Int is bitsBatchLength(Array of Int is batch){
		return batch:length();
	}

	## Helper for compiler-lowered `drain` over a scalar-bits batch.
	Function of Int is bitsBatchGet(Array of Int is batch, Int is index){
		return batch:get(index: index);
	}

	## Non-blocking single-item ARC dequeue returning a 0- or 1-element batch for `tryPop`.
	Function of Array of Any is popOneBatch(){
		Thread:mutexLock(handle: mtx);
		local Array of Any is out: Array();
		if { head < buf:length() } then {
			out:add(item: buf:get(index: head));
			head++;
			compactObjIfNeeded();
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Non-blocking single-item scalar dequeue returning a 0- or 1-element batch for `tryPop`.
	Function of Array of Int is popOneBitsBatch(){
		Thread:mutexLock(handle: mtx);
		local Array of Int is out: Array();
		if { head < bitsBuf:length() } then {
			out:add(item: bitsBuf:get(index: head));
			head++;
			compactBitsIfNeeded();
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Blocking single-item ARC dequeue returning a 0- or 1-element batch for `tryTake`.
	Function of Array of Any is takeOneBatch(){
		Thread:mutexLock(handle: mtx);
		while { head >= buf:length() && !closed } {
			Thread:condWait(cond: cv, mutex: mtx);
		}
		local Array of Any is out: Array();
		if { head < buf:length() } then {
			out:add(item: buf:get(index: head));
			head++;
			compactObjIfNeeded();
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Blocking single-item scalar dequeue returning a 0- or 1-element batch for `tryTake`.
	Function of Array of Int is takeOneBitsBatch(){
		Thread:mutexLock(handle: mtx);
		while { head >= bitsBuf:length() && !closed } {
			Thread:condWait(cond: cv, mutex: mtx);
		}
		local Array of Int is out: Array();
		if { head < bitsBuf:length() } then {
			out:add(item: bitsBuf:get(index: head));
			head++;
			compactBitsIfNeeded();
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	local Function is compactObjIfNeeded(){
		local Int is len: buf:length();
		if { head >= len } then {
			buf: Array();
			head: 0;
		} else {
			if { head >= 64 && head * 2 >= len } then {
				local Array of Any is next: Array();
				range head len { (Int is i)
					next:add(item: buf:get(index: i));
				}
				buf: next;
				head: 0;
			}
		}
	}

	local Function is compactBitsIfNeeded(){
		local Int is len: bitsBuf:length();
		if { head >= len } then {
			bitsBuf: Array();
			head: 0;
		} else {
			if { head >= 64 && head * 2 >= len } then {
				local Array of Int is next: Array();
				range head len { (Int is i)
					next:add(item: bitsBuf:get(index: i));
				}
				bitsBuf: next;
				head: 0;
			}
		}
	}

	replace Function is destroy(){
		if { cv != 0 } then {
			Thread:condDestroy(handle: cv);
			cv: 0;
		}
		if { mtx != 0 } then {
			Thread:mutexDestroy(handle: mtx);
			mtx: 0;
		}
	}
}
