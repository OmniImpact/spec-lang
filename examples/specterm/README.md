# SpecTerm

Interactive VT100/ANSI desktop terminal emulator built with `base:suit`, `base:scrap`, `base:fabric`, and POSIX `base:sys:Pty`.

## Highlights

- Multi-tab terminal sessions with VT100/ANSI escape parsing, scrollback buffer, and keyboard/mouse input.
- Bundled SVG icon and desktop app manifest (`specterm.json`).

## Build, Run & Test

```bash
bin/specbuild examples/specterm/specterm.json
bin/specterm
bin/specunit --spec=bin/spec --tests=examples/specterm/tests
```
