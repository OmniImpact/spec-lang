# `theosynth:coordinator` Symbol Guides

CIMV Coordinator managing keyboard layout, Play Mode, key-decay timers, and polyphonic audio.

<!-- @before theosynth:coordinator:SynthCoordinator -->
`SynthCoordinator` implements `ISynthCoordinator`, owning the 21-key 3-octave map (`Oct 5`, `Oct 4`, `Oct 3`), Kitty/fallback key-release tracking, instrument selection, and `SynthEngine` note-on/note-off dispatching.
<!-- @after theosynth:coordinator:SynthCoordinator -->
```spec
local SynthCoordinator is coord: (audioEnabled: false);
coord:selectInstrument(name: 'Acoustic Piano');
coord:triggerChar(ch: 'a');
```
<!-- @end -->
