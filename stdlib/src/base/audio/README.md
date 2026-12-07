# `base:audio`

High-level cross-platform PCM audio playback built over `base:sys:AudioDevice`.

## Overview

[Audio](Audio.spec) opens an OS audio output stream (`sampleRate`, `channels`, `format`), writes raw PCM byte buffers (`List of Byte`), drains queued samples, and closes cleanly while surfacing structured `AudioError` diagnostics.

## Example

```spec
merge [[String]] is using: [
	['base', 'audio', Audio]
];

local Audio is dev: Audio:open(sampleRate: 44100, channels: 2, format: 1);
if({ dev:isOpen() }, {
	dev:write(samples: pcmBytes);
	dev:drain();
	dev:close();
});
```
