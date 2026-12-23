# Spectacular Widgets (`specwidgets`)

Visual desktop widget designer built in Spec using **CIMV**, `base:suit`, `base:stitch`, `base:wardrobe`, and `base:fabric`.

## Features
- **Welcome Screen:** New Widget, Open, and Open Recent (`~/.config/specwidgets/recent.json`).
- **3-Pane Editor:**
  - Left column: `Widget Properties` + item list, and `Add Surface`, `Add Line`, `Add Text` buttons.
  - Center canvas: interactive `400x300 pt` (default) widget canvas with click-to-select, drag-to-move, grid & snap, and zoom controls (`+` / `-`) on the bottom right.
  - Right column: live property inspector for widget dimensions/grid/snap, item placements, surface fills (solid, linear gradient, radial gradient) & borders, lines, and text (including `controllable` + `controlKey`).
- **Copy / Paste vs. Duplicate:**
  - `Edit -> Copy` / `Paste` creates an independent copy of an item.
  - `Edit -> Duplicate` adds a linked placement at an additional `(x, y)` location on the same item.
- **Run Mode:** Clicking **Run** switches the button to **Close** and opens two windows:
  1. The **Widget Controller** window with editable text inputs for every controllable text key and widget variable.
  2. A **borderless, backgroundless** (`decorated: false, transparent: true`) live widget window.

## Build & Test

```bash
bin/specbuild examples/specwidgets/specwidgets.json
bin/specunit -t examples/specwidgets/tests
bin/speclint examples/specwidgets
```
