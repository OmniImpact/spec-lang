#! Package base:sysabi:windows
#! Windows implementation of [AudioAbi] backed by WinMM `waveOut*` with a 6-buffer event-signaled ring.

Class of AudioAbi is WindowsAudioAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [AudioError, as Defer(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', AudioAbi],
		['base', 'sysabi', 'windows', Win32Audio]
	];

	# 8 concurrent streams; each stream owns 6 WAVEHDR slots (48 bytes each on Win64).
	held SpinLock is winLock: ();
	held [Int] is waveHandles: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is eventHandles: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is hdrArrays: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is bufTables: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is capTables: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is useTables: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is nextIdx: [0, 0, 0, 0, 0, 0, 0, 0];

	local Function is zeroBytes(Int is ptr, Int is n){
		local Int is i: 0;
		while { i < n } {
			Mem:storeByte(ptr: ptr, byteOffset: i, val: 0);
			i++;
		}
	}

	local Function is storeU16(Int is ptr, Int is off, Int is val){
		Mem:storeByte(ptr: ptr, byteOffset: off, val: val & 255);
		Mem:storeByte(ptr: ptr, byteOffset: off + 1, val: (val >> 8) & 255);
	}

	replace Function of Result[Int, AudioError] is open(Int is sampleRate, Int is channels, Int is format){
		local Int is sr: if({ sampleRate > 0 }, { sampleRate }, { 44100 });
		local Int is ch: if({ channels > 0 }, { channels }, { 2 });
		WindowsAudioAbi:winLock:lock();
		Defer:push(action: { WindowsAudioAbi:winLock:unlock(); });
		local Int is slot: -1;
		local Int is i: 0;
		while { i < 8 && slot < 0 } {
			if { WindowsAudioAbi:waveHandles:get(index: i, default: 0) == 0 } then { slot: i; }
			i++;
		}
		if { slot < 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'Maximum concurrent audio streams reached'));
		}
		# WAVEFORMATEX (18 bytes, zeroed 24-byte buffer)
		local Int is wfx: Mem:alloc(bytes: 24);
		zeroBytes(ptr: wfx, n: 24);
		local Int is fmtTag: if({ format == 2 }, { 3 }, { 1 });
		local Int is bits: if({ format == 2 }, { 32 }, { 16 });
		local Int is blockAlign: ch * (bits / 8);
		# WAVE_FORMAT_PCM = 1, WAVE_FORMAT_IEEE_FLOAT = 3
		storeU16(ptr: wfx, off: 0, val: fmtTag);
		storeU16(ptr: wfx, off: 2, val: ch);
		Mem:storeI32(ptr: wfx, byteOffset: 4, val: sr);
		Mem:storeI32(ptr: wfx, byteOffset: 8, val: sr * blockAlign);
		storeU16(ptr: wfx, off: 12, val: blockAlign);
		storeU16(ptr: wfx, off: 14, val: bits);
		storeU16(ptr: wfx, off: 16, val: 0);

		local RawPtr is hEvent: Win32Audio:CreateEventW(
			lpEventAttributes: 0 as RawPtr,
			bManualReset: 0 as Int32,
			bInitialState: 0 as Int32,
			lpName: 0 as RawPtr
		);
		if { (hEvent as Int) == 0 } then {
			Mem:free(ptr: wfx);
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'CreateEventW failed'));
		}
		local Int is hOut: Mem:alloc(bytes: 8);
		Mem:storeI64(ptr: hOut, byteOffset: 0, val: 0);
		# WAVE_MAPPER = 0xFFFFFFFF (4294967295), CALLBACK_EVENT = 0x50000 (327680)
		local UInt32 is rc: Win32Audio:waveOutOpen(
			phwo: hOut as RawPtr,
			uDeviceID: 4294967295 as UInt32,
			pwfx: wfx as RawPtr,
			dwCallback: hEvent as Int,
			dwInstance: 0,
			fdwOpen: 327680 as UInt32
		);
		local Int is hWave: Mem:loadI64(ptr: hOut, byteOffset: 0);
		Mem:free(ptr: hOut);
		Mem:free(ptr: wfx);
		if { (rc as Int) != 0 || hWave == 0 } then {
			Win32Audio:CloseHandle(hObject: hEvent);
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'waveOutOpen failed'));
		}
		local Int is hdrs: Mem:alloc(bytes: 6 * 48);
		local Int is bufs: Mem:alloc(bytes: 6 * 8);
		local Int is caps: Mem:alloc(bytes: 6 * 8);
		local Int is uses: Mem:alloc(bytes: 6 * 8);
		zeroBytes(ptr: hdrs, n: 6 * 48);
		zeroBytes(ptr: bufs, n: 6 * 8);
		zeroBytes(ptr: caps, n: 6 * 8);
		zeroBytes(ptr: uses, n: 6 * 8);

		WindowsAudioAbi:waveHandles:set(index: slot, item: hWave);
		WindowsAudioAbi:eventHandles:set(index: slot, item: hEvent as Int);
		WindowsAudioAbi:hdrArrays:set(index: slot, item: hdrs);
		WindowsAudioAbi:bufTables:set(index: slot, item: bufs);
		WindowsAudioAbi:capTables:set(index: slot, item: caps);
		WindowsAudioAbi:useTables:set(index: slot, item: uses);
		WindowsAudioAbi:nextIdx:set(index: slot, item: 0);
		return Result:Ok(value: slot + 1);
	}

	replace Function of Result[Int, AudioError] is write(Int is handle, Int is dataAddr, Int is len){
		local Int is idx: handle - 1;
		if { idx < 0 || idx >= 8 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		WindowsAudioAbi:winLock:lock();
		Defer:push(action: { WindowsAudioAbi:winLock:unlock(); });
		local Int is hWave: WindowsAudioAbi:waveHandles:get(index: idx, default: 0);
		if { hWave == 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		if { dataAddr == 0 || len <= 0 } then { return Result:Ok(value: 0); }
		local Int is hEvent: WindowsAudioAbi:eventHandles:get(index: idx, default: 0);
		local Int is hdrs: WindowsAudioAbi:hdrArrays:get(index: idx, default: 0);
		local Int is bufs: WindowsAudioAbi:bufTables:get(index: idx, default: 0);
		local Int is caps: WindowsAudioAbi:capTables:get(index: idx, default: 0);
		local Int is uses: WindowsAudioAbi:useTables:get(index: idx, default: 0);
		local Int is bi: WindowsAudioAbi:nextIdx:get(index: idx, default: 0);
		local Int is hdrPtr: hdrs + bi * 48;

		# Wait while slot is still in use and WHDR_DONE (1) is not set (dwFlags at offset 24)
		while { Mem:loadI64(ptr: uses, byteOffset: bi * 8) != 0 && (Mem:loadI32(ptr: hdrPtr, byteOffset: 24) & 1) == 0 } {
			Win32Audio:WaitForSingleObject(hHandle: hEvent as RawPtr, dwMilliseconds: 20 as UInt32);
		}
		if { Mem:loadI64(ptr: uses, byteOffset: bi * 8) != 0 } then {
			Win32Audio:waveOutUnprepareHeader(hwo: hWave as RawPtr, pwh: hdrPtr as RawPtr, cbwh: 48 as UInt32);
			Mem:storeI64(ptr: uses, byteOffset: bi * 8, val: 0);
		}
		local Int is curBuf: Mem:loadI64(ptr: bufs, byteOffset: bi * 8);
		local Int is curCap: Mem:loadI64(ptr: caps, byteOffset: bi * 8);
		if { len > curCap } then {
			if { curBuf != 0 } then { Mem:free(ptr: curBuf); }
			curBuf: Mem:alloc(bytes: len);
			Mem:storeI64(ptr: bufs, byteOffset: bi * 8, val: curBuf);
			Mem:storeI64(ptr: caps, byteOffset: bi * 8, val: len);
		}
		Mem:copy(dst: curBuf, src: dataAddr, bytes: len);
		zeroBytes(ptr: hdrPtr, n: 48);
		Mem:storeI64(ptr: hdrPtr, byteOffset: 0, val: curBuf);
		Mem:storeI32(ptr: hdrPtr, byteOffset: 8, val: len);

		if { (Win32Audio:waveOutPrepareHeader(hwo: hWave as RawPtr, pwh: hdrPtr as RawPtr, cbwh: 48 as UInt32) as Int) != 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'waveOutPrepareHeader failed'));
		}
		if { (Win32Audio:waveOutWrite(hwo: hWave as RawPtr, pwh: hdrPtr as RawPtr, cbwh: 48 as UInt32) as Int) != 0 } then {
			Win32Audio:waveOutUnprepareHeader(hwo: hWave as RawPtr, pwh: hdrPtr as RawPtr, cbwh: 48 as UInt32);
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'waveOutWrite failed'));
		}
		Mem:storeI64(ptr: uses, byteOffset: bi * 8, val: 1);
		WindowsAudioAbi:nextIdx:set(index: idx, item: (bi + 1) % 6);
		return Result:Ok(value: len);
	}

	replace Function of Int is drain(Int is handle){
		local Int is idx: handle - 1;
		if { idx < 0 || idx >= 8 } then { return 0; }
		WindowsAudioAbi:winLock:lock();
		Defer:push(action: { WindowsAudioAbi:winLock:unlock(); });
		local Int is hWave: WindowsAudioAbi:waveHandles:get(index: idx, default: 0);
		if { hWave == 0 } then { return 0; }
		local Int is hEvent: WindowsAudioAbi:eventHandles:get(index: idx, default: 0);
		local Int is hdrs: WindowsAudioAbi:hdrArrays:get(index: idx, default: 0);
		local Int is uses: WindowsAudioAbi:useTables:get(index: idx, default: 0);
		local Int is guard: 0;
		local Boolean is pending: true;
		while { guard < 100 && pending } {
			pending: false;
			local Int is bi: 0;
			while { bi < 6 } {
				if { Mem:loadI64(ptr: uses, byteOffset: bi * 8) != 0 } then {
					local Int is hdrPtr: hdrs + bi * 48;
					if { (Mem:loadI32(ptr: hdrPtr, byteOffset: 24) & 1) != 0 } then {
						Win32Audio:waveOutUnprepareHeader(hwo: hWave as RawPtr, pwh: hdrPtr as RawPtr, cbwh: 48 as UInt32);
						Mem:storeI64(ptr: uses, byteOffset: bi * 8, val: 0);
					} else {
						pending: true;
					}
				}
				bi++;
			}
			if { pending } then {
				Win32Audio:WaitForSingleObject(hHandle: hEvent as RawPtr, dwMilliseconds: 20 as UInt32);
			}
			guard++;
		}
		return 0;
	}

	replace Function is close(Int is handle){
		local Int is idx: handle - 1;
		if { idx >= 0 && idx < 8 } then {
			WindowsAudioAbi:winLock:lock();
			Defer:push(action: { WindowsAudioAbi:winLock:unlock(); });
			local Int is hWave: WindowsAudioAbi:waveHandles:get(index: idx, default: 0);
			if { hWave != 0 } then {
				local Int is hEvent: WindowsAudioAbi:eventHandles:get(index: idx, default: 0);
				local Int is hdrs: WindowsAudioAbi:hdrArrays:get(index: idx, default: 0);
				local Int is bufs: WindowsAudioAbi:bufTables:get(index: idx, default: 0);
				local Int is caps: WindowsAudioAbi:capTables:get(index: idx, default: 0);
				local Int is uses: WindowsAudioAbi:useTables:get(index: idx, default: 0);
				if { hEvent != 0 } then { Win32Audio:SetEvent(hEvent: hEvent as RawPtr); }
				Win32Audio:waveOutReset(hwo: hWave as RawPtr);
				local Int is bi: 0;
				while { bi < 6 } {
					if { Mem:loadI64(ptr: uses, byteOffset: bi * 8) != 0 } then {
						Win32Audio:waveOutUnprepareHeader(hwo: hWave as RawPtr, pwh: (hdrs + bi * 48) as RawPtr, cbwh: 48 as UInt32);
					}
					local Int is bPtr: Mem:loadI64(ptr: bufs, byteOffset: bi * 8);
					if { bPtr != 0 } then { Mem:free(ptr: bPtr); }
					bi++;
				}
				Win32Audio:waveOutClose(hwo: hWave as RawPtr);
				if { hEvent != 0 } then { Win32Audio:CloseHandle(hObject: hEvent as RawPtr); }
				Mem:free(ptr: hdrs);
				Mem:free(ptr: bufs);
				Mem:free(ptr: caps);
				Mem:free(ptr: uses);
				WindowsAudioAbi:waveHandles:set(index: idx, item: 0);
				WindowsAudioAbi:eventHandles:set(index: idx, item: 0);
				WindowsAudioAbi:hdrArrays:set(index: idx, item: 0);
				WindowsAudioAbi:bufTables:set(index: idx, item: 0);
				WindowsAudioAbi:capTables:set(index: idx, item: 0);
				WindowsAudioAbi:useTables:set(index: idx, item: 0);
				WindowsAudioAbi:nextIdx:set(index: idx, item: 0);
			}
		}
	}
}
