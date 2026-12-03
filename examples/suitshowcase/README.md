# SuitShowcase

Comprehensive desktop gallery for Suit2, Fabric, Scrap, and Wardrobe: 18 interactive routes covering themes, materials, procedural fills, color pickers, date/time pickers, layouts, inputs, bars/menus, toasts/popovers, lists/tables, tree views, code editor, drag/drop, SVG icons, and offscreen Vulkan 3D viewports.

## Highlights

- `SuitApp` with default render/input pass, `NavStack` lazy routes, `ThemeBuilderView` live material editor, and `AboutViewModel`/`AboutDialogView`.

## Build, Run & Test

```bash
bin/specbuild examples/suitshowcase/suitshowcase.json --release
bin/suitshowcase
bin/specunit --spec=bin/spec --tests=examples/suitshowcase/tests
```
