#! Package base:audio
#! Audio playback interface for raw PCM sound output.

Class is Audio{
	replace [String] is namespace: ['base', 'audio'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', AudioError],
		['base', 'struct', List],
		['base', 'sys', as AudioDevice()]
	];

	local Int is handle: -1;
	local Boolean is isClosed: true;
	local Int is sampleRate: 44100;
	local Int is channels: 2;

	## Opens an audio playback stream.
	##
	## @param sampleRate: Sampling rate in Hz (default 44100).
	## @param channels: Number of channels (1=mono, 2=stereo, default 2).
	## @param format: PCM format (1=16-bit signed integer PCM, default 1).
	## @param onError: Optional callback receiving the failure as the full
	##   error currency: `Function(SpecError of AudioError)`. Absent the
	##   callback, failures return the closed/invalid instance (Never Null).
	## @return: Configured Audio instance, or closed/invalid on failure.
	Function of Audio is open(
		Int is sampleRate: 44100,
		Int is channels: 2,
		Int is format: 1,
		Function is onError: local Function(SpecError of AudioError is error){}
	){
		local Audio is a: ();
		local Int is h: AudioDevice:open(sampleRate: sampleRate, channels: channels, format: format, onError: onError);
		if { h > 0 } then {
			a:handle: h;
			a:isClosed: false;
			a:sampleRate: sampleRate;
			a:channels: channels;
		}
		return a;
	}

	## Opens an audio playback stream, returning `Result[Audio, AudioError]`.
	Function of Result[Audio, AudioError] is openResult(
		Int is sampleRate: 44100,
		Int is channels: 2,
		Int is format: 1
	){
		local Boolean is failed: false;
		local SpecError of AudioError is errObj: (kind: AudioError:OPEN_FAILED, description: '');
		local Audio is a: open(
			sampleRate: sampleRate,
			channels: channels,
			format: format,
			onError: local Function(SpecError of AudioError is e){
				failed: true;
				errObj: e;
			}
		);
		if { failed || !a:isOpen() } then {
			return Result:Err(error: errObj);
		}
		return Result:Ok(value: a);
	}

	## Writes raw PCM audio samples from [samples] to the output stream.
	##
	## @param samples: List of Byte containing raw PCM data.
	## @param onError: Optional callback receiving the failure as the full
	##   error currency: `Function(SpecError of AudioError)`.
	## @return: Number of bytes written, or -1 on error.
	Function of Int is write(List of Byte is samples, Function is onError: local Function(SpecError of AudioError is error){}){
		return AudioDevice:write(handle: handle, buffer: samples, onError: onError);
	}

	## Drains the output queue, blocking until all buffered audio finishes playing.
	Function is drain(){
		if { !isClosed } then {
			AudioDevice:drain(handle: handle);
		}
	}

	## Closes the audio stream and releases hardware resources.
	Function is close(){
		if { !isClosed } then {
			AudioDevice:close(handle: handle);
			isClosed: true;
			handle: -1;
		}
	}

	## Returns true if the audio stream is open.
	Function of Boolean is isOpen(){
		return !isClosed;
	}
}
