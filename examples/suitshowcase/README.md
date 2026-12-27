# SuitShowcase

Comprehensive desktop gallery for Suit, Fabric, Scrap, Stitch, and Wardrobe: 18 interactive routes covering themes, materials, procedural fills, color pickers, date/time pickers, layouts, inputs, bars/menus, toasts/popovers, lists/tables, tree views, code editor, drag/drop, SVG icons, and offscreen Vulkan 3D viewports.

## Architecture (CIMV)

- **Interfaces (`src/coordinator/interfaces/`):** `IShowcaseCoordinator`, `IAboutCoordinator`, and outbound port `IThemePort` hoisted into `ShowcaseView` and all 18 gallery views (uses the shared `base:wardrobe:AboutDialog`).
- **Coordinators (`src/coordinator/`):** `ShowcaseCoordinator`, `AboutCoordinator`, and per-page coordinators.
- **Views (`src/view/`):** `ShowcaseView` (lazy `NavStack` routes, `ThemeBuilderView` live material editor, and 18 route pages).

## Build, Run & Test

```bash
bin/specbuild examples/suitshowcase/suitshowcase.json --release
bin/suitshowcase
bin/specunit -t examples/suitshowcase/tests
bin/speclint examples/suitshowcase
```
