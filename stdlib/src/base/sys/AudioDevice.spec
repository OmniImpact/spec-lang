#! Package base:sys
#! Public wrapper over the sysinternal audio floor.

Class is AudioDevice{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', AudioError],
		['base', 'struct', List],
		['base', 'sys', as Mem()],
		['base', 'sysinternal', Audio]
	];

	local Function of SpecError of AudioError is lastError(AudioError is kind){
		local Int is errCstr: base:sysinternal:Audio:pal_audio_last_error();
		local String is msg: if({ errCstr != 0 }, {
			Mem:strFromBytes(srcAddr: errCstr, len: Mem:cstrLen(cstrAddr: errCstr))
		}, {
			'Audio error'
		});
		return SpecError(kind: kind, description: msg);
	}

	## Opens a native audio playback handle, returning `Result[Int, AudioError]`.
	Function of Result[Int, AudioError] is open(Int is sampleRate, Int is channels, Int is format){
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
		local Int is n: base:sysinternal:Audio:pal_audio_write(handle: handle, data_addr: ptr, len: len);
		if { n < 0 } then {
			return Result:Err(error: lastError(kind: AudioError:WRITE_FAILED));
		}
		return Result:Ok(value: n);
	}

	## Computes/returns drain (`Int`) from [handle].
	Function of Int is drain(Int is handle){
		return base:sysinternal:Audio:audio_drain(handle: handle);
	}

	## Executes close with [handle].
	Function is close(Int is handle){
		base:sysinternal:Audio:audio_close(handle: handle);
	}
}
