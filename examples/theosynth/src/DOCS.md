# `theosynth` Symbol Guides

Composition root for the TheoSynth 3-octave terminal synthesizer.

<!-- @before theosynth:TheoSynth -->
`TheoSynth` parses CLI flags (`cli.json`), opens a `ThreadScope` for real-time audio mixing via `SynthCoordinator:startAudio`, runs `TheoApp` with `SynthFrame`, and tears down audio/frame bindings cleanly on exit.
<!-- @after theosynth:TheoSynth -->
```bash
bin/specbuild examples/theosynth/theosynth.json --release
bin/theosynth
```
<!-- @end -->
