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
		local Int is h: -1;
		local SpecError of AudioError is errObj: (kind: AudioError:OPEN_FAILED, description: 'Failed to open audio device');
		match AudioDevice:open(sampleRate: sampleRate, channels: channels, format: format) when [
			Result:Ok: local Function(Int is handleVal){ h: handleVal; },
			Result:Err: local Function(SpecError of AudioError is e){ errObj: e; }
		];
		if { h > 0 } then {
			local Audio is a: ();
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
		return AudioDevice:write(handle: handle, buffer: samples);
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
