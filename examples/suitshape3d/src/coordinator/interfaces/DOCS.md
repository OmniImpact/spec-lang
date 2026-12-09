# `suitshape3d:coordinator:interfaces` Symbol Guides

CIMV interface contract hoisted into [Shape3DView] and [AboutDialog].

<!-- @before suitshape3d:coordinator:interfaces:IShape3DCoordinator -->
`IShape3DCoordinator` decouples `Shape3DView` and `AboutDialog` from `Shape3DModel` and `Time`, exposing reactive emitters, radio-check queries, and zero-arg menu intent methods.
<!-- @after suitshape3d:coordinator:interfaces:IShape3DCoordinator -->
```spec
# Inside Shape3DView:onCreate()
MenuEntry(label: '60', kind: MenuEntryKind:RADIO, checked: coord:isFps60(), onSelect: coord:setFps60)
```
<!-- @end -->
