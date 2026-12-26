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
	local Boolean is lfMode: false;
	local Int is lfStatePtr: 0;
	local Int is lfSlotsPtr: 0;
	local Int is lfCap: 0;
	local Int is lfMask: 0;

	replace Function is init(){
		mtx: Thread:mutexCreate();
		cv: Thread:condCreate();
	}

	local Function is lfInit(Int is cap){
		lfStatePtr: Mem:alloc(bytes: 512);
		Mem:set(dst: lfStatePtr, byteVal: 0, bytes: 512);
		lfSlotsPtr: Mem:alloc(bytes: cap * 16);
		times cap { (Int is i)
			Mem:storeI64(ptr: lfSlotsPtr, byteOffset: i * 16, val: i);
			Mem:storeI64(ptr: lfSlotsPtr, byteOffset: i * 16 + 8, val: 0);
		}
		lfCap: cap;
		lfMask: cap - 1;
		maxCap: cap;
		lfMode: true;
	}

	## Sets an optional maximum capacity bound (`<= 0` means unbounded).
	## When bounded, [push]/[pushBits] block while full until a consumer dequeues or [close] is called.
	Function is setCapacity(Int is limit){
		Thread:mutexLock(handle: mtx);
		if { lfMode } then {
			Thread:mutexUnlock(handle: mtx);
			return;
		}
		local Boolean is canUseLf: limit >= 2 && (limit & (limit - 1)) == 0 && count == 0 && ringPtr == 0 && !closed;
		if { canUseLf && waitConsumers == 0 && waitProducers == 0 } then {
			lfInit(cap: limit);
			Thread:mutexUnlock(handle: mtx);
			return;
		}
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
		if { lfMode } then { return lfCap; }
		Thread:mutexLock(handle: mtx);
		local Int is res: maxCap;
		Thread:mutexUnlock(handle: mtx);
		return res;
	}

	local Function is lfParkProducer(){
		local Int is epoch: Mem:atomicLoadI64(addr: lfStatePtr + 384);
		Mem:atomicAddI64(addr: lfStatePtr + 320, delta: 1);
		local Int is pos: Mem:atomicLoadI64(addr: lfStatePtr);
		local Int is seq: Mem:atomicLoadI64(addr: lfSlotsPtr + (pos & lfMask) * 16);
		if { seq - pos < 0 && Mem:atomicLoadI64(addr: lfStatePtr + 128) == 0 } then {
			Mem:waitWord(addr: lfStatePtr + 384, expected: epoch, timeoutMs: 10);
		}
		Mem:atomicAddI64(addr: lfStatePtr + 320, delta: -1);
	}

	local Function is lfParkConsumer(){
		local Int is epoch: Mem:atomicLoadI64(addr: lfStatePtr + 256);
		Mem:atomicAddI64(addr: lfStatePtr + 192, delta: 1);
		local Int is pos: Mem:atomicLoadI64(addr: lfStatePtr + 64);
		local Int is seq: Mem:atomicLoadI64(addr: lfSlotsPtr + (pos & lfMask) * 16);
		if { seq - (pos + 1) < 0 && Mem:atomicLoadI64(addr: lfStatePtr + 128) == 0 } then {
			Mem:waitWord(addr: lfStatePtr + 256, expected: epoch, timeoutMs: 10);
		}
		Mem:atomicAddI64(addr: lfStatePtr + 192, delta: -1);
	}

	local Function is lfPushRaw(Int is rawVal, Boolean is arcItem){
		if { arcItem } then { Mem:atomicStoreI64(addr: lfStatePtr + 448, val: 1); }
		local Boolean is pushed: false;
		while { !pushed } {
			if { Mem:atomicLoadI64(addr: lfStatePtr + 128) != 0 } then {
				if { arcItem && rawVal != 0 } then { Mem:releaseAddr(objAddr: rawVal); }
				return;
			}
			local Int is pos: Mem:atomicLoadI64(addr: lfStatePtr);
			local Int is off: (pos & lfMask) * 16;
			local Int is seq: Mem:atomicLoadI64(addr: lfSlotsPtr + off);
			local Int is diff: seq - pos;
			if { diff == 0 } then {
				if { Mem:atomicCasI64(addr: lfStatePtr, expected: pos, desired: pos + 1) } then {
					Mem:storeI64(ptr: lfSlotsPtr, byteOffset: off + 8, val: rawVal);
					Mem:atomicAddI64(addr: lfSlotsPtr + off, delta: 1);
					if { Mem:atomicLoadI64(addr: lfStatePtr + 192) > 0 } then {
						Mem:atomicAddI64(addr: lfStatePtr + 256, delta: 1);
						Mem:wakeWord(addr: lfStatePtr + 256);
					}
					pushed: true;
				}
			} else if { diff < 0 } then {
				lfParkProducer();
			}
		}
	}

	local Function of Boolean is lfDequeueRaw(Boolean is blocking, Boolean is arcItem, Int is outSlot){
		while { true } {
			local Int is pos: Mem:atomicLoadI64(addr: lfStatePtr + 64);
			local Int is off: (pos & lfMask) * 16;
			local Int is seq: Mem:atomicLoadI64(addr: lfSlotsPtr + off);
			local Int is diff: seq - (pos + 1);
			if { diff == 0 } then {
				if { Mem:atomicCasI64(addr: lfStatePtr + 64, expected: pos, desired: pos + 1) } then {
					local Int is val: Mem:loadI64(ptr: lfSlotsPtr, byteOffset: off + 8);
					if { arcItem } then { Mem:storeI64(ptr: lfSlotsPtr, byteOffset: off + 8, val: 0); }
					Mem:atomicAddI64(addr: lfSlotsPtr + off, delta: lfMask);
					if { Mem:atomicLoadI64(addr: lfStatePtr + 320) > 0 } then {
						Mem:atomicAddI64(addr: lfStatePtr + 384, delta: 1);
						Mem:wakeWord(addr: lfStatePtr + 384);
					}
					Mem:storeI64(ptr: outSlot, byteOffset: 0, val: val);
					return true;
				}
			} else if { diff < 0 } then {
				if { !blocking } then { return false; }
				if { Mem:atomicLoadI64(addr: lfStatePtr + 128) != 0 && Mem:atomicLoadI64(addr: lfStatePtr) <= pos } then {
					return false;
				}
				lfParkConsumer();
			}
		}
		return false;
	}

	## Enqueues an ARC object [item] if open (blocking while full when bounded) and wakes one waiting consumer.
	Function is push(Any is item){
		if { lfMode } then {
			local Int is addr: Mem:objToAddr(obj: item);
			if { addr != 0 } then { Mem:retainAddr(objAddr: addr); }
			lfPushRaw(rawVal: addr, arcItem: true);
			return;
		}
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
		if { lfMode } then {
			lfPushRaw(rawVal: bits, arcItem: false);
			return;
		}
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
		if { lfMode } then {
			local Int is box: Mem:alloc(bytes: 8);
			local Boolean is ok: lfDequeueRaw(blocking: false, arcItem: true, outSlot: box);
			local Int is addr: if({ ok }, { Mem:loadI64(ptr: box, byteOffset: 0) }, { 0 });
			Mem:free(ptr: box);
			if { ok } then {
				if { addr != 0 } then { Mem:claimPoolAddr(objAddr: addr); }
				return Mem:scalarToAny(val: addr);
			}
			return default;
		}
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
		if { lfMode } then {
			local Int is pos: Mem:atomicLoadI64(addr: lfStatePtr + 64);
			while { true } {
				local Int is off: (pos & lfMask) * 16;
				local Int is seq: Mem:atomicLoadI64(addr: lfSlotsPtr + off);
				local Int is diff: seq - (pos + 1);
				if { diff == 0 } then {
					if { Mem:atomicCasI64(addr: lfStatePtr + 64, expected: pos, desired: pos + 1) } then {
						local Int is val: Mem:loadI64(ptr: lfSlotsPtr, byteOffset: off + 8);
						Mem:atomicAddI64(addr: lfSlotsPtr + off, delta: lfMask);
						if { Mem:atomicLoadI64(addr: lfStatePtr + 320) > 0 } then {
							Mem:atomicAddI64(addr: lfStatePtr + 384, delta: 1);
							Mem:wakeWord(addr: lfStatePtr + 384);
						}
						return val;
					}
					pos: Mem:atomicLoadI64(addr: lfStatePtr + 64);
				} else if { diff < 0 } then {
					return default;
				} else {
					pos: Mem:atomicLoadI64(addr: lfStatePtr + 64);
				}
			}
		}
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
		if { lfMode } then {
			local Int is box: Mem:alloc(bytes: 8);
			local Boolean is ok: lfDequeueRaw(blocking: true, arcItem: true, outSlot: box);
			local Int is addr: if({ ok }, { Mem:loadI64(ptr: box, byteOffset: 0) }, { 0 });
			Mem:free(ptr: box);
			if { ok } then {
				if { addr != 0 } then { Mem:claimPoolAddr(objAddr: addr); }
				return Mem:scalarToAny(val: addr);
			}
			return default;
		}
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
		if { lfMode } then {
			while { true } {
				local Int is pos: Mem:atomicLoadI64(addr: lfStatePtr + 64);
				local Int is off: (pos & lfMask) * 16;
				local Int is seq: Mem:atomicLoadI64(addr: lfSlotsPtr + off);
				local Int is diff: seq - (pos + 1);
				if { diff == 0 } then {
					if { Mem:atomicCasI64(addr: lfStatePtr + 64, expected: pos, desired: pos + 1) } then {
						local Int is val: Mem:loadI64(ptr: lfSlotsPtr, byteOffset: off + 8);
						Mem:atomicAddI64(addr: lfSlotsPtr + off, delta: lfMask);
						if { Mem:atomicLoadI64(addr: lfStatePtr + 320) > 0 } then {
							Mem:atomicAddI64(addr: lfStatePtr + 384, delta: 1);
							Mem:wakeWord(addr: lfStatePtr + 384);
						}
						return val;
					}
				} else if { diff < 0 } then {
					if { Mem:atomicLoadI64(addr: lfStatePtr + 128) != 0 && Mem:atomicLoadI64(addr: lfStatePtr) <= pos } then {
						return default;
					}
					lfParkConsumer();
				}
			}
		}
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
		if { lfMode } then {
			local Array of Any is lfOut: Array();
			local Int is box: Mem:alloc(bytes: 8);
			local Int is limit: lfCap;
			local Int is taken: 0;
			while { taken < limit && lfDequeueRaw(blocking: false, arcItem: true, outSlot: box) } {
				local Int is addr: Mem:loadI64(ptr: box, byteOffset: 0);
				if { addr != 0 } then { Mem:claimPoolAddr(objAddr: addr); }
				lfOut:add(item: Mem:scalarToAny(val: addr));
				taken++;
			}
			Mem:free(ptr: box);
			return lfOut;
		}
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
		if { lfMode } then {
			local Array of Int is lfOut: Array();
			local Int is box: Mem:alloc(bytes: 8);
			local Int is limit: lfCap;
			local Int is taken: 0;
			while { taken < limit && lfDequeueRaw(blocking: false, arcItem: false, outSlot: box) } {
				lfOut:add(item: Mem:loadI64(ptr: box, byteOffset: 0));
				taken++;
			}
			Mem:free(ptr: box);
			return lfOut;
		}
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
		if { lfMode } then {
			Mem:atomicStoreI64(addr: lfStatePtr + 128, val: 1);
			Mem:atomicAddI64(addr: lfStatePtr + 256, delta: 1);
			Mem:wakeWord(addr: lfStatePtr + 256);
			Mem:atomicAddI64(addr: lfStatePtr + 384, delta: 1);
			Mem:wakeWord(addr: lfStatePtr + 384);
			return;
		}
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
		if { lfMode } then { return Mem:atomicLoadI64(addr: lfStatePtr + 128) != 0; }
		Thread:mutexLock(handle: mtx);
		local Boolean is res: closed;
		Thread:mutexUnlock(handle: mtx);
		return res;
	}

	## Returns the number of currently buffered items.
	Function of Int is length(){
		if { lfMode } then {
			local Int is enq: Mem:atomicLoadI64(addr: lfStatePtr);
			local Int is deq: Mem:atomicLoadI64(addr: lfStatePtr + 64);
			local Int is diff: enq - deq;
			if { diff < 0 } then { return 0; }
			if { diff > lfCap } then { return lfCap; }
			return diff;
		}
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
		if { lfMode } then {
			local Array of Any is lfOut: Array();
			local Int is box: Mem:alloc(bytes: 8);
			if { lfDequeueRaw(blocking: false, arcItem: true, outSlot: box) } then {
				local Int is addr: Mem:loadI64(ptr: box, byteOffset: 0);
				if { addr != 0 } then { Mem:claimPoolAddr(objAddr: addr); }
				lfOut:add(item: Mem:scalarToAny(val: addr));
			}
			Mem:free(ptr: box);
			return lfOut;
		}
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
		if { lfMode } then {
			local Array of Int is lfOut: Array();
			local Int is box: Mem:alloc(bytes: 8);
			if { lfDequeueRaw(blocking: false, arcItem: false, outSlot: box) } then {
				lfOut:add(item: Mem:loadI64(ptr: box, byteOffset: 0));
			}
			Mem:free(ptr: box);
			return lfOut;
		}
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
		if { lfMode } then {
			local Array of Any is lfOut: Array();
			local Int is box: Mem:alloc(bytes: 8);
			if { lfDequeueRaw(blocking: true, arcItem: true, outSlot: box) } then {
				local Int is addr: Mem:loadI64(ptr: box, byteOffset: 0);
				if { addr != 0 } then { Mem:claimPoolAddr(objAddr: addr); }
				lfOut:add(item: Mem:scalarToAny(val: addr));
			}
			Mem:free(ptr: box);
			return lfOut;
		}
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
		if { lfMode } then {
			local Array of Int is lfOut: Array();
			local Int is box: Mem:alloc(bytes: 8);
			if { lfDequeueRaw(blocking: true, arcItem: false, outSlot: box) } then {
				lfOut:add(item: Mem:loadI64(ptr: box, byteOffset: 0));
			}
			Mem:free(ptr: box);
			return lfOut;
		}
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
		if { lfMode } then {
			local Boolean is lfArc: lfStatePtr != 0 && Mem:atomicLoadI64(addr: lfStatePtr + 448) != 0;
			if { lfArc && lfSlotsPtr != 0 } then {
				local Int is box: Mem:alloc(bytes: 8);
				while { lfDequeueRaw(blocking: false, arcItem: true, outSlot: box) } {
					local Int is addr: Mem:loadI64(ptr: box, byteOffset: 0);
					if { addr != 0 } then { Mem:releaseAddr(objAddr: addr); }
				}
				Mem:free(ptr: box);
			}
			if { lfSlotsPtr != 0 } then {
				Mem:free(ptr: lfSlotsPtr);
				lfSlotsPtr: 0;
			}
			if { lfStatePtr != 0 } then {
				Mem:free(ptr: lfStatePtr);
				lfStatePtr: 0;
			}
			lfMode: false;
		}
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
