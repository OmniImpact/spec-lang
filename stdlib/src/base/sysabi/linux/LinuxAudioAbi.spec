#! Package base:sysabi:linux
#! Linux implementation of [AudioAbi] backed by ALSA (`libasound.so.2`) via `DynLib`
#! so no `-dev` headers or link-time `.so` symlinks are required.

Class of AudioAbi is LinuxAudioAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [AudioError, CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', AudioAbi],
		['base', 'sysabi', 'linux', LinuxAlsaState]
	];

	held ||LinuxAlsaState|| is state: LinuxAlsaState();

	replace Function of Result[Int, AudioError] is open(Int is sampleRate, Int is channels, Int is format){
		local Int is sr: if({ sampleRate > 0 }, { sampleRate }, { 44100 });
		local Int is ch: if({ channels > 0 }, { channels }, { 2 });
		local Int is openedHandle: 0;
		local String is errMsg: '';
		LinuxAudioAbi:state:with(action: { (LinuxAlsaState is st)
			local Int is slot: -1;
			local Int is i: 0;
			while { i < 8 && slot < 0 } {
				if { st:alsaHandles:get(index: i, default: 0) == 0 } then { slot: i; }
				i++;
			}
			if { slot < 0 } then {
				errMsg: 'Maximum concurrent audio streams reached';
			} else {
				if { !st:initAlsa() } then {
					errMsg: 'Failed to load ALSA (libasound.so.2)';
				} else {
					local CStructBuf is pcmOut: (bytes: 8);
					local Int is devPtr: CStructBuf:allocCStr(s: 'default');
					local Int is fnOpen: st:alsaFns:get(index: 1, default: 0);
					local Int is rcOpen: DynLib:callI32_4(fnPtr: fnOpen, a0: pcmOut:addr(), a1: devPtr, a2: 0, a3: 0);
					local Int is pcm: pcmOut:getI64(offset: 0);
					Mem:free(ptr: devPtr);
					pcmOut:free();
					if { rcOpen != 0 || pcm == 0 } then {
						errMsg: 'Failed to open ALSA PCM device';
					} else {
						# SND_PCM_FORMAT_S16_LE=2, SND_PCM_FORMAT_FLOAT_LE=14, SND_PCM_ACCESS_RW_INTERLEAVED=3, soft_resample=1, latency=150000us
						local Int is alsaFmt: if({ format == 2 }, { 14 }, { 2 });
						local Int is bps: if({ format == 2 }, { 4 }, { 2 });
						local Int is fnCfg: st:alsaFns:get(index: 2, default: 0);
						local Int is rcCfg: DynLib:callI32_7(fnPtr: fnCfg, a0: pcm, a1: alsaFmt, a2: 3, a3: ch, a4: sr, a5: 1, a6: 150000);
						if { rcCfg != 0 } then {
							local Int is fnCls: st:alsaFns:get(index: 5, default: 0);
							if { fnCls != 0 } then { DynLib:callI32_1(fnPtr: fnCls, a0: pcm); }
							errMsg: 'Failed to configure ALSA PCM parameters';
						} else {
							st:alsaHandles:set(index: slot, item: pcm);
							st:alsaChannels:set(index: slot, item: ch);
							st:alsaBps:set(index: slot, item: bps);
							openedHandle: slot + 1;
						}
					}
				}
			}
		});
		if { openedHandle > 0 } then {
			return Result:Ok(value: openedHandle);
		}
		return Result:Err(error: SpecError(kind: AudioError:OPEN_FAILED, description: errMsg));
	}

	replace Function of Result[Int, AudioError] is write(Int is handle, Int is dataAddr, Int is len){
		local Int is idx: handle - 1;
		if { idx < 0 || idx >= 8 } then {
			return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: 'Audio stream is closed or invalid'));
		}
		local Int is written: -1;
		local String is errMsg: '';
		LinuxAudioAbi:state:with(action: { (LinuxAlsaState is st)
			local Int is pcm: st:alsaHandles:get(index: idx, default: 0);
			local Int is ch: st:alsaChannels:get(index: idx, default: 2);
			if { pcm == 0 } then {
				errMsg: 'Audio stream is closed or invalid';
			} else {
				if { dataAddr == 0 || len <= 0 } then {
					written: 0;
				} else {
					local Int is bps: st:alsaBps:get(index: idx, default: 2);
					local Int is bpf: ch * bps;
					local Int is frames: len / bpf;
					local Int is fnWrite: st:alsaFns:get(index: 3, default: 0);
					local Int is fnRec: st:alsaFns:get(index: 6, default: 0);
					local Int is res: DynLib:callI64_3(fnPtr: fnWrite, a0: pcm, a1: dataAddr, a2: frames);
					if { res < 0 && fnRec != 0 } then {
						local Int is rec: DynLib:callI32_3(fnPtr: fnRec, a0: pcm, a1: res, a2: 0);
						if { rec == 0 } then {
							res: DynLib:callI64_3(fnPtr: fnWrite, a0: pcm, a1: dataAddr, a2: frames);
						}
					}
					if { res < 0 } then {
						errMsg: 'Failed to write ALSA audio samples';
					} else {
						written: res * bpf;
					}
				}
			}
		});
		if { written >= 0 } then {
			return Result:Ok(value: written);
		}
		return Result:Err(error: SpecError(kind: AudioError:WRITE_FAILED, description: errMsg));
	}

	replace Function of Int is drain(Int is handle){
		local Int is idx: handle - 1;
		if { idx >= 0 && idx < 8 } then {
			LinuxAudioAbi:state:with(action: { (LinuxAlsaState is st)
				local Int is pcm: st:alsaHandles:get(index: idx, default: 0);
				local Int is fnDrain: st:alsaFns:get(index: 4, default: 0);
				if { pcm != 0 && fnDrain != 0 } then {
					DynLib:callI32_1(fnPtr: fnDrain, a0: pcm);
				}
			});
		}
		return 0;
	}

	replace Function is close(Int is handle){
		local Int is idx: handle - 1;
		if { idx >= 0 && idx < 8 } then {
			LinuxAudioAbi:state:with(action: { (LinuxAlsaState is st)
				local Int is pcm: st:alsaHandles:get(index: idx, default: 0);
				local Int is fnCls: st:alsaFns:get(index: 5, default: 0);
				if { pcm != 0 && fnCls != 0 } then {
					DynLib:callI32_1(fnPtr: fnCls, a0: pcm);
				}
				st:alsaHandles:set(index: idx, item: 0);
				st:alsaChannels:set(index: idx, item: 0);
			});
		}
	}
}
