#! Package base:sys
#! Native audio playback device. Linux ALSA runs in pure Spec via `DynLib`;
#! Windows (WinMM) and macOS (AudioQueue) delegate to the minimal OS callback floor.

Class is AudioDevice{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [AudioError, CStructBuf, as Defer(), as DynLib(), as Mem(), OsError, as Process(), SpinLock]],
		['base', 'struct', List],
		['base', 'sysinternal', Audio]
	];

	held SpinLock is alsaLock: ();
	# alsaFns slots: 0=lib, 1=open, 2=set_params, 3=writei, 4=drain, 5=close, 6=recover
	held [Int] is alsaFns: [0, 0, 0, 0, 0, 0, 0];
	held [Int] is alsaHandles: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is alsaChannels: [0, 0, 0, 0, 0, 0, 0, 0];

	local Function of Boolean is initAlsa(){
		if { AudioDevice:alsaFns:get(index: 0, default: 0) != 0 } then { return true; }
		local Int is lib: DynLib:open(path: 'libasound.so.2');
		if { lib == 0 } then { lib: DynLib:open(path: 'libasound.so'); }
		if { lib == 0 } then { return false; }
		local Int is fOpen: DynLib:sym(handle: lib, name: 'snd_pcm_open');
		local Int is fCfg: DynLib:sym(handle: lib, name: 'snd_pcm_set_params');
		local Int is fWrite: DynLib:sym(handle: lib, name: 'snd_pcm_writei');
		if { fOpen == 0 || fCfg == 0 || fWrite == 0 } then {
			DynLib:close(handle: lib);
			return false;
		}
		AudioDevice:alsaFns:set(index: 1, item: fOpen);
		AudioDevice:alsaFns:set(index: 2, item: fCfg);
		AudioDevice:alsaFns:set(index: 3, item: fWrite);
		AudioDevice:alsaFns:set(index: 4, item: DynLib:sym(handle: lib, name: 'snd_pcm_drain'));
		AudioDevice:alsaFns:set(index: 5, item: DynLib:sym(handle: lib, name: 'snd_pcm_close'));
		AudioDevice:alsaFns:set(index: 6, item: DynLib:sym(handle: lib, name: 'snd_pcm_recover'));
		AudioDevice:alsaFns:set(index: 0, item: lib);
		return true;
	}

	local Function of SpecError of AudioError is lastError(AudioError is kind){
		return SpecError(kind: kind, description: OsError:lastMessage(default: 'Audio error'));
	}

	local Function of Result[Int, AudioError] is openAlsa(Int is sampleRate, Int is channels){
		local Int is sr: if({ sampleRate > 0 }, { sampleRate }, { 44100 });
		local Int is ch: if({ channels > 0 }, { channels }, { 2 });
		AudioDevice:alsaLock:lock();
		Defer:push(action: { AudioDevice:alsaLock:unlock(); });
		local Int is slot: -1;
		local Int is i: 0;
		while { i < 8 && slot < 0 } {
			if { AudioDevice:alsaHandles:get(index: i, default: 0) == 0 } then { slot: i; }
			i++;
		}
		if { slot < 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'Maximum concurrent audio streams reached'));
		}
		if { !initAlsa() } then {
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'Failed to load ALSA (libasound.so.2)'));
		}
		local CStructBuf is pcmOut: (bytes: 8);
		local Int is devPtr: CStructBuf:allocCStr(s: 'default');
		local Int is fnOpen: AudioDevice:alsaFns:get(index: 1, default: 0);
		local Int is rcOpen: DynLib:callI32_4(fnPtr: fnOpen, a0: pcmOut:addr(), a1: devPtr, a2: 0, a3: 0);
		local Int is pcm: pcmOut:getI64(offset: 0);
		Mem:free(ptr: devPtr);
		pcmOut:free();
		if { rcOpen != 0 || pcm == 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'Failed to open ALSA PCM device'));
		}
		# SND_PCM_FORMAT_S16_LE=2, SND_PCM_ACCESS_RW_INTERLEAVED=3, soft_resample=1, latency=30000us
		local Int is fnCfg: AudioDevice:alsaFns:get(index: 2, default: 0);
		local Int is rcCfg: DynLib:callI32_7(fnPtr: fnCfg, a0: pcm, a1: 2, a2: 3, a3: ch, a4: sr, a5: 1, a6: 30000);
		if { rcCfg != 0 } then {
			local Int is fnCls: AudioDevice:alsaFns:get(index: 5, default: 0);
			if { fnCls != 0 } then { DynLib:callI32_1(fnPtr: fnCls, a0: pcm); }
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'Failed to configure ALSA PCM parameters'));
		}
		AudioDevice:alsaHandles:set(index: slot, item: pcm);
		AudioDevice:alsaChannels:set(index: slot, item: ch);
		return Result:Ok(value: slot + 1);
	}

	local Function of Result[Int, AudioError] is writeAlsa(Int is handle, Int is dataAddr, Int is len){
		local Int is idx: handle - 1;
		if { idx < 0 || idx >= 8 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		AudioDevice:alsaLock:lock();
		Defer:push(action: { AudioDevice:alsaLock:unlock(); });
		local Int is pcm: AudioDevice:alsaHandles:get(index: idx, default: 0);
		local Int is ch: AudioDevice:alsaChannels:get(index: idx, default: 2);
		if { pcm == 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		if { dataAddr == 0 || len <= 0 } then { return Result:Ok(value: 0); }
		local Int is bpf: ch * 2;
		local Int is frames: len / bpf;
		local Int is fnWrite: AudioDevice:alsaFns:get(index: 3, default: 0);
		local Int is fnRec: AudioDevice:alsaFns:get(index: 6, default: 0);
		local Int is res: DynLib:callI64_3(fnPtr: fnWrite, a0: pcm, a1: dataAddr, a2: frames);
		if { res < 0 && fnRec != 0 } then {
			local Int is rec: DynLib:callI32_3(fnPtr: fnRec, a0: pcm, a1: res, a2: 0);
			if { rec == 0 } then {
				res: DynLib:callI64_3(fnPtr: fnWrite, a0: pcm, a1: dataAddr, a2: frames);
			}
		}
		if { res < 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Failed to write ALSA audio samples'));
		}
		return Result:Ok(value: res * bpf);
	}

	## Opens a native audio playback handle, returning `Result[Int, AudioError]`.
	Function of Result[Int, AudioError] is open(Int is sampleRate, Int is channels, Int is format){
		if { Process:osName() == 'linux' } then {
			return openAlsa(sampleRate: sampleRate, channels: channels);
		}
		local Int is h: base:sysinternal:Audio:pal_audio_open(sample_rate: sampleRate, channels: channels, format: format);
		if { h < 0 } then {
			return Result:Err(error: lastError(kind: AudioError:OPEN_FAILED));
		}
		return Result:Ok(value: h);
	}

	## Writes PCM bytes from [buffer] to [handle], returning `Result[Int, AudioError]`.
	Function of Result[Int, AudioError] is write(Int is handle, List of Byte is buffer){
		local Int is ptr: buffer:rawDataAddr();
		local Int is len: buffer:length();
		if { Process:osName() == 'linux' } then {
			return writeAlsa(handle: handle, dataAddr: ptr, len: len);
		}
		local Int is n: base:sysinternal:Audio:pal_audio_write(handle: handle, data_addr: ptr, len: len);
		if { n < 0 } then {
			return Result:Err(error: lastError(kind: AudioError:WRITE_FAILED));
		}
		return Result:Ok(value: n);
	}

	## Drains pending audio frames for [handle].
	Function of Int is drain(Int is handle){
		if { Process:osName() == 'linux' } then {
			local Int is idx: handle - 1;
			if { idx >= 0 && idx < 8 } then {
				AudioDevice:alsaLock:lock();
				Defer:push(action: { AudioDevice:alsaLock:unlock(); });
				local Int is pcm: AudioDevice:alsaHandles:get(index: idx, default: 0);
				local Int is fnDrain: AudioDevice:alsaFns:get(index: 4, default: 0);
				if { pcm != 0 && fnDrain != 0 } then {
					DynLib:callI32_1(fnPtr: fnDrain, a0: pcm);
				}
			}
			return 0;
		}
		return base:sysinternal:Audio:audio_drain(handle: handle);
	}

	## Closes [handle] and releases hardware resources.
	Function is close(Int is handle){
		if { Process:osName() == 'linux' } then {
			local Int is idx: handle - 1;
			if { idx >= 0 && idx < 8 } then {
				AudioDevice:alsaLock:lock();
				Defer:push(action: { AudioDevice:alsaLock:unlock(); });
				local Int is pcm: AudioDevice:alsaHandles:get(index: idx, default: 0);
				local Int is fnCls: AudioDevice:alsaFns:get(index: 5, default: 0);
				if { pcm != 0 && fnCls != 0 } then {
					DynLib:callI32_1(fnPtr: fnCls, a0: pcm);
				}
				AudioDevice:alsaHandles:set(index: idx, item: 0);
				AudioDevice:alsaChannels:set(index: idx, item: 0);
			}
			return;
		}
		base:sysinternal:Audio:audio_close(handle: handle);
	}
}
