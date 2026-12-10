# SuitShowcase

Comprehensive desktop gallery for Suit, Fabric, Scrap, Stitch, and Wardrobe: 18 interactive routes covering themes, materials, procedural fills, color pickers, date/time pickers, layouts, inputs, bars/menus, toasts/popovers, lists/tables, tree views, code editor, drag/drop, SVG icons, and offscreen Vulkan 3D viewports.

## Architecture (CIMV)

- **Interfaces (`src/coordinator/interfaces/`):** `IShowcaseCoordinator`, `IAboutCoordinator`, and outbound port `IShowcaseHost` hoisted into `ShowcaseView`, `AboutDialogView`, and all 18 gallery views.
- **Coordinators (`src/coordinator/`):** `ShowcaseCoordinator`, `AboutCoordinator`, and `NoOpShowcaseHost`.
- **Views (`src/view/`):** `ShowcaseView` (`NavStack` lazy routes, `ThemeBuilderView` live material editor, `AboutDialogView`, and 18 route pages).

## Build, Run & Test

```bash
bin/specbuild examples/suitshowcase/suitshowcase.json --release
bin/suitshowcase
bin/specunit -t examples/suitshowcase/tests
bin/speclint examples/suitshowcase
```
