# `base:audio`

Cross-platform raw PCM audio playback.

## Key Types

- `Audio` — `open`, `write`, `drain`, `close`, `isOpen` over ALSA (`libasound.so.2` on Linux), `AudioToolbox` (macOS), and `WinMM` (Windows).
- `AudioError` — structured error kind enum.
