# Suit Hello World

Minimal Suit GUI "Hello World" example structured with **CIMV** (`model` → `coordinator/interfaces` + `coordinator` → pure `view` → composition root), a bundled SVG app icon, and a headless `specunit` test suite.

## Features

- Opens a Suit window (`SuitApp`) with a bundled SVG icon (`resources/icons/app-icon.svg`).
- Hoists `IClickCounterCoordinator` into a pure declarative `ClickCounterView` with zero logic and first-class method reference wiring (`onClick: coord:onClick`).
- Centers a reactive `Button` bound to `TextEmitter` that increments the click counter on each press.

## Build & Run

```bash
bin/specbuild examples/suithelloworld/suithelloworld.json
bin/suithelloworld
```

## Test

```bash
bin/specunit --spec=bin/spec --tests=examples/suithelloworld/tests
```
