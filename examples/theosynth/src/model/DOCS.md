# `theosynth:model` Symbol Guides

Polyphonic synthesizer engine, instrument registry, key definitions, and waveform enum.

<!-- @before theosynth:model:SynthEngine -->
`SynthEngine` mixes active voices into 16-bit stereo PCM buffers using a background `ThreadScope` audio worker and lock-protected voice pool, or renders offline buffers via `synthesize`.
<!-- @after theosynth:model:SynthEngine -->
```spec
local SynthEngine is eng: ();
local List of Byte is pcm: eng:synthesize(wave: Waveform:PIANO, freqHz: 440.0, durationMs: 250, rate: 22050);
```
<!-- @end -->
