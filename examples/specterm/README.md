# SpecTerm

Interactive desktop terminal emulator built with `base:suit`, `base:scrap`, `base:wardrobe:terminal`, `base:fabric`, `base:sys:thread` (`ThreadScope`, `>>String<<`, `|Boolean|`), and `base:sys:Pty`.

## Architecture (CIMV)

- **Reusable Terminal Widget (`base:wardrobe:terminal`):** `TerminalView`, `ITerminalSession`, `TerminalBuffer`, `TerminalCell`, `TerminalPalette`, and `AnsiParser` live in `stdlib/src/base/wardrobe/terminal/`.
- **Interfaces (`src/coordinator/interfaces/`):** `ISpecTermCoordinator` (multi-tab lifecycle, theme/scale/font broadcast) and `ITerminalSessionCoordinator` (extends `ITerminalSession`).
- **Coordinators (`src/coordinator/`):** `SpecTermCoordinator` (tab management, reorder/rename/close, focus, polling) and `TerminalSessionCoordinator` (terminal session lifecycle, atomic stop/exit flags `|Boolean|`, background reader channel `>>String<<`, persisted settings).
- **Views (`src/view/`):** `TermTab` (hosting `TerminalView` inside `ScrollView`), `TermMenuBar`, `TermStatusBar`, and `TermRenamePopover` (uses the shared `base:wardrobe:AboutDialog`).
- **Composition Root (`src/SpecTerm.spec`):** Thin wiring of `SuitApp`, `ThreadScope`, `SpecTermCoordinator`, and top-level views.

## Build, Run & Test

```bash
bin/specbuild examples/specterm/specterm.json
bin/specterm
bin/specunit -t examples/specterm/tests
bin/speclint examples/specterm
```
