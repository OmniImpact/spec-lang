# `base:audio`

Cross-platform raw PCM audio playback over `base:sysinternal`.

> Related guides: [System I/O (`base:sys`)](../sys/README.md) · [Structured Concurrency (`base:sys:thread`)](../sys/thread/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Audio`](Audio.spec) — PCM device handle (`open(sampleRate:, channels:, format:)`, `write(samples:)`, `drain()`, `close()`, `isOpen()`).
