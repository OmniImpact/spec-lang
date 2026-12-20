#! Package base:sysabi:interfaces
#! Cross-platform native audio playback ABI contract implemented by per-OS
#! `base:sysabi:{linux,macos,windows}` providers.

Interface is AudioAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'sys', AudioError]
	];

	## Opens a native audio playback stream, returning a 1-based handle or [AudioError].
	Function of Result[Int, AudioError] is open(Int is sampleRate, Int is channels, Int is format);

	## Writes [len] PCM bytes from [dataAddr] to [handle], returning bytes written or [AudioError].
	Function of Result[Int, AudioError] is write(Int is handle, Int is dataAddr, Int is len);

	## Drains pending audio frames for [handle].
	Function of Int is drain(Int is handle);

	## Closes [handle] and releases native audio resources.
	Function is close(Int is handle);
}
