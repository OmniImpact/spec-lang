# SuitShape3D

Minimal desktop Vulkan 3D spinning cube example built with `base:suit` (`SuitApp`), `base:stitch` (`SuitView`, `VulkanViewport`, `MenuBar`, `Bar`), `base:scrap` (`Dialog`), and `base:mold`.

## Highlights

- Pure MVVM: DTO `Shape3DModel` → Emitter-only `Shape3DViewModel` → composed `Shape3DView` & `AboutDialog` → `SuitShape3D`.
- Live FPS counter, configurable framerate cap (`30` / `60` / `Unlocked`), and rotation speed (`0.5x` / `1.0x` / `2.0x`).

## Build, Run & Test

```bash
bin/specbuild examples/suitshape3d/suitshape3d.json
bin/suitshape3d
bin/specunit --spec=bin/spec --tests=examples/suitshape3d/tests
```
