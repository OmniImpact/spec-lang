# TheoSynth (`examples/theosynth`)

Interactive 3-octave polyphonic terminal synthesizer built on `base:theo` and `base:audio`, featuring Sine, Square, Sawtooth, Karplus-Strong Pluck, and dual-string Acoustic Piano voices.

## Architecture (CIMV)

- **Composition Root ([src/TheoSynth.spec](src/TheoSynth.spec)):** Parses CLI flags (`cli.json`), opens a `ThreadScope` for real-time audio mixing, and runs `TheoApp` with `SynthFrame`.
- **Model ([src/model/](src/model/)):** `SynthEngine`, `InstrumentRegistry`, `Instrument` / `InstrumentVoice` implementations (`Sine`, `Square`, `Sawtooth`, `Pluck`, `Piano`), `PianoKey`, and `Waveform` enum.
- **Interface ([src/coordinator/interfaces/ISynthCoordinator.spec](src/coordinator/interfaces/ISynthCoordinator.spec)):** Cohesive contract hoisted into `SynthFrame` and `PianoBoard`.
- **Coordinator ([src/coordinator/SynthCoordinator.spec](src/coordinator/SynthCoordinator.spec)):** Owns the 21-key 3-octave layout, Play Mode focus state, Kitty/fallback key-release tracking, and audio triggering.
- **Views ([src/view/](src/view/)):** `SynthFrame`, `PianoBoard`, and `AboutDialog`.
- **Utilities ([src/util/SynthStrings.spec](src/util/SynthStrings.spec)):** Centralized `held` string constants.

## Build & Test

```bash
bin/specbuild examples/theosynth/theosynth.json --release
bin/specunit -t examples/theosynth/tests
bin/speclint -t examples/theosynth/src -t examples/theosynth/tests
```

## Usage & Controls

```bash
bin/theosynth
bin/theosynth --help
```

### Keyboard Mapping (Play Mode)
- **Octave 5 (C5–B5):** `Q` `W` `E` `R` `T` `Y` `U`
- **Octave 4 (C4–B4):** `A` `S` `D` `F` `G` `H` `J`
- **Octave 3 (C3–B3):** `Z` `X` `C` `V` `B` `N` `M`

### Global & Mouse Controls
- **`Ctrl+P`:** Toggle between **Play Mode** (keyboard plays notes) and **Controls** (bottom bar focus)
- **`?`:** Open About dialog
- **`Ctrl+Q`:** Quit
- **Mouse:** Click and drag across any key tile on `PianoBoard` to sustain and glide between notes
