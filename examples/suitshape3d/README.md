# SuitShape3D (`examples/suitshape3d`)

Minimal desktop Vulkan 3D spinning cube example built with `base:suit` (`SuitApp`, `SuitView`), `base:scrap` (`VulkanViewport`, `MenuBar`, `Bar`, `Dialog`), `base:fabric`, and `base:mold`.

## Architecture (CIMV)

- **Composition Root ([src/SuitShape3D.spec](src/SuitShape3D.spec)):** Parses CLI flags (`cli.json`) and wires `Shape3DModel` → `Shape3DCoordinator` → `Shape3DView` → `SuitApp`.
- **Model ([src/model/Shape3DModel.spec](src/model/Shape3DModel.spec)):** Pure metadata model (`appName`, `version`, `description`).
- **Interface ([src/coordinator/interfaces/IShape3DCoordinator.spec](src/coordinator/interfaces/IShape3DCoordinator.spec)):** Cohesive contract hoisted into `Shape3DView` and `AboutDialog`.
- **Coordinator ([src/coordinator/Shape3DCoordinator.spec](src/coordinator/Shape3DCoordinator.spec)):** Owns reactive `base:signal` emitters (`running`, `aboutOpen`, `targetFps`, `speedPercent`, `speedMult`, `fpsText`) and 200ms moving-average FPS tracking.
- **Views ([src/view/](src/view/)):** Pure `Shape3DView` and `AboutDialog`.
- **Constants ([src/util/Shape3DConstants.spec](src/util/Shape3DConstants.spec)):** Centralized dimensions, FPS/speed presets, and UI strings.

## Build & Test

```bash
bin/specbuild examples/suitshape3d/suitshape3d.json
bin/specunit -t examples/suitshape3d/tests
bin/speclint -t examples/suitshape3d/src -t examples/suitshape3d/tests
```

## Usage & Controls

```bash
bin/suitshape3d
bin/suitshape3d --help
```

- **File → Quit (`Ctrl+Q`):** Exit the application
- **Config → Framerate (`Alt+C`):** Switch target FPS cap between `30`, `60`, and `Unlocked`
- **Config → Rotation Speed:** Switch cube rotation speed between `0.5x`, `1.0x`, and `2.0x`
- **Help → About (`Ctrl+A`):** Open the About dialog
