#! Package base:sysabi:linux
#! Linux implementation of [AudioAbi] backed by ALSA (`libasound.so.2`) via `DynLib`
#! so no `-dev` headers or link-time `.so` symlinks are required.

Class of AudioAbi is LinuxAudioAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [AudioError, CStructBuf, as Defer(), as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', AudioAbi]
	];

	held SpinLock is alsaLock: ();
	# alsaFns slots: 0=lib, 1=open, 2=set_params, 3=writei, 4=drain, 5=close, 6=recover
	held [Int] is alsaFns: [0, 0, 0, 0, 0, 0, 0];
	held [Int] is alsaHandles: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is alsaChannels: [0, 0, 0, 0, 0, 0, 0, 0];
	held [Int] is alsaBps: [2, 2, 2, 2, 2, 2, 2, 2];

	local Function of Boolean is initAlsa(){
		if { LinuxAudioAbi:alsaFns:get(index: 0, default: 0) != 0 } then { return true; }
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
		LinuxAudioAbi:alsaFns:set(index: 1, item: fOpen);
		LinuxAudioAbi:alsaFns:set(index: 2, item: fCfg);
		LinuxAudioAbi:alsaFns:set(index: 3, item: fWrite);
		LinuxAudioAbi:alsaFns:set(index: 4, item: DynLib:sym(handle: lib, name: 'snd_pcm_drain'));
		LinuxAudioAbi:alsaFns:set(index: 5, item: DynLib:sym(handle: lib, name: 'snd_pcm_close'));
		LinuxAudioAbi:alsaFns:set(index: 6, item: DynLib:sym(handle: lib, name: 'snd_pcm_recover'));
		LinuxAudioAbi:alsaFns:set(index: 0, item: lib);
		return true;
	}

	replace Function of Result[Int, AudioError] is open(Int is sampleRate, Int is channels, Int is format){
		local Int is sr: if({ sampleRate > 0 }, { sampleRate }, { 44100 });
		local Int is ch: if({ channels > 0 }, { channels }, { 2 });
		LinuxAudioAbi:alsaLock:lock();
		Defer:push(action: { LinuxAudioAbi:alsaLock:unlock(); });
		local Int is slot: -1;
		local Int is i: 0;
		while { i < 8 && slot < 0 } {
			if { LinuxAudioAbi:alsaHandles:get(index: i, default: 0) == 0 } then { slot: i; }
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
		local Int is fnOpen: LinuxAudioAbi:alsaFns:get(index: 1, default: 0);
		local Int is rcOpen: DynLib:callI32_4(fnPtr: fnOpen, a0: pcmOut:addr(), a1: devPtr, a2: 0, a3: 0);
		local Int is pcm: pcmOut:getI64(offset: 0);
		Mem:free(ptr: devPtr);
		pcmOut:free();
		if { rcOpen != 0 || pcm == 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'Failed to open ALSA PCM device'));
		}
		# SND_PCM_FORMAT_S16_LE=2, SND_PCM_FORMAT_FLOAT_LE=14, SND_PCM_ACCESS_RW_INTERLEAVED=3, soft_resample=1, latency=30000us
		local Int is alsaFmt: if({ format == 2 }, { 14 }, { 2 });
		local Int is bps: if({ format == 2 }, { 4 }, { 2 });
		local Int is fnCfg: LinuxAudioAbi:alsaFns:get(index: 2, default: 0);
		local Int is rcCfg: DynLib:callI32_7(fnPtr: fnCfg, a0: pcm, a1: alsaFmt, a2: 3, a3: ch, a4: sr, a5: 1, a6: 30000);
		if { rcCfg != 0 } then {
			local Int is fnCls: LinuxAudioAbi:alsaFns:get(index: 5, default: 0);
			if { fnCls != 0 } then { DynLib:callI32_1(fnPtr: fnCls, a0: pcm); }
			return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: 'Failed to configure ALSA PCM parameters'));
		}
		LinuxAudioAbi:alsaHandles:set(index: slot, item: pcm);
		LinuxAudioAbi:alsaChannels:set(index: slot, item: ch);
		LinuxAudioAbi:alsaBps:set(index: slot, item: bps);
		return Result:Ok(value: slot + 1);
	}

	replace Function of Result[Int, AudioError] is write(Int is handle, Int is dataAddr, Int is len){
		local Int is idx: handle - 1;
		if { idx < 0 || idx >= 8 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		LinuxAudioAbi:alsaLock:lock();
		Defer:push(action: { LinuxAudioAbi:alsaLock:unlock(); });
		local Int is pcm: LinuxAudioAbi:alsaHandles:get(index: idx, default: 0);
		local Int is ch: LinuxAudioAbi:alsaChannels:get(index: idx, default: 2);
		if { pcm == 0 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		if { dataAddr == 0 || len <= 0 } then { return Result:Ok(value: 0); }
		local Int is bps: LinuxAudioAbi:alsaBps:get(index: idx, default: 2);
		local Int is bpf: ch * bps;
		local Int is frames: len / bpf;
		local Int is fnWrite: LinuxAudioAbi:alsaFns:get(index: 3, default: 0);
		local Int is fnRec: LinuxAudioAbi:alsaFns:get(index: 6, default: 0);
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

	replace Function of Int is drain(Int is handle){
		local Int is idx: handle - 1;
		if { idx >= 0 && idx < 8 } then {
			LinuxAudioAbi:alsaLock:lock();
			Defer:push(action: { LinuxAudioAbi:alsaLock:unlock(); });
			local Int is pcm: LinuxAudioAbi:alsaHandles:get(index: idx, default: 0);
			local Int is fnDrain: LinuxAudioAbi:alsaFns:get(index: 4, default: 0);
			if { pcm != 0 && fnDrain != 0 } then {
				DynLib:callI32_1(fnPtr: fnDrain, a0: pcm);
			}
		}
		return 0;
	}

	replace Function is close(Int is handle){
		local Int is idx: handle - 1;
		if { idx >= 0 && idx < 8 } then {
			LinuxAudioAbi:alsaLock:lock();
			Defer:push(action: { LinuxAudioAbi:alsaLock:unlock(); });
			local Int is pcm: LinuxAudioAbi:alsaHandles:get(index: idx, default: 0);
			local Int is fnCls: LinuxAudioAbi:alsaFns:get(index: 5, default: 0);
			if { pcm != 0 && fnCls != 0 } then {
				DynLib:callI32_1(fnPtr: fnCls, a0: pcm);
			}
			LinuxAudioAbi:alsaHandles:set(index: idx, item: 0);
			LinuxAudioAbi:alsaChannels:set(index: idx, item: 0);
		}
	}
}
