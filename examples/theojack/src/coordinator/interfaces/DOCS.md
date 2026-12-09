# `theojack:coordinator:interfaces` Symbol Guides

CIMV interface contracts hoisted into TheoJack's `base:theo` frames (`HomeFrame`, `GameFrame`, `OptionsFrame`, `RulesFrame`).

<!-- @before theojack:coordinator:interfaces:IGameCoordinator -->
`IGameCoordinator` decouples `GameFrame` from `BlackjackGame` and navigation routing, exposing hands, phase flags, formatted status strings, and zero-arg intent methods suitable for first-class method reference wiring.
<!-- @after theojack:coordinator:interfaces:IGameCoordinator -->
```spec
# Inside GameFrame:ui()
Button(label: 'Deal', onClick: coord:deal)
Button(label: 'Hit', onClick: coord:hit)
Button(label: 'Stand', onClick: coord:stand)
```
<!-- @end -->
