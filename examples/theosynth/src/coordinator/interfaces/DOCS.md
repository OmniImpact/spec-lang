# `theosynth:coordinator:interfaces` Symbol Guides

CIMV interface contract hoisted into [SynthFrame] and [PianoBoard].

<!-- @before theosynth:coordinator:interfaces:ISynthCoordinator -->
`ISynthCoordinator` decouples `SynthFrame` and `PianoBoard` from `SynthEngine` and `InstrumentRegistry`, exposing key state, instrument options, playback triggers, and UI callback bindings.
<!-- @after theosynth:coordinator:interfaces:ISynthCoordinator -->
```spec
# Inside SynthFrame:ui()
Button(label: 'Quit', onClick: coord:quit)
Button(label: 'About', onClick: coord:openAbout)
```
<!-- @end -->
