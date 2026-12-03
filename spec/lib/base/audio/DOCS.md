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
