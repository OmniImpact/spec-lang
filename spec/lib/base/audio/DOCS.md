# `base:audio` Symbol Guides

<!-- @before base:audio:Audio:open -->
Opens a PCM playback device with the requested sample rate, channel count, and format.
<!-- @after base:audio:Audio:open -->
```spec
merge [[String]] is using: [
	['base', 'audio', Audio],
	['base', 'struct', List]
];

local Audio is dev: Audio():open(sampleRate: 44100, channels: 2, format: 1);
if({ dev:isOpen() }, {
	# Write interleaved PCM bytes via dev:write(samples: buf)
	dev:drain();
	dev:close();
});
```
<!-- @end -->

<!-- @before base:audio:Audio:write -->
Writes PCM sample bytes (`List of Byte`) to the opened `Audio` output stream, then calls `drain()` and `close()`.
<!-- @after base:audio:Audio:write -->
```spec
local Audio is dev: Audio:open(sampleRate: 44100, channels: 2, format: 1);
if({ dev:isOpen() }, {
	dev:write(samples: pcmBytes);
	dev:drain();
	dev:close();
});
```
<!-- @end -->

<!-- @before base:audio:Audio -->
`Audio` provides high-level PCM audio playback (`Audio:open`, `write`, `drain`, `close`) over `base:sys:AudioDevice`, reporting structured `AudioError` diagnostics on failure.
<!-- @after base:audio:Audio -->
```spec
local Audio is out: Audio:open(sampleRate: 44100, channels: 2, format: 1);
if({ out:isOpen() }, { out:close(); });
```
<!-- @end -->
