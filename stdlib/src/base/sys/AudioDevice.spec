#! Package base:sys
#! Native audio playback device backed by `base:sysabi:{linux,macos,windows}` ([AudioAbi]).

Class is AudioDevice{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'sys', [AudioError, Process, TargetOs]],
		['base', 'struct', List],
		['base', 'sysabi', 'interfaces', AudioAbi],
		['base', 'sysabi', 'linux', LinuxAudioAbi],
		['base', 'sysabi', 'macos', MacOsAudioAbi],
		['base', 'sysabi', 'windows', WindowsAudioAbi]
	];

	held AudioAbi is abi: AudioDevice:selectAbi();

	local held Function of AudioAbi is selectAbi(){
		local TargetOs is os: Process:currentOs;
		if { os == TargetOs:WINDOWS } then { return WindowsAudioAbi(); }
		if { os == TargetOs:MACOS } then { return MacOsAudioAbi(); }
		return LinuxAudioAbi();
	}

	## Opens a native audio playback handle, returning `Result[Int, AudioError]`.
	Function of Result[Int, AudioError] is open(Int is sampleRate, Int is channels, Int is format){
		return AudioDevice:abi:open(sampleRate: sampleRate, channels: channels, format: format);
	}

	## Writes PCM bytes from [buffer] to [handle], returning `Result[Int, AudioError]`.
	Function of Result[Int, AudioError] is write(Int is handle, List of Byte is buffer){
		return AudioDevice:abi:write(handle: handle, dataAddr: buffer:rawDataAddr(), len: buffer:length());
	}

	## Drains pending audio frames for [handle].
	Function of Int is drain(Int is handle){
		return AudioDevice:abi:drain(handle: handle);
	}

	## Closes [handle] and releases hardware resources.
	Function is close(Int is handle){
		AudioDevice:abi:close(handle: handle);
	}
}
