# `theosynth:model:instruments` Symbol Guides

Synthesizer instrument definitions and per-note voice generators.

<!-- @before theosynth:model:instruments:PianoInstrument -->
Provides dual-string detuned harmonic synthesis with percussive hammer attack (`PianoInstrument` / `PianoVoice`), alongside `SineInstrument`, `SquareInstrument`, `SawtoothInstrument`, and Karplus-Strong `PluckInstrument`.
<!-- @after theosynth:model:instruments:PianoInstrument -->
```spec
local InstrumentRegistry is reg: ();
local Instrument is piano: reg:findByWaveform(wave: Waveform:PIANO);
```
<!-- @end -->
