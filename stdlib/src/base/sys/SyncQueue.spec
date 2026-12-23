#! Package base:sys
#! Thread-safe FIFO ring-buffer queue backing the language-level `>>T<<` type.

Class is SyncQueue{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Mem(), as Thread()]]
	];

	local Int is mtx: 0;
	local Int is cv: 0;
	local Int is notFullCv: 0;
	local Int is ringPtr: 0;
	local Int is ringCap: 0;
	local Boolean is isArcMode: false;
	local Int is head: 0;
	local Int is tail: 0;
	local Int is count: 0;
	local Int is maxCap: 0;
	local Int is waitConsumers: 0;
	local Int is waitProducers: 0;
	local Boolean is closed: false;

	replace Function is init(){
		mtx: Thread:mutexCreate();
		cv: Thread:condCreate();
	}

	## Sets an optional maximum capacity bound (`<= 0` means unbounded).
	## When bounded, [push]/[pushBits] block while full until a consumer dequeues or [close] is called.
	Function is setCapacity(Int is limit){
		Thread:mutexLock(handle: mtx);
		maxCap: if({ limit > 0 }, { limit }, { 0 });
		if { maxCap > 0 && notFullCv == 0 } then {
			notFullCv: Thread:condCreate();
		}
		if { waitProducers > 0 && notFullCv != 0 && (maxCap == 0 || count < maxCap) } then {
			Thread:condBroadcast(cond: notFullCv);
		}
		Thread:mutexUnlock(handle: mtx);
	}

	## Returns the configured capacity bound (`0` when unbounded).
	Function of Int is capacity(){
		Thread:mutexLock(handle: mtx);
		local Int is res: maxCap;
		Thread:mutexUnlock(handle: mtx);
		return res;
	}

	## Enqueues an ARC object [item] if open (blocking while full when bounded) and wakes one waiting consumer.
	Function is push(Any is item){
		Thread:mutexLock(handle: mtx);
		if { maxCap > 0 } then {
			while { count >= maxCap && !closed } {
				waitProducers++;
				Thread:condWait(cond: notFullCv, mutex: mtx);
				waitProducers--;
			}
		}
		if { !closed } then {
			isArcMode: true;
			ensureRingCap();
			local Int is addr: Mem:objToAddr(obj: item);
			if { addr != 0 } then { Mem:retainAddr(objAddr: addr); }
			Mem:storeI64(ptr: ringPtr, byteOffset: tail * 8, val: addr);
			tail++;
			if { tail == ringCap } then { tail: 0; }
			count++;
			if { waitConsumers > 0 } then {
				Thread:condSignal(cond: cv);
			}
		}
		Thread:mutexUnlock(handle: mtx);
	}

	## Enqueues raw 64-bit scalar [bits] if open (blocking while full when bounded) and wakes one waiting consumer.
	Function is pushBits(Int is bits){
		Thread:mutexLock(handle: mtx);
		if { maxCap > 0 } then {
			while { count >= maxCap && !closed } {
				waitProducers++;
				Thread:condWait(cond: notFullCv, mutex: mtx);
				waitProducers--;
			}
		}
		if { !closed } then {
			ensureRingCap();
			Mem:storeI64(ptr: ringPtr, byteOffset: tail * 8, val: bits);
			tail++;
			if { tail == ringCap } then { tail: 0; }
			count++;
			if { waitConsumers > 0 } then {
				Thread:condSignal(cond: cv);
			}
		}
		Thread:mutexUnlock(handle: mtx);
	}

	## Non-blocking dequeue of an ARC object; returns [default] when empty.
	Function of Any is pop(Any is default){
		Thread:mutexLock(handle: mtx);
		if { count > 0 } then {
			local Any is item: dequeueObjLocked();
			Thread:mutexUnlock(handle: mtx);
			return item;
		}
		Thread:mutexUnlock(handle: mtx);
		return default;
	}

	## Non-blocking dequeue of a 64-bit scalar; returns [default] when empty.
	Function of Int is popBits(Int is default){
		Thread:mutexLock(handle: mtx);
		if { count > 0 } then {
			local Int is item: dequeueBitsLocked();
			Thread:mutexUnlock(handle: mtx);
			return item;
		}
		Thread:mutexUnlock(handle: mtx);
		return default;
	}

	## Blocking dequeue of an ARC object; returns [default] when closed and empty.
	Function of Any is take(Any is default){
		Thread:mutexLock(handle: mtx);
		while { count == 0 && !closed } {
			waitConsumers++;
			Thread:condWait(cond: cv, mutex: mtx);
			waitConsumers--;
		}
		if { count > 0 } then {
			local Any is item: dequeueObjLocked();
			Thread:mutexUnlock(handle: mtx);
			return item;
		}
		Thread:mutexUnlock(handle: mtx);
		return default;
	}

	## Blocking dequeue of a 64-bit scalar; returns [default] when closed and empty.
	Function of Int is takeBits(Int is default){
		Thread:mutexLock(handle: mtx);
		while { count == 0 && !closed } {
			waitConsumers++;
			Thread:condWait(cond: cv, mutex: mtx);
			waitConsumers--;
		}
		if { count > 0 } then {
			local Int is item: dequeueBitsLocked();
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
		if { count > 0 } then {
			local Int is idx: head;
			times count {
				local Int is addr: Mem:loadI64(ptr: ringPtr, byteOffset: idx * 8);
				Mem:storeI64(ptr: ringPtr, byteOffset: idx * 8, val: 0);
				if { addr != 0 } then { Mem:claimPoolAddr(objAddr: addr); }
				out:add(item: Mem:scalarToAny(val: addr));
				idx++;
				if { idx == ringCap } then { idx: 0; }
			}
			head: 0;
			tail: 0;
			count: 0;
			if { waitProducers > 0 && notFullCv != 0 } then {
				Thread:condBroadcast(cond: notFullCv);
			}
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Atomically detaches all currently queued scalar bits for lock-free draining.
	Function of Array of Int is drainBitsBatch(){
		Thread:mutexLock(handle: mtx);
		local Array of Int is out: Array();
		if { count > 0 } then {
			local Int is idx: head;
			times count {
				out:add(item: Mem:loadI64(ptr: ringPtr, byteOffset: idx * 8));
				idx++;
				if { idx == ringCap } then { idx: 0; }
			}
			head: 0;
			tail: 0;
			count: 0;
			if { waitProducers > 0 && notFullCv != 0 } then {
				Thread:condBroadcast(cond: notFullCv);
			}
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Marks the queue closed and wakes all blocked consumers and producers.
	Function is close(){
		Thread:mutexLock(handle: mtx);
		closed: true;
		Thread:condBroadcast(cond: cv);
		if { notFullCv != 0 } then {
			Thread:condBroadcast(cond: notFullCv);
		}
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
		local Int is res: count;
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
		if { count > 0 } then {
			out:add(item: dequeueObjLocked());
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Non-blocking single-item scalar dequeue returning a 0- or 1-element batch for `tryPop`.
	Function of Array of Int is popOneBitsBatch(){
		Thread:mutexLock(handle: mtx);
		local Array of Int is out: Array();
		if { count > 0 } then {
			out:add(item: dequeueBitsLocked());
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Blocking single-item ARC dequeue returning a 0- or 1-element batch for `tryTake`.
	Function of Array of Any is takeOneBatch(){
		Thread:mutexLock(handle: mtx);
		while { count == 0 && !closed } {
			waitConsumers++;
			Thread:condWait(cond: cv, mutex: mtx);
			waitConsumers--;
		}
		local Array of Any is out: Array();
		if { count > 0 } then {
			out:add(item: dequeueObjLocked());
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	## Blocking single-item scalar dequeue returning a 0- or 1-element batch for `tryTake`.
	Function of Array of Int is takeOneBitsBatch(){
		Thread:mutexLock(handle: mtx);
		while { count == 0 && !closed } {
			waitConsumers++;
			Thread:condWait(cond: cv, mutex: mtx);
			waitConsumers--;
		}
		local Array of Int is out: Array();
		if { count > 0 } then {
			out:add(item: dequeueBitsLocked());
		}
		Thread:mutexUnlock(handle: mtx);
		return out;
	}

	local Function of Any is dequeueObjLocked(){
		local Int is addr: Mem:loadI64(ptr: ringPtr, byteOffset: head * 8);
		Mem:storeI64(ptr: ringPtr, byteOffset: head * 8, val: 0);
		head++;
		if { head == ringCap } then { head: 0; }
		count--;
		if { waitProducers > 0 && notFullCv != 0 } then {
			Thread:condSignal(cond: notFullCv);
		}
		if { addr != 0 } then { Mem:claimPoolAddr(objAddr: addr); }
		return Mem:scalarToAny(val: addr);
	}

	local Function of Int is dequeueBitsLocked(){
		local Int is item: Mem:loadI64(ptr: ringPtr, byteOffset: head * 8);
		head++;
		if { head == ringCap } then { head: 0; }
		count--;
		if { waitProducers > 0 && notFullCv != 0 } then {
			Thread:condSignal(cond: notFullCv);
		}
		return item;
	}

	local Function is ensureRingCap(){
		if { ringCap == 0 } then {
			local Int is initCap: if({ maxCap > 0 && maxCap < 64 }, { maxCap }, { 64 });
			ringPtr: Mem:alloc(bytes: initCap * 8);
			ringCap: initCap;
			return;
		}
		if { count < ringCap } then { return; }
		local Int is newCap: ringCap * 2;
		if { maxCap > 0 && newCap > maxCap } then { newCap: maxCap; }
		local Int is newPtr: Mem:alloc(bytes: newCap * 8);
		local Int is firstRun: ringCap - head;
		if { firstRun > count } then { firstRun: count; }
		Mem:copy(dst: newPtr, src: ringPtr + head * 8, bytes: firstRun * 8);
		local Int is secondRun: count - firstRun;
		if { secondRun > 0 } then {
			Mem:copy(dst: newPtr + firstRun * 8, src: ringPtr, bytes: secondRun * 8);
		}
		Mem:free(ptr: ringPtr);
		ringPtr: newPtr;
		ringCap: newCap;
		head: 0;
		tail: count;
	}

	replace Function is destroy(){
		if { ringPtr != 0 } then {
			if { isArcMode && count > 0 } then {
				local Int is idx: head;
				times count {
					local Int is addr: Mem:loadI64(ptr: ringPtr, byteOffset: idx * 8);
					if { addr != 0 } then { Mem:releaseAddr(objAddr: addr); }
					idx++;
					if { idx == ringCap } then { idx: 0; }
				}
			}
			Mem:free(ptr: ringPtr);
			ringPtr: 0;
			ringCap: 0;
		}
		if { notFullCv != 0 } then {
			Thread:condDestroy(handle: notFullCv);
			notFullCv: 0;
		}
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
