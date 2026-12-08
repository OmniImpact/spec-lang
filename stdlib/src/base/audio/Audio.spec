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

	## Opens an audio playback stream, returning `Result[Audio, AudioError]`.
	##
	## @param sampleRate: Sampling rate in Hz (default 44100).
	## @param channels: Number of channels (1=mono, 2=stereo, default 2).
	## @param format: PCM format (1=16-bit signed integer PCM, default 1).
	Function of Result[Audio, AudioError] is open(
		Int is sampleRate: 44100,
		Int is channels: 2,
		Int is format: 1
	){
		local Boolean is failed: false;
		local SpecError of AudioError is errObj: (kind: AudioError:OPEN_FAILED, description: 'Failed to open audio device');
		local Audio is a: ();
		local Int is h: AudioDevice:open(
			sampleRate: sampleRate,
			channels: channels,
			format: format,
			onError: local Function(SpecError of AudioError is e){
				failed: true;
				errObj: e;
			}
		);
		if { h > 0 && !failed } then {
			a:handle: h;
			a:isClosed: false;
			a:sampleRate: sampleRate;
			a:channels: channels;
			return Result:Ok(value: a);
		}
		return Result:Err(error: errObj);
	}

	## Writes raw PCM audio samples from [samples] to the output stream,
	## returning `Result[Int, AudioError]` with bytes written.
	Function of Result[Int, AudioError] is write(List of Byte is samples){
		local Boolean is failed: false;
		local SpecError of AudioError is errObj: (kind: AudioError:WRITE_FAILED, description: 'Audio write failed');
		local Int is written: AudioDevice:write(
			handle: handle,
			buffer: samples,
			onError: local Function(SpecError of AudioError is e){
				failed: true;
				errObj: e;
			}
		);
		if { failed || written < 0 } then {
			return Result:Err(error: errObj);
		}
		return Result:Ok(value: written);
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
