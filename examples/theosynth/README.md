# TheoSynth

Interactive 3-octave polyphonic terminal synthesizer built on `base:theo` and `base:audio`, featuring Sine, Square, Sawtooth, Karplus-Strong Pluck, and dual-string Acoustic Piano voices.

## Highlights

- Real-time background audio mixer thread (`ThreadScope` + `SpinLock`/mutex voice pool in `SynthEngine`).
- Keyboard (with Kitty key-release support) and mouse hold/drag playback on `PianoBoard`.

## Build, Run & Test

```bash
bin/specbuild examples/theosynth/theosynth.json --release
bin/theosynth
bin/specunit --spec=bin/spec --tests=examples/theosynth/tests
```
