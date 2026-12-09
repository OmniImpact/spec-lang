# `suitshape3d:coordinator` Symbol Guides

CIMV Coordinator managing reactive `base:signal` emitters, rotation speed, FPS cap, and moving-average FPS tracking.

<!-- @before suitshape3d:coordinator:Shape3DCoordinator -->
`Shape3DCoordinator` implements `IShape3DCoordinator`, updating `speedMult`, `targetFps`, `fpsText`, and `aboutOpen` emitters and invoking `SuitApp` lifecycle callbacks.
<!-- @after suitshape3d:coordinator:Shape3DCoordinator -->
```spec
local Shape3DCoordinator is coord: ();
coord:setFps30();
coord:setSpeed200();
```
<!-- @end -->
