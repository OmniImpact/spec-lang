# SpecTerm

Interactive VT100/ANSI desktop terminal emulator built with `base:suit`, `base:scrap`, `base:fabric`, `base:sys:thread` (`ThreadScope`, `>>String<<`, `|Boolean|`), and POSIX `base:sys:Pty`.

## Architecture (CIMV)

- **Model (`src/model/`):** Pure VT100/ANSI parser (`AnsiParser`, `AnsiParseState`), cell/scrollback buffer (`TerminalBuffer`, `TerminalCell`), and color palette (`TerminalPalette`).
- **Interface (`src/coordinator/interfaces/`):** `ITerminalSessionCoordinator` hoisted into `TerminalView` and `TermTab`.
- **Coordinator (`src/coordinator/`):** `TerminalSessionCoordinator` managing the PTY lifecycle, lock-free atomic stop/exit state (`|Boolean|`), background reader channel (`>>String<<`), and persisted theme/scale/font settings.
- **View (`src/view/`):** `TerminalView` (custom monospace `Node` with `AccessibleRole:TEXT_AREA`), `TermTab`, `TermMenuBar`, `TermStatusBar`, `TermRenamePopover`, and `TermAboutDialogView`.

## Build, Run & Test

```bash
bin/specbuild examples/specterm/specterm.json
bin/specterm
bin/specunit -t examples/specterm/tests
bin/speclint examples/specterm
```
