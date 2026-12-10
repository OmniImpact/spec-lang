# SpecTerm

Interactive VT100/ANSI desktop terminal emulator built with `base:suit`, `base:scrap`, `base:wardrobe:terminal`, `base:fabric`, `base:sys:thread` (`ThreadScope`, `>>String<<`, `|Boolean|`), and POSIX `base:sys:Pty`.

## Architecture (CIMV)

- **Reusable Terminal Widget (`base:wardrobe:terminal`):** `TerminalView`, `ITerminalSession`, `TerminalBuffer`, `TerminalCell`, `TerminalPalette`, and `AnsiParser` live in `stdlib/src/base/wardrobe/terminal/`.
- **Interfaces (`src/coordinator/interfaces/`):** `ISpecTermCoordinator` (multi-tab lifecycle, theme/scale/font broadcast) and `ITerminalSessionCoordinator` (extends `ITerminalSession`).
- **Coordinators (`src/coordinator/`):** `SpecTermCoordinator` (tab management, reorder/rename/close, focus, polling) and `TerminalSessionCoordinator` (PTY lifecycle, lock-free atomic stop/exit state `|Boolean|`, background reader channel `>>String<<`, persisted settings).
- **Views (`src/view/`):** `TermTab` (hosting `TerminalView` inside `ScrollView`), `TermMenuBar`, `TermStatusBar`, `TermRenamePopover`, and `TermAboutDialogView`.
- **Composition Root (`src/SpecTerm.spec`):** Thin wiring of `SuitApp`, `ThreadScope`, `SpecTermCoordinator`, and top-level views.

## Build, Run & Test

```bash
bin/specbuild examples/specterm/specterm.json
bin/specterm
bin/specunit -t examples/specterm/tests
bin/speclint examples/specterm
```
