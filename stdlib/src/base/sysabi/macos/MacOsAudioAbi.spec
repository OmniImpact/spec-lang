#! Package base:sysabi:macos
#! macOS implementation of [AudioAbi] backed by `AudioToolbox` `AudioQueue` and a flat C-ABI render callback.

Class of AudioAbi is MacOsAudioAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [AudioError, as Defer(), as Mem(), SpinLock, as Time()]],
		['base', 'sysabi', 'interfaces', AudioAbi],
		['base', 'sysabi', 'macos', AudioToolbox]
	];

	held SpinLock is aqLock: ();
	held [Int] is aqQueues: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is aqInFlightPtrs: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is aqStarted: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is aqClosing: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is aqActiveOps: [0, 0, 0, 0, 0, 0, 0, 0];

	replace Function of Result[Int, AudioError] is open(Int is sampleRate, Int is channels, Int is format){
		local Int is sr: if({ sampleRate > 0 }, { sampleRate }, { 44100 });
		local Int is ch: if({ channels > 0 }, { channels }, { 2 });
		local Int is fmt: if({ format > 0 }, { format }, { 1 });
		MacOsAudioAbi:aqLock:lock();
		Defer:push(action: { MacOsAudioAbi:aqLock:unlock(); });
		local Int is slot: -1;
		local Int is i: 0;
		while { i < 8 && slot < 0 } {
			if { MacOsAudioAbi:aqQueues:get(index: i, default: 0) == 0 } then { slot: i; }
			i++;
		}
		if { slot < 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'Maximum concurrent audio streams reached'));
		}
		local Int is inFlightPtr: Mem:alloc(bytes: 8);
		Mem:atomicStoreI64(addr: inFlightPtr, val: 0);
		# AudioStreamBasicDescription (40 bytes)
		local Int is desc: Mem:alloc(bytes: 40);
		Mem:storeF64(ptr: desc, byteOffset: 0, val: sr as Float);
		# kAudioFormatLinearPCM = 'lpcm' = 0x6C70636D
		Mem:storeI32(ptr: desc, byteOffset: 8, val: 1819304813);
		local Int is flags: if({ fmt == 2 }, { 9 }, { 12 });
		local Int is bpf: if({ fmt == 2 }, { ch * 4 }, { ch * 2 });
		local Int is bits: if({ fmt == 2 }, { 32 }, { 16 });
		Mem:storeI32(ptr: desc, byteOffset: 12, val: flags);
		Mem:storeI32(ptr: desc, byteOffset: 16, val: bpf);
		Mem:storeI32(ptr: desc, byteOffset: 20, val: 1);
		Mem:storeI32(ptr: desc, byteOffset: 24, val: bpf);
		Mem:storeI32(ptr: desc, byteOffset: 28, val: ch);
		Mem:storeI32(ptr: desc, byteOffset: 32, val: bits);
		Mem:storeI32(ptr: desc, byteOffset: 36, val: 0);

		local Int is qOut: Mem:alloc(bytes: 8);
		Mem:storeI64(ptr: qOut, byteOffset: 0, val: 0);
		local RawPtr is cbPtr: AudioToolbox:queueOutputCallback;
		local Int32 is status: AudioToolbox:AudioQueueNewOutput(
			inFormat: desc as RawPtr,
			inCallbackProc: cbPtr,
			inUserData: inFlightPtr as RawPtr,
			inCallbackRunLoop: 0 as RawPtr,
			inCallbackRunLoopMode: 0 as RawPtr,
			inFlags: 0 as UInt32,
			outAQ: qOut as RawPtr
		);
		local Int is queue: Mem:loadI64(ptr: qOut, byteOffset: 0);
		Mem:free(ptr: qOut);
		Mem:free(ptr: desc);
		if { (status as Int) != 0 || queue == 0 } then {
			Mem:free(ptr: inFlightPtr);
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'AudioQueueNewOutput failed'));
		}
		MacOsAudioAbi:aqQueues:set(index: slot, item: queue);
		MacOsAudioAbi:aqInFlightPtrs:set(index: slot, item: inFlightPtr);
		MacOsAudioAbi:aqStarted:set(index: slot, item: 0);
		MacOsAudioAbi:aqClosing:set(index: slot, item: 0);
		return Result:Ok(value: slot + 1);
	}

	replace Function of Result[Int, AudioError] is write(Int is handle, Int is dataAddr, Int is len){
		local Int is idx: handle - 1;
		if { idx < 0 || idx >= 8 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		MacOsAudioAbi:aqLock:lock();
		local Int is queue: MacOsAudioAbi:aqQueues:get(index: idx, default: 0);
		local Int is inFlightPtr: MacOsAudioAbi:aqInFlightPtrs:get(index: idx, default: 0);
		local Int is closing: MacOsAudioAbi:aqClosing:get(index: idx, default: 0);
		if { queue == 0 || inFlightPtr == 0 || closing != 0 } then {
			MacOsAudioAbi:aqLock:unlock();
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		MacOsAudioAbi:aqActiveOps:set(index: idx, item: MacOsAudioAbi:aqActiveOps:get(index: idx, default: 0) + 1);
		MacOsAudioAbi:aqLock:unlock();
		Defer:push(action: {
			MacOsAudioAbi:aqLock:lock();
			local Int is curOps: MacOsAudioAbi:aqActiveOps:get(index: idx, default: 1);
			MacOsAudioAbi:aqActiveOps:set(index: idx, item: if({ curOps > 0 }, { curOps - 1 }, { 0 }));
			MacOsAudioAbi:aqLock:unlock();
		});
		if { dataAddr == 0 || len <= 0 } then { return Result:Ok(value: 0); }

		while { Mem:atomicLoadI64(addr: inFlightPtr) >= 8 } {
			MacOsAudioAbi:aqLock:lock();
			local Int is cNow: MacOsAudioAbi:aqClosing:get(index: idx, default: 1);
			local Int is qNow: MacOsAudioAbi:aqQueues:get(index: idx, default: 0);
			MacOsAudioAbi:aqLock:unlock();
			if { cNow != 0 || qNow == 0 } then {
				return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream closed while writing'));
			}
			Time:sleepMs(ms: 2);
		}

		local Int is bufOut: Mem:alloc(bytes: 8);
		Mem:storeI64(ptr: bufOut, byteOffset: 0, val: 0);
		local Int32 is aStatus: AudioToolbox:AudioQueueAllocateBuffer(
			inAQ: queue as RawPtr,
			inBufferByteSize: (len & 4294967295) as UInt32,
			outBuffer: bufOut as RawPtr
		);
		local Int is aqBuf: Mem:loadI64(ptr: bufOut, byteOffset: 0);
		Mem:free(ptr: bufOut);
		if { (aStatus as Int) != 0 || aqBuf == 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Failed to allocate AudioToolbox buffer'));
		}
		# AudioQueueBuffer layout (64-bit Darwin): offset 8 = mAudioData (ptr), offset 16 = mAudioDataByteSize (u32)
		local Int is dstData: Mem:loadI64(ptr: aqBuf, byteOffset: 8);
		Mem:copy(dst: dstData, src: dataAddr, bytes: len);
		Mem:storeI32(ptr: aqBuf, byteOffset: 16, val: len);

		Mem:atomicAddI64(addr: inFlightPtr, delta: 1);
		local Int32 is eStatus: AudioToolbox:AudioQueueEnqueueBuffer(
			inAQ: queue as RawPtr,
			inBuffer: aqBuf as RawPtr,
			inNumPacketDescs: 0 as UInt32,
			inPacketDescs: 0 as RawPtr
		);
		if { (eStatus as Int) != 0 } then {
			Mem:atomicAddI64(addr: inFlightPtr, delta: -1);
			AudioToolbox:AudioQueueFreeBuffer(inAQ: queue as RawPtr, inBuffer: aqBuf as RawPtr);
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'AudioQueueEnqueueBuffer failed'));
		}
		MacOsAudioAbi:aqLock:lock();
		local Int is started: MacOsAudioAbi:aqStarted:get(index: idx, default: 0);
		if { started == 0 } then {
			if { (AudioToolbox:AudioQueueStart(inAQ: queue as RawPtr, inStartTime: 0 as RawPtr) as Int) == 0 } then {
				MacOsAudioAbi:aqStarted:set(index: idx, item: 1);
			}
		}
		MacOsAudioAbi:aqLock:unlock();
		return Result:Ok(value: len);
	}

	replace Function of Int is drain(Int is handle){
		local Int is idx: handle - 1;
		if { idx < 0 || idx >= 8 } then { return 0; }
		MacOsAudioAbi:aqLock:lock();
		local Int is queue: MacOsAudioAbi:aqQueues:get(index: idx, default: 0);
		local Int is started: MacOsAudioAbi:aqStarted:get(index: idx, default: 0);
		local Int is closing: MacOsAudioAbi:aqClosing:get(index: idx, default: 0);
		if { queue == 0 || started == 0 || closing != 0 } then {
			MacOsAudioAbi:aqLock:unlock();
			return 0;
		}
		MacOsAudioAbi:aqStarted:set(index: idx, item: 0);
		MacOsAudioAbi:aqActiveOps:set(index: idx, item: MacOsAudioAbi:aqActiveOps:get(index: idx, default: 0) + 1);
		MacOsAudioAbi:aqLock:unlock();
		Defer:push(action: {
			MacOsAudioAbi:aqLock:lock();
			local Int is curOps: MacOsAudioAbi:aqActiveOps:get(index: idx, default: 1);
			MacOsAudioAbi:aqActiveOps:set(index: idx, item: if({ curOps > 0 }, { curOps - 1 }, { 0 }));
			MacOsAudioAbi:aqLock:unlock();
		});
		AudioToolbox:AudioQueueStop(inAQ: queue as RawPtr, inImmediate: 0 as UInt8);
		return 0;
	}

	local Function of Int is markClosing(Int is idx){
		MacOsAudioAbi:aqLock:lock();
		Defer:push(action: { MacOsAudioAbi:aqLock:unlock(); });
		local Int is queue: MacOsAudioAbi:aqQueues:get(index: idx, default: 0);
		if { queue == 0 || MacOsAudioAbi:aqClosing:get(index: idx, default: 0) != 0 } then {
			return 0;
		}
		MacOsAudioAbi:aqClosing:set(index: idx, item: 1);
		return queue;
	}

	local Function of Boolean is hasActiveOps(Int is idx){
		MacOsAudioAbi:aqLock:lock();
		Defer:push(action: { MacOsAudioAbi:aqLock:unlock(); });
		return MacOsAudioAbi:aqActiveOps:get(index: idx, default: 0) > 0;
	}

	local Function of Int is detachStream(Int is idx){
		MacOsAudioAbi:aqLock:lock();
		Defer:push(action: { MacOsAudioAbi:aqLock:unlock(); });
		local Int is inFlightPtr: MacOsAudioAbi:aqInFlightPtrs:get(index: idx, default: 0);
		MacOsAudioAbi:aqQueues:set(index: idx, item: 0);
		MacOsAudioAbi:aqInFlightPtrs:set(index: idx, item: 0);
		MacOsAudioAbi:aqStarted:set(index: idx, item: 0);
		MacOsAudioAbi:aqClosing:set(index: idx, item: 0);
		return inFlightPtr;
	}

	replace Function is close(Int is handle){
		local Int is idx: handle - 1;
		if { idx < 0 || idx >= 8 } then { return; }
		local Int is queue: markClosing(idx: idx);
		if { queue == 0 } then { return; }
		while { hasActiveOps(idx: idx) } {
			Time:sleepMs(ms: 1);
		}
		local Int is inFlightPtr: detachStream(idx: idx);
		AudioToolbox:AudioQueueDispose(inAQ: queue as RawPtr, inImmediate: 1 as UInt8);
		if { inFlightPtr != 0 } then {
			Mem:free(ptr: inFlightPtr);
		}
	}
}
